#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简化版QQ邮箱采集：只采10封邮件及其正文，生成带正文的CSV"""

import asyncio
import json
import sys
from pathlib import Path
from tempfile import TemporaryFile
from uuid import uuid4
import pandas as pd
import re
from playwright.async_api import Error as PlaywrightError, async_playwright

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
BODY_CSS = ".xmail-html-render-body, .xmail-html-render-content"
ROW_CSS = ".mail-list-page .mail-list-page-item[data-mailid]"
SCROLL_CSS = ".mail-list-page .mail-list-page-items .ui-float-scroll-body"
SCROLLING_CSS = ".mail-list-page .ui-float-scroll-body-scrolling"
INBOX_CSS = '.frame-sidebar-menu[data-sidebar-dir-id="1"]'
SENDER_CSS = ".cmp-account-nick"
SUBJECT_CSS = ".mail-subject"
TIME_CSS = ".mail-time"
EMAIL_CARD_CSS = ".xmail-cmp-account-card .cmp-email-address"

def mail_row(page, mail_id):
    return page.locator(f"{ROW_CSS}[data-mailid={json.dumps(mail_id)}]")

def save_csv(df, filename):
    """保存到脚本目录；旧文件无法覆盖时，使用唯一的新文件名。"""
    output_path = SCRIPT_DIR / filename
    try:
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
    except PermissionError:
        while True:
            fallback_path = output_path.with_name(
                f"{output_path.stem}_{uuid4().hex[:8]}{output_path.suffix}"
            )
            try:
                df.to_csv(fallback_path, index=False, encoding="utf-8-sig", mode="x")
                break
            except FileExistsError:
                continue
        print(f"⚠ {output_path.name} 无法覆盖，已另存为 {fallback_path.name}", flush=True)
        output_path = fallback_path
    return output_path

async def frame_is_visible(frame):
    if frame.is_detached():
        return False
    try:
        while frame.parent_frame is not None:
            element = await frame.frame_element()
            try:
                if not await element.is_visible():
                    return False
            finally:
                await element.dispose()
            frame = frame.parent_frame
        return True
    except PlaywrightError:
        return False

async def mail_detail_visible(page):
    for frame in page.frames:
        if not await frame_is_visible(frame):
            continue
        try:
            if await frame.locator(BODY_CSS).evaluate_all("""nodes => nodes.some(e => {
                for (let p=e; p; p=p.parentElement || p.getRootNode().host) {
                    const style=getComputedStyle(p);
                    if (style.display==='none' || style.visibility==='hidden') return false;
                }
                return e.isConnected;
            })"""):
                return True
        except PlaywrightError:
            continue
    return False

async def scroll_mail_list(page, top):
    box = page.locator(SCROLL_CSS).first
    await box.wait_for(state="visible", timeout=5000)
    await box.evaluate("(box, top) => { box.scrollTop = top; }", top, timeout=2000)
    await page.locator(SCROLLING_CSS).first.wait_for(state="hidden", timeout=3000)
    # 留出虚拟列表接收 scroll 事件并重建邮件行的时间。
    await asyncio.sleep(0.15)

async def return_to_inbox(page, scroll_top=0):
    """通过固定的收件箱入口返回，避免误点邮件正文里的 Back 链接。"""
    await page.mouse.move(2, 2)
    box = page.locator(SCROLL_CSS).first
    if not await box.is_visible() or await mail_detail_visible(page):
        try:
            await page.locator(INBOX_CSS).first.click(timeout=5000)
        except PlaywrightError:
            # 点击可能已经生效；以下面的实际页面状态为准。
            pass
    await box.wait_for(state="visible", timeout=8000)
    deadline = asyncio.get_running_loop().time() + 5
    while await mail_detail_visible(page):
        if asyncio.get_running_loop().time() >= deadline:
            raise RuntimeError("返回收件箱后旧正文仍可见，已停止以免串用上一封邮件正文")
        await asyncio.sleep(0.1)
    await scroll_mail_list(page, scroll_top)

async def locate_mail_row(page, mail_id, preferred_top=0, timeout_ms=15000):
    """先滚动列表容器，让目标行重新渲染，再操作该行。"""
    await return_to_inbox(page, preferred_top)
    deadline = asyncio.get_running_loop().time() + timeout_ms / 1000

    async def try_current_position():
        row = mail_row(page, mail_id)
        try:
            await row.wait_for(state="attached", timeout=700)
            await row.locator(SUBJECT_CSS).scroll_into_view_if_needed(timeout=1500)
            await page.locator(SCROLLING_CSS).first.wait_for(state="hidden", timeout=2000)
            if await row.is_visible():
                return row
        except PlaywrightError:
            pass
        return None

    row = await try_current_position()
    if row is not None:
        return row
    await scroll_mail_list(page, 0)
    while asyncio.get_running_loop().time() < deadline:
        row = await try_current_position()
        if row is not None:
            return row
        box = page.locator(SCROLL_CSS).first
        size = await box.evaluate("e => ({top:e.scrollTop, height:e.clientHeight, total:e.scrollHeight})")
        next_top = min(size["top"] + max(size["height"] * 0.75, 1),
                       max(size["total"] - size["height"], 0))
        if next_top <= size["top"] + 1:
            break
        await scroll_mail_list(page, next_top)
    raise RuntimeError(f"滚动收件箱后仍未找到邮件 {mail_id}，可能已被移动或列表已刷新")

async def open_mail_detail(page, mail_id, preferred_top=0):
    last_error = None
    for attempt in range(3):
        try:
            # locate_mail_row 会先隐藏旧详情，防止把上一封正文当作本封。
            row = await locate_mail_row(page, mail_id, preferred_top)
            scroll_top = await page.locator(SCROLL_CSS).first.evaluate("e => e.scrollTop")
            await page.mouse.move(2, 2)
            try:
                await row.locator(SUBJECT_CSS).click(timeout=5000)
            except PlaywrightError as exc:
                last_error = exc
            deadline = asyncio.get_running_loop().time() + 8
            while asyncio.get_running_loop().time() < deadline:
                if await mail_detail_visible(page):
                    return scroll_top
                await asyncio.sleep(0.1)
            last_error = RuntimeError("点击主题后没有出现邮件正文区域")
        except (PlaywrightError, RuntimeError) as exc:
            last_error = exc
        print(f"  ⚠ 打开邮件第{attempt + 1}次未完成，重新恢复列表并定位", flush=True)
    raise RuntimeError(f"无法打开邮件 {mail_id}：{last_error}") from last_error

async def read_sender_email(page, row):
    await page.mouse.move(2, 2)
    card = page.locator(EMAIL_CARD_CSS).filter(visible=True)
    await card.first.wait_for(state="hidden", timeout=2000)
    sender = row.locator(".cmp-account-wrap")
    target = sender.first if await sender.count() else row.locator(SENDER_CSS).first
    await target.hover(timeout=4000)
    await card.first.wait_for(state="visible", timeout=4000)
    text = await card.first.inner_text()
    match = re.search(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if not match:
        raise RuntimeError("当前发件人卡片中没有邮箱地址")
    return match.group(0)

async def extract_mail_body(page, timeout_ms=25000):
    """只读取邮件正文节点，兼容开放 Shadow DOM 和 iframe。"""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_ms / 1000
    previous = None
    stable_since = None
    while loop.time() < deadline:
        current = None
        for frame in page.frames:
            if not await frame_is_visible(frame):
                continue
            try:
                candidates = frame.locator(BODY_CSS)
                for index in range(await candidates.count()):
                    data = await candidates.nth(index).evaluate("""e => {
                        // Shadow host 本身可能没有尺寸，按祖先样式排除隐藏的旧正文。
                        for (let p=e; p; p=p.parentElement || p.getRootNode().host) {
                            const style=getComputedStyle(p);
                            if (style.display==='none' || style.visibility==='hidden') return null;
                        }
                        const root=e.shadowRoot || e;
                        function readText(node) {
                            if (node.nodeType===3) {
                                const parent=node.parentElement || node.getRootNode().host;
                                const ws=parent ? getComputedStyle(parent).whiteSpace : 'normal';
                                return /pre|break-spaces/.test(ws)
                                    ? node.textContent : node.textContent.replace(/\\s+/g, ' ');
                            }
                            if (node.nodeType!==1 ||
                                ['SCRIPT','STYLE','NOSCRIPT','TEMPLATE'].includes(node.nodeName)) return '';
                            const style=getComputedStyle(node);
                            if (style.display==='none' || style.visibility==='hidden') return '';
                            if (node.nodeName==='BR') return '\\n';
                            const content=node.shadowRoot || node;
                            const assigned=node.nodeName==='SLOT' ? node.assignedNodes({flatten:true}) : [];
                            const hasShadow=Array.from(content.querySelectorAll('*')).some(n=>n.shadowRoot);
                            // 普通子树保留浏览器的 innerText 排版；遇到 Shadow DOM 时递归读取。
                            const text=!node.shadowRoot && !hasShadow && !assigned.length
                                ? (node.innerText || '')
                                : Array.from(assigned.length ? assigned : content.childNodes)
                                    .map(readText).join('');
                            return /^(block|flex|grid|list-item|table|flow-root)/.test(style.display)
                                ? '\\n' + text + '\\n' : text;
                        }
                        const text=readText(e).replace(/[ \\t]*\\n[ \\t]*/g, '\\n')
                            .replace(/\\n{3,}/g, '\\n\\n').trim();
                        return {text, images:root.querySelectorAll('img').length,
                            html:root.innerHTML.length};
                    }""", timeout=1000)
                    if data is not None:
                        if current is None or data["text"]:
                            current = (frame, index, data)
                        if data["text"]:
                            break
            except PlaywrightError:
                # 页面切换时节点或 iframe 可能刚好脱离，下一轮重新定位。
                continue
            if current is not None and current[2]["text"]:
                break
        if current is None:
            previous, stable_since = None, None
        else:
            frame, index, data = current
            signature = (frame, index, data["text"], data["images"], data["html"])
            now = loop.time()
            if signature != previous:
                previous, stable_since = signature, now
            elif now - stable_since >= (0.5 if data["text"] else 1.0):
                # 空邮件和图片邮件可以没有文字，不能用字数门槛判断是否成功。
                return data["text"]
        await asyncio.sleep(0.2)
    raise RuntimeError("未找到稳定的邮件正文区域；未使用整页菜单或脚本充当正文")

def prepare_display():
    helper = next((parent/'L07_L08_visual' for parent in [SCRIPT_DIR, *SCRIPT_DIR.parents]
                   if (parent/'L07_L08_visual'/'course_visual.py').is_file()), None)
    course = helper is not None and SCRIPT_DIR.name == 'lab03'
    if course:
        sys.path.insert(0, str(helper))
        import course_visual
        course_visual.prepare()
    return 'course' if course else 'native'

async def main():
    # 采集前实际检查输出目录是否可写，临时文件关闭时自动删除。
    with TemporaryFile(dir=SCRIPT_DIR):
        pass
    print(f"CSV 保存目录：{SCRIPT_DIR}", flush=True)
    mode = prepare_display()
    print('运行模式：', mode)

    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=False,
        args=['--disable-dev-shm-usage', '--disable-gpu', '--no-sandbox', '--disable-setuid-sandbox']
    )
    context = await browser.new_context(viewport={'width':1200,'height':800})
    page = await context.new_page()
    page.set_default_timeout(30000)

    try:
        # 登录
        print("打开QQ邮箱...")
        await page.goto("https://mail.qq.com/", wait_until="domcontentloaded")
        print("请在浏览器画面中扫码")

        inbox = page.locator(INBOX_CSS)
        await inbox.wait_for(state="visible", timeout=600000)
        await inbox.click()
        await page.locator('.mail-list-page .mail-list-page-item[data-mailid]').first.wait_for()
        print("✓ 登录成功，已进入收件箱\n")

        initial_top = await page.locator(SCROLL_CSS).first.evaluate("e => e.scrollTop")
        row_positions = {}

        # ========== 第一步：采10封基础信息 ==========
        basic_records = []
        print("[第一步] 采集10封基础邮件...")
        for i, mail_id in enumerate(await page.locator(ROW_CSS).evaluate_all(
            "rows => rows.map(row => row.getAttribute('data-mailid'))"), 1):
            if i > 10:
                break

            row = await locate_mail_row(page, mail_id, initial_top)
            sender = (await row.locator(SENDER_CSS).inner_text()).strip()
            subject = (await row.locator(SUBJECT_CSS).inner_text()).strip()
            time_text = (await row.locator(TIME_CSS).inner_text()).strip()

            # 只读当前发件人卡片，避免误取页面上自己的 QQ 邮箱。
            try:
                email = await read_sender_email(page, row)
            except (PlaywrightError, RuntimeError):
                email = ""
                print(f"  ⚠ 第{i}封发件人邮箱未读取到，已留空", flush=True)
            row_positions[mail_id] = await page.locator(SCROLL_CSS).first.evaluate("e => e.scrollTop")

            basic_records.append({
                "邮件ID": mail_id,
                "发件人": sender,
                "邮箱": email,
                "主题": subject,
                "时间": time_text
            })
            print(f"  ✓ 第{i}封：{sender[:15]} - {subject[:40]}... ({email})")

        print(f"\n✓ 成功采集 {len(basic_records)} 封基础邮件\n")

        # 保存基础CSV
        df_basic = pd.DataFrame(basic_records, columns=["邮件ID", "发件人", "邮箱", "主题", "时间"])
        basic_path = save_csv(df_basic, "basic_10.csv")
        print(f"✓ 已保存 {basic_path}\n")
        await return_to_inbox(page, initial_top)

        # ========== 第二步：采这N封的正文（修改这里控制数量）==========
        detail_records = []
        body_read_count = 0
        body_text_count = 0
        print("[第二步] 读取邮件正文...")

        # 采所有10封邮件的正文
        max_emails_to_process = 10

        for i, record in enumerate(basic_records[:max_emails_to_process], 1):
            mail_id = record["邮件ID"]
            restore_top = row_positions.get(mail_id, initial_top)
            # 只读取邮件正文区域，禁止使用整页 HTML 或通用 content/detail 容器兜底。
            body_text = ""
            print(f"  第{i}封：正在定位邮件正文区域...", flush=True)

            try:
                restore_top = await open_mail_detail(page, mail_id, restore_top)
                print(f"  ✓ 第{i}封：已进入对应邮件详情", flush=True)
                body_text = await extract_mail_body(page)
                body_read_count += 1
                if body_text:
                    body_text_count += 1
                    body_status = "成功"
                    print(f"  ✓ 第{i}封正文：{len(body_text)}字（正文区域）", flush=True)
                else:
                    body_status = "空文字（空邮件或图片邮件）"
                    print(f"  ⚠ 第{i}封：已找到正文区域，但没有文字", flush=True)
            except Exception as e:
                body_status = f"失败：{type(e).__name__}: {e}"
                print(f"  ✗ 第{i}封正文读取{body_status}", flush=True)

            detail_records.append({
                "邮件ID": mail_id,
                "发件人": record["发件人"],
                "邮箱": record["邮箱"],
                "主题": record["主题"],
                "时间": record["时间"],
                "正文": body_text,
                "附件文件": "",
                "正文状态": body_status
            })

            try:
                await return_to_inbox(page, restore_top)
            except (PlaywrightError, RuntimeError) as exc:
                print(f"  ⚠ 列表恢复失败：{exc}；将先保存已处理的 {len(detail_records)} 封", flush=True)
                break

        print(f"\n共处理 {len(detail_records)} 封：正文区域读取成功 {body_read_count} 封，"
              f"有文字 {body_text_count} 封，失败 {len(detail_records) - body_read_count} 封\n")

        # 保存详情CSV（含正文）
        df_detail = pd.DataFrame(detail_records, columns=["邮件ID", "发件人", "邮箱", "主题", "时间", "正文", "附件文件", "正文状态"])
        detail_path = save_csv(df_detail, "details_10_with_body.csv")
        print(f"✓ 已保存 {detail_path}（含正文）\n")

        # ========== 显示结果 ==========
        print("=" * 80)
        print("最终生成的 CSV 文件：")
        print(f"  1. {basic_path} - 基础信息（无正文）")
        print(f"  2. {detail_path} - 完整信息（含正文）⭐")
        print("=" * 80)

        print("\n前3封预览（含正文）：")
        preview_df = df_detail[["邮件ID", "发件人", "邮箱", "主题", "时间", "正文"]].head(3)
        # 限制正文显示长度
        preview_df["正文"] = preview_df["正文"].apply(lambda x: x[:50] + "..." if len(str(x)) > 50 else str(x))
        print(preview_df.to_string(index=False))

        print("\n完整数据预览（前3行）：")
        print(df_detail.head(3).to_string())

        print(f"\n✓ 文件已保存！共 {len(detail_records)} 封邮件，{body_text_count} 封正文有文字，"
              f"{len(detail_records) - body_read_count} 封读取失败（见正文状态列）")

    except Exception as e:
        print(f"\n✗ 错误：{type(e).__name__}: {e}")
        raise
    finally:
        await browser.close()
        await p.stop()

if __name__ == '__main__':
    asyncio.run(main())

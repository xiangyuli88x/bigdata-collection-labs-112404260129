"""在课程 Jupyter Terminal 的 lab04 目录运行：python run_lab.py。"""
import os
import re
import subprocess
from pathlib import Path

import nbformat
from nbclient import NotebookClient


LAB = Path(__file__).resolve().parent
PROJECT = LAB / "shici"
NOTEBOOK = LAB / "实验核对.ipynb"


def crawl(phase):
    command = ["scrapy", "crawl", "tangshi", "-a", f"phase={phase}",
               "-s", f"LOG_FILE=logs/phase{phase}.log"]
    if phase < 4:
        command += ["-s", "ITEM_PIPELINES={}"]
    if phase == 2:
        command += ["-O", "data/tangshi_list.csv", "-s", "FEED_EXPORT_FIELDS=name,author",
                    "-s", "FEED_EXPORT_ENCODING=utf-8-sig"]
    elif phase in (3, 4):
        target = "tangshi_detail.json" if phase == 3 else "tangshi_mysql.json"
        command += ["-O", f"data/{target}"]
    print("\n运行：", " ".join(command), flush=True)
    result = subprocess.run(command, cwd=PROJECT, text=True, capture_output=True, check=True)
    if result.stdout:
        print(result.stdout, flush=True)
    if result.stderr:
        print(result.stderr, flush=True)
    log = (PROJECT / f"logs/phase{phase}.log").read_text(encoding="utf-8")
    if phase == 1:
        (PROJECT / "logs/phase1_output.txt").write_text(result.stdout, encoding="utf-8")
        assert len(result.stdout.strip().splitlines()) == 11, "列表必须打印10首，详情见日志"
    else:
        assert re.search(r"'item_scraped_count': 10\b", log), "采集不足10条，详情见日志"
    assert "'finish_reason': 'finished'" in log, "爬虫未正常完成"
    assert "ERROR" not in log and "response_ignored" not in log, "存在采集或入库错误"
    print(f"第{phase}阶段采集通过", flush=True)


def main():
    if not Path("/home/pwuser/workspace").exists():
        raise SystemExit("请在课程 Docker 的 Jupyter Terminal 中运行本文件，无需在 Windows 安装依赖。")
    for folder in (PROJECT / "data", PROJECT / "logs", LAB / "images"):
        folder.mkdir(exist_ok=True)
    print("本次会重新采集并向 tangshi 表新增10条，不清空已有数据。", flush=True)
    for phase in (1, 2, 3):
        crawl(phase)

    notebook = nbformat.read(NOTEBOOK, as_version=4)
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    client = NotebookClient(notebook, timeout=180, kernel_name="python3",
                            resources={"metadata": {"path": str(LAB)}})
    # 每次一键运行都先记录本轮真实基线；普通Notebook复验默认读取已保存基线。
    kernel_env = dict(os.environ, SHICI_PREPARE_NEW_RUN="1")
    try:
        with client.setup_kernel(cwd=str(LAB), env=kernel_env):
            for index in (2, 4, 6, 8, 10):
                print(f"执行Notebook单元 {index}（索引从0开始）", flush=True)
                client.execute_cell(notebook.cells[index], index)
            crawl(4)
            for index in (13, 15):
                print(f"执行Notebook单元 {index}（索引从0开始）", flush=True)
                client.execute_cell(notebook.cells[index], index)
    finally:
        nbformat.write(notebook, NOTEBOOK)
    print("\n四阶段完成：CSV/JSON/实时网页/MySQL及日志全部核对通过。", flush=True)
    print("已保存实验核对.ipynb及本轮真实输出。", flush=True)


if __name__ == "__main__":
    main()

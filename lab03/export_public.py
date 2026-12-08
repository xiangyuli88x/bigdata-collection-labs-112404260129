"""校验本地10封邮件CSV，导出脱敏数据和不含邮件原文的核验记录。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASIC = ["邮件ID", "发件人", "邮箱", "主题", "时间"]
DETAIL = BASIC + ["正文", "附件文件", "正文状态"]


def read_csv(path: Path, columns: list[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns:
            raise ValueError(f"{path.name} 表头不符合预期")
        rows = list(reader)
    if len(rows) != 10 or any(set(row) != set(columns) or None in row.values() for row in rows):
        raise ValueError(f"{path.name} 应有10条完整记录")
    ids = [row["邮件ID"] for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{path.name} 的邮件ID为空或重复")
    return rows


def export(raw_dir: Path) -> dict:
    basic_path, detail_path = raw_dir / "basic_10.csv", raw_dir / "details_10_with_body.csv"
    basic = read_csv(basic_path, BASIC)
    details = read_csv(detail_path, DETAIL)
    detail_by_id = {row["邮件ID"]: row for row in details}
    if set(detail_by_id) != {row["邮件ID"] for row in basic}:
        raise ValueError("两份CSV的邮件ID集合不一致")
    if any(row[column] != detail_by_id[row["邮件ID"]][column] for row in basic for column in BASIC):
        raise ValueError("两份CSV的基础字段不一致")
    if any(row["附件文件"] for row in details):
        raise ValueError("此导出器针对本次未下载附件的结果，检测到附件时请先复核")

    sender_aliases: dict[str, int] = {}
    public_basic, public_details, per_mail = [], [], []
    for number, row in enumerate(basic, 1):
        detail = detail_by_id[row["邮件ID"]]
        sender_number = sender_aliases.setdefault(row["邮箱"], len(sender_aliases) + 1)
        safe = {
            "邮件ID": f"MAIL{number:04d}",
            "发件人": f"发件人{sender_number:02d}",
            "邮箱": f"sender{sender_number:02d}@example.com" if row["邮箱"] else "",
            "主题": f"邮件主题{number:02d}（已脱敏）",
            "时间": row["时间"],
        }
        public_basic.append(safe)
        public_details.append({
            **safe, "正文": f"正文已脱敏（原文{len(detail['正文'])}字）" if detail["正文"] else "",
            "附件文件": "", "正文状态": detail["正文状态"],
        })
        per_mail.append({
            "mail_alias": safe["邮件ID"], "basic_fields_match": True,
            "sender_email_present": bool(row["邮箱"]), "body_characters": len(detail["正文"]),
            "body_status": detail["正文状态"],
        })

    target = Path(__file__).resolve().parent
    data_dir, evidence_dir = target / "data", target / "evidence"
    data_dir.mkdir(exist_ok=True)
    evidence_dir.mkdir(exist_ok=True)
    for name, rows, columns in (
        ("basic_10_public.csv", public_basic, BASIC),
        ("details_10_with_body_public.csv", public_details, DETAIL),
    ):
        with (data_dir / name).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    lengths = [len(row["正文"]) for row in details]
    china_time = timezone(timedelta(hours=8))
    summary = {
        "run_date": "2026-12-08",
        "verification_scope": "本地CSV回读、字段对应及计数；未在报告整理阶段重新登录或逐封网页人工核对",
        "basic_rows": len(basic), "basic_columns": len(BASIC),
        "detail_rows": len(details), "detail_columns": len(DETAIL),
        "unique_mail_ids": len(detail_by_id), "basic_field_matching_rows": len(basic),
        "missing_sender_emails": sum(not row["邮箱"] for row in basic),
        "missing_basic_field_cells": sum(not row[column] for row in basic for column in BASIC),
        "body_success_rows": sum(row["正文状态"] == "成功" for row in details),
        "body_failure_rows": sum(row["正文状态"].startswith("失败") for row in details),
        "body_nonempty_rows": sum(bool(row["正文"]) for row in details),
        "body_empty_rows": sum(not row["正文"] for row in details),
        "body_characters_total": sum(lengths), "body_characters_min": min(lengths),
        "body_characters_max": max(lengths),
        "attachment_rows": sum(bool(row["附件文件"]) for row in details),
        "attachment_download_implemented": False,
        "per_mail": per_mail,
        "raw_sources": [{
            "file": path.name, "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "modified_at": datetime.fromtimestamp(path.stat().st_mtime, china_time).isoformat(),
            "utf8_bom": path.read_bytes().startswith(b"\xef\xbb\xbf"),
        } for path in (basic_path, detail_path)],
    }
    (evidence_dir / "verification_20261208.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    result = export(args.raw_dir.resolve())
    print("脱敏导出与CSV核验完成")
    print(f"基础表：{result['basic_rows']}行×{result['basic_columns']}列")
    print(f"正文表：{result['detail_rows']}行×{result['detail_columns']}列")
    print(f"正文成功：{result['body_success_rows']}；有文字：{result['body_nonempty_rows']}；失败：{result['body_failure_rows']}")

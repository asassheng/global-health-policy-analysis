"""Recompute phrase frequencies and check evidence from a separate Codex session."""
import argparse
import csv
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path


SOURCE = ("country", "topic_text", "url", "updated_date", "accessed_date")
DECISION = ("country", "policy_code", "evidence_en", "scope_note")
CODES = {"全面禁烟", "有条件限制", "明确无相关限制", "无法判断"}
PHRASES = ("smoking is prohibited", "designated smoking areas")
FREQUENCY = ("country", "tokens", "phrase", "count", "per_1000", "url",
             "updated_date", "accessed_date", "source_mode")
EVIDENCE = ("country", "place", "policy_code", "evidence_en", "scope_note", "url",
            "updated_date", "accessed_date", "source_mode", "quote_check", "human_review_status")


def load_rows(path, fields, optional=()):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(fields) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} 缺列：{', '.join(sorted(missing))}")
        rows = {}
        for number, row in enumerate(reader, 2):
            if None in row or any(row[f] is None for f in fields):
                raise ValueError(f"{path} 第 {number} 行列数与表头不符")
            key = row["country"].strip()
            if not key or key in rows:
                raise ValueError(f"{path} 第 {number} 行国家为空或重复：{key}")
            rows[key] = {f: row[f].strip() for f in fields}
            rows[key].update({f: (row.get(f) or "").strip() for f in optional})
    if not rows:
        raise ValueError(f"{path} 只有表头")
    return rows


def load_sources(path):
    sources = load_rows(path, SOURCE, optional=("source_mode",))
    for country, row in sources.items():
        if not row["url"].startswith(("https://", "http://")):
            raise ValueError(f"{country} 需要保留完整来源网址")
        if not re.search("[A-Za-z]", row["topic_text"]):
            raise ValueError(f"{country} 缺少英文专题正文")
        if row["accessed_date"]:
            date.fromisoformat(row["accessed_date"])
        elif row["source_mode"] != "demo":
            raise ValueError(f"{country} 缺少采集日期。只有 source_mode=demo 的虚构样本可留空。")
        if row["updated_date"]:
            date.fromisoformat(row["updated_date"])
    return sources


def frequencies(sources):
    for row in sources.values():
        text = row["topic_text"]
        denominator = len(re.findall(r"[A-Za-z]+", text))
        for phrase in PHRASES:
            pattern = r"(?<![a-z])" + r"\s+".join(phrase.split()) + r"(?![a-z])"
            count = len(re.findall(pattern, text, re.I | re.ASCII))
            yield dict(row, tokens=denominator, phrase=phrase, count=count,
                       per_1000=f"{count * 1000 / denominator:.3f}")


def verified_decisions(sources, decisions):
    if sources.keys() != decisions.keys():
        different = sorted(sources.keys() ^ decisions.keys())
        raise ValueError(f"输入与判读表国家不一致：{', '.join(different)}")
    for country, source in sources.items():
        judgment = decisions[country]
        code = judgment["policy_code"]
        quote = judgment["evidence_en"]
        if code not in CODES or not judgment["scope_note"]:
            raise ValueError(f"{country} 编码无效或缺少范围解释")
        if not quote and code != "无法判断":
            raise ValueError(f"{country} 作出确定分类时必须有英文原句")
        if quote and quote not in source["topic_text"]:
            raise ValueError(f"{country} 英文证据不能在该国原文中逐字找到")
        yield dict(source, **{k: judgment[k] for k in DECISION if k != "country"},
                   place="公共交通工具", quote_check="逐字匹配" if quote else "无引文，待核",
                   human_review_status="待人工核验")


def write_csv(path, fields, rows):
    # Validate every row before replacing the previous successful result.
    rows = list(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False,
                                     encoding="utf-8-sig", newline="") as out:
        temporary = Path(out.name)
        try:
            writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        except BaseException:
            out.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"已保存 {len(rows)} 行：{path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    stats = commands.add_parser("stats", help="统计固定短语及每千词次数")
    verify = commands.add_parser("verify", help="核对人工或 AI 判读中引用的英文")
    for command in (stats, verify):
        command.add_argument("source", type=Path, help="一国一行的专题 CSV")
        command.add_argument("--out", type=Path, default=Path("outputs"), help="输出目录")
    verify.add_argument("decisions", type=Path, help="Codex 或学生填写的编码表")
    args = parser.parse_args()
    sources = load_sources(args.source)
    if args.command == "stats":
        path = args.out / "phrase_frequencies.csv"
        fields, rows = FREQUENCY, frequencies(sources)
        inputs = (args.source,)
    else:
        path = args.out / "transport_coding.csv"
        decisions = load_rows(args.decisions, DECISION)
        fields, rows = EVIDENCE, verified_decisions(sources, decisions)
        inputs = (args.source, args.decisions)
    if any(f.resolve() == path.resolve() for f in inputs):
        raise ValueError("输出路径与输入路径相同")
    write_csv(path, fields, rows)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, csv.Error) as error:
        sys.exit(f"未完成：{error}")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""时空分析草稿、报告与项目目录机检工具

检查内容:
- 草稿或报告的字数是否落在写作指南区间
- 报告是否含必备章节与元信息行
- 来源清单是否有 URL 与访问时间
- 是否出现写作指南列出的套话
- 传入项目目录时，额外检查 meta.json、sources/、drafts/、output/

用法:
    python check_report.py <草稿文件|报告文件|项目目录>

    文件名含 temporal / spatial / fusion 时按草稿检查；
    传入其他 .md 时按完整报告检查；
    传入项目目录时检查全部草稿、采集稿、meta.json 与 HTML。

退出码:
    0  通过（可能有警告）
    1  存在错误
    2  路径不存在或无法读取
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

DRAFT_RANGES = {
    "temporal": (6000, 15000, "时间维度"),
    "spatial": (3000, 10000, "空间维度"),
    "fusion": (1500, 3000, "时空融合"),
}
TOTAL_RANGE = (10000, 30000)
REPORT_SECTIONS = (
    ("一句话定义", "一句话定义"),
    ("时间维度", "时间维度"),
    ("空间维度", "空间维度"),
    ("时空融合", "时空融合"),
    ("信息来源", "信息来源"),
    ("方法论", "方法论"),
)
BANNED_PHRASES = (
    "综上所述",
    "值得注意的是",
    "不难发现",
    "说白了",
    "这意味着",
    "本质上",
    "换句话说",
    "不可否认",
    "赋能",
    "抓手",
    "打造闭环",
    "在当今",
    "随着技术的不断进步",
)
SEQUENCE_WORDS = ("首先", "其次", "最后")
PLACEHOLDER_MARKERS = ("TODO", "TBD")
SOURCE_DIMS = ("temporal", "spatial", "debate")
SOURCE_MIN_URLS = {"temporal": 5, "spatial": 5, "debate": 2}
META_KEYS = ("研究时间", "所属领域", "研究对象类型")
URL_RE = re.compile(r"https?://[^\s)\]>]+")
DATE_RE = re.compile(r"\d{4}[-/年.]\d{1,2}(?:[-/月.]\d{1,2}日?)?")
CJK_RE = re.compile(r"[㐀-䶿一-鿿]")
LATIN_RE = re.compile(r"[A-Za-z0-9]+")


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []
        self.notes = []

    def error(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)

    def note(self, message):
        self.notes.append(message)


def read_text(path):
    with open(path, "r", encoding="utf-8-sig") as file:
        return file.read()


def count_words(text):
    """中文按字、西文按词计数；排除围栏代码块。"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    return len(CJK_RE.findall(text)) + len(LATIN_RE.findall(text))


def parse_headings(lines):
    """返回 (level, title, line_index)，忽略围栏代码块内的 #。"""
    headings = []
    in_fence = False
    for index, line in enumerate(lines):
        if re.match(r"^\s*(```|~~~)", line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if match:
            headings.append((len(match.group(1)), match.group(2).strip(), index))
    return headings


def h2_sections(lines):
    """返回 [(标题, 正文)]，正文到下一个 H2 或文件末尾。"""
    headings = [item for item in parse_headings(lines) if item[0] == 2]
    sections = []
    for position, (_, title, index) in enumerate(headings):
        end = headings[position + 1][2] if position + 1 < len(headings) else len(lines)
        sections.append((title, "\n".join(lines[index + 1:end])))
    return sections


def find_section(sections, keyword):
    for title, body in sections:
        if keyword in title:
            return body
    return None


def check_range(label, words, low, high, report):
    if words < low or words > high:
        report.error(f"{label} {words} 字，超出 {low}-{high} 字区间")
    else:
        report.note(f"{label} {words} 字（要求 {low}-{high}）")


def check_banned(text, report):
    lines = text.splitlines()
    for phrase in BANNED_PHRASES:
        count = text.count(phrase)
        if not count:
            continue
        first = next(
            (index + 1 for index, line in enumerate(lines) if phrase in line),
            0,
        )
        report.warn(f"疑似套话「{phrase}」出现 {count} 次（首见第 {first} 行）")
    found = [word for word in SEQUENCE_WORDS if word in text]
    if len(found) >= 2:
        report.warn("疑似“首先/其次/最后”套话：" + "、".join(found))


def check_placeholders(text, report):
    for marker in PLACEHOLDER_MARKERS:
        if marker in text:
            report.error(f"存在未替换的占位标记：{marker}")
    if "待补充" in text:
        report.warn("出现「待补充」；搜不到的信息应标注「暂缺」")


def check_draft(path, kind, report):
    label = DRAFT_RANGES[kind][2]
    try:
        text = read_text(path)
    except OSError as exc:
        report.error(f"无法读取草稿 {path}：{exc}")
        return
    lines = text.splitlines()
    h1s = [item for item in parse_headings(lines) if item[0] == 1]
    if not h1s:
        report.error(f"{label}草稿缺少一级标题（# 章节名）")
    elif len(h1s) > 1:
        report.warn(f"{label}草稿有 {len(h1s)} 个一级标题，建议只保留一个")
    low, high, _ = DRAFT_RANGES[kind]
    check_range(f"{label}草稿", count_words(text), low, high, report)
    check_banned(text, report)
    check_placeholders(text, report)


def check_report_file(path, report):
    try:
        text = read_text(path)
    except OSError as exc:
        report.error(f"无法读取报告 {path}：{exc}")
        return
    lines = text.splitlines()
    headings = parse_headings(lines)
    h1s = [item for item in headings if item[0] == 1]
    if not h1s:
        report.error("报告缺少一级标题（# 标题）")
    elif len(h1s) > 1:
        report.error(f"报告有 {len(h1s)} 个一级标题，应只保留一个")

    head_text = "\n".join(lines[:40])
    missing_meta = [key for key in META_KEYS if key not in head_text]
    if missing_meta:
        report.error("报告开头 40 行缺少元信息：" + "、".join(missing_meta))

    sections = h2_sections(lines)
    if not sections:
        report.error("报告没有任何二级章节（##）")
        return

    section_bodies = {}
    for keyword, label in REPORT_SECTIONS:
        body = find_section(sections, keyword)
        if body is None:
            report.error(f"报告缺少「{label}」章节（H2 标题需含该关键词）")
            continue
        section_bodies[keyword] = body
        if not body.strip():
            report.error(f"「{label}」章节为空")

    for keyword, (low, high, label) in (
        ("时间维度", DRAFT_RANGES["temporal"]),
        ("空间维度", DRAFT_RANGES["spatial"]),
        ("时空融合", DRAFT_RANGES["fusion"]),
    ):
        if keyword in section_bodies:
            check_range(label, count_words(section_bodies[keyword]), low, high, report)

    definition = section_bodies.get("一句话定义")
    if definition is not None:
        words = count_words(definition)
        if words > 300:
            report.warn(f"一句话定义 {words} 字，可能不是一句话")

    check_range("全文", count_words(text), TOTAL_RANGE[0], TOTAL_RANGE[1], report)

    sources = section_bodies.get("信息来源", "")
    urls = URL_RE.findall(sources)
    if not urls:
        report.error("信息来源章节没有任何 URL")
    elif len(urls) < 5:
        report.warn(f"信息来源仅 {len(urls)} 条 URL，建议至少 5 条")
    dates = DATE_RE.findall(sources)
    if urls and len(dates) < len(urls):
        report.warn(
            f"信息来源有 {len(urls)} 条 URL，但只找到 {len(dates)} 处访问日期"
        )

    check_banned(text, report)
    check_placeholders(text, report)


def check_project_dir(project_dir, report):
    meta_path = project_dir / "meta.json"
    meta = None
    try:
        meta = json.loads(read_text(meta_path))
    except OSError as exc:
        report.error(f"无法读取 meta.json：{exc}")
    except json.JSONDecodeError as exc:
        report.error(f"meta.json 不是合法 JSON：{exc}")

    if isinstance(meta, dict):
        if meta.get("status") != "completed":
            report.error(f"meta.json 状态为 {meta.get('status')!r}，应为 completed")
        output = meta.get("output", {})
        for fmt in ("markdown", "html"):
            if not output.get(fmt):
                report.error(f"meta.json 的 output.{fmt} 不为 true")

    sources_dir = project_dir / "sources"
    for dim in SOURCE_DIMS:
        path = sources_dir / f"{dim}.md"
        if not path.is_file():
            report.error(f"缺少采集稿 sources/{dim}.md")
            continue
        try:
            text = read_text(path)
        except OSError as exc:
            report.error(f"无法读取 sources/{dim}.md：{exc}")
            continue
        head_text = "\n".join(text.splitlines()[:30])
        for field in ("dimension", "collected_at", "sources_count"):
            if not re.search(r"^%s\s*:" % field, head_text, re.MULTILINE):
                report.error(f"sources/{dim}.md 文件头缺少 {field} 字段")
        url_count = len(URL_RE.findall(text))
        minimum = SOURCE_MIN_URLS[dim]
        if url_count < minimum:
            if dim == "debate" and "暂缺" in text:
                report.note(f"sources/debate.md 标注「暂缺」，URL {url_count} 条")
            else:
                report.warn(
                    f"sources/{dim}.md 仅 {url_count} 条 URL，建议至少 {minimum} 条"
                )
        else:
            report.note(f"sources/{dim}.md URL {url_count} 条")

    drafts_dir = project_dir / "drafts"
    review = drafts_dir / "collection-review.md"
    if not review.is_file():
        report.warn("缺少 drafts/collection-review.md（采集充分性结论）")
    for kind, (low, high, label) in DRAFT_RANGES.items():
        path = drafts_dir / f"{kind}.md"
        if not path.is_file():
            report.warn(f"缺少分章草稿 drafts/{kind}.md")
            continue
        try:
            words = count_words(read_text(path))
        except OSError as exc:
            report.warn(f"无法读取 drafts/{kind}.md：{exc}")
            continue
        if words < low or words > high:
            report.warn(f"{label}草稿 {words} 字，超出 {low}-{high} 字区间")

    report_path = project_dir / "output" / "report.md"
    if not report_path.is_file():
        report.error("缺少 output/report.md")
    else:
        check_report_file(report_path, report)

    html_path = project_dir / "output" / "report.html"
    if not html_path.is_file() or html_path.stat().st_size == 0:
        report.error("output/report.html 不存在或为空")
    else:
        try:
            head = read_text(html_path)[:512].lower()
            if "<html" not in head:
                report.warn("output/report.html 开头未找到 <html> 标签")
        except OSError as exc:
            report.error(f"无法读取 output/report.html：{exc}")


def detect_mode(target):
    if target.is_dir():
        return "project"
    name = target.name.lower()
    for kind in DRAFT_RANGES:
        if kind in name:
            return kind
    return "report"


def main():
    parser = argparse.ArgumentParser(
        description="检查时空分析草稿、报告或项目目录是否达到交付标准"
    )
    parser.add_argument("path", help="草稿文件、报告文件或项目目录")
    args = parser.parse_args()

    target = Path(os.path.expanduser(args.path))
    if not target.exists():
        print(f"[ERROR] 路径不存在：{target}")
        return 2

    mode = detect_mode(target)
    report = Report()
    if mode == "project":
        check_project_dir(target, report)
    elif mode in DRAFT_RANGES:
        check_draft(target, mode, report)
    else:
        check_report_file(target, report)

    print("=" * 60)
    print(f"时空分析机检: {target}")
    print(f"模式: {mode}")
    print("-" * 60)
    for message in report.errors:
        print(f"[ERROR] {message}")
    for message in report.warnings:
        print(f"[WARN]  {message}")
    for message in report.notes:
        print(f"[NOTE]  {message}")
    print("-" * 60)
    print(f"错误: {len(report.errors)}    警告: {len(report.warnings)}")
    if report.errors:
        print("结论: 不通过，请修正 ERROR 后重试")
        return 1
    print("结论: 通过" if not report.warnings else "结论: 通过（请逐条判断 WARN）")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
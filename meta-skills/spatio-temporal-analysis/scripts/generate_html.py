#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""时空分析报告 Markdown → HTML 转换

用法:
    python generate_html.py <input.md> <output.html> [--title "标题"] [--author "作者"]

特性:
- 纯 Python 标准库，无第三方依赖
- 内容优先、轻样式的极客风排版：窄版心、细分割线、等宽字体点缀
- 自动适配深色模式与 A4 打印
- 支持标题、段落、列表、表格、引用、代码块、分隔线、粗体、斜体、行内代码与链接

退出码:
    0  转换成功
    1  输入文件不存在、读取失败或写入失败
    2  参数错误
"""

import argparse
import html
import os
import re
import sys


CSS = """
:root {
    color-scheme: light dark;
    --bg: #ffffff;
    --text: #1f2328;
    --muted: #656d76;
    --border: #d0d7de;
    --border-strong: #1f2328;
    --accent: #0969da;
    --code-bg: #f6f8fa;
    --table-head-bg: #f6f8fa;
    --mark-bg: #fff8c5;
    --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

@media (prefers-color-scheme: dark) {
    :root {
        --bg: #0d1117;
        --text: #e6edf3;
        --muted: #8b949e;
        --border: #30363d;
        --border-strong: #e6edf3;
        --accent: #58a6ff;
        --code-bg: #161b22;
        --table-head-bg: #161b22;
        --mark-bg: #3b2300;
    }
}

* { box-sizing: border-box; }

html { scroll-behavior: smooth; }

body {
    margin: 0 auto;
    max-width: 780px;
    padding: 56px 28px 96px;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    font-size: 16px;
    line-height: 1.78;
    text-align: left;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
}

/* 页头：只放标题与元信息，不做装饰性封面 */
.doc-header {
    margin: 0 0 2.75rem;
    padding: 0 0 1.5rem;
    border-bottom: 2px solid var(--border-strong);
}
.doc-kicker {
    margin-bottom: 0.6rem;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.72rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.doc-header h1 {
    margin: 0;
    padding: 0;
    border: none;
    font-size: 2rem;
    line-height: 1.25;
    letter-spacing: -0.02em;
}
.doc-meta {
    margin-top: 0.85rem;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.78rem;
    line-height: 1.6;
}
.doc-author {
    margin-top: 0.35rem;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 0.78rem;
}

h1, h2, h3, h4, h5, h6 {
    color: var(--text);
    font-weight: 650;
    line-height: 1.35;
    scroll-margin-top: 1.5rem;
}
h1 {
    margin: 2.75rem 0 1rem;
    padding-bottom: 0.4rem;
    font-size: 1.65rem;
    border-bottom: 1px solid var(--border);
}
h2 {
    margin: 2.5rem 0 0.9rem;
    padding-bottom: 0.35rem;
    font-size: 1.28rem;
    border-bottom: 1px solid var(--border);
}
h3 { margin: 2rem 0 0.65rem; font-size: 1.08rem; }
h4 { margin: 1.5rem 0 0.5rem; font-size: 1rem; }
h5, h6 { margin: 1.25rem 0 0.4rem; color: var(--muted); font-size: 0.95rem; }

p { margin: 0.85rem 0; }

a {
    color: var(--accent);
    text-decoration: none;
}
a:hover {
    text-decoration: underline;
    text-underline-offset: 2px;
}

blockquote {
    margin: 1.4rem 0;
    padding: 0.1rem 0 0.1rem 1rem;
    border-left: 3px solid var(--border);
    color: var(--muted);
}
blockquote p { margin: 0.35rem 0; }

code, kbd, samp {
    font-family: var(--mono);
    font-size: 0.88em;
    background: var(--code-bg);
    border-radius: 5px;
    padding: 0.16em 0.38em;
}
pre {
    margin: 1.4rem 0;
    padding: 1rem 1.1rem;
    overflow-x: auto;
    background: var(--code-bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    line-height: 1.55;
}
pre code {
    padding: 0;
    background: none;
    border-radius: 0;
    font-size: 0.84rem;
}

.table-wrap {
    margin: 1.4rem 0;
    overflow-x: auto;
    border: 1px solid var(--border);
    border-radius: 8px;
}
table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
}
thead { display: table-header-group; }
thead th {
    padding: 0.6rem 0.8rem;
    background: var(--table-head-bg);
    color: var(--text);
    font-weight: 650;
    text-align: left;
    white-space: nowrap;
    border-bottom: 1px solid var(--border);
}
tbody td {
    padding: 0.6rem 0.8rem;
    vertical-align: top;
    border-bottom: 1px solid var(--border);
}
tbody tr:last-child td { border-bottom: none; }

ul, ol { margin: 0.9rem 0; padding-left: 1.5rem; }
li { margin: 0.3rem 0; }
li > ul, li > ol { margin: 0.25rem 0; }

hr {
    margin: 2.25rem 0;
    border: none;
    border-top: 1px solid var(--border);
}

strong { font-weight: 650; }
em { font-style: italic; }

::selection { background: var(--mark-bg); }

@media (max-width: 640px) {
    body { padding: 32px 18px 64px; font-size: 15.5px; }
    .doc-header h1 { font-size: 1.6rem; }
    h1 { font-size: 1.4rem; }
    h2 { font-size: 1.18rem; }
}

@page {
    size: A4;
    margin: 22mm 20mm;
}

@media print {
    :root {
        --bg: #ffffff;
        --text: #000000;
        --muted: #444444;
        --border: #bbbbbb;
        --border-strong: #000000;
        --accent: #000000;
        --code-bg: #f5f5f5;
        --table-head-bg: #f0f0f0;
    }
    body {
        max-width: none;
        padding: 0;
        font-size: 10.5pt;
        line-height: 1.7;
    }
    .doc-header { margin-bottom: 1.5rem; }
    h2, h3, h4 { break-after: avoid; }
    table, pre, blockquote { break-inside: avoid; }
    .table-wrap { overflow: visible; }
    a { color: inherit; text-decoration: none; }
}
"""

LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$")
HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
CJK_RANGES = (
    (0x3000, 0x303F),
    (0x3400, 0x4DBF),
    (0x4E00, 0x9FFF),
    (0xFF00, 0xFFEF),
)


def is_cjk(char):
    code = ord(char)
    return any(start <= code <= end for start, end in CJK_RANGES)


def smart_join(parts):
    """中文换行处不插空格，西文换行处保留空格"""
    if not parts:
        return ""
    text = parts[0]
    for part in parts[1:]:
        if text and part and is_cjk(text[-1]) and is_cjk(part[0]):
            text += part
        else:
            text += " " + part
    return text


def split_row(line):
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def is_separator(line):
    if not line.strip().startswith("|"):
        return False
    cells = split_row(line)
    return bool(cells) and all(
        re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells
    )


def inline(text):
    """转义 HTML 后处理行内格式"""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def render_table(header_line, body_lines):
    header = split_row(header_line)
    rows = [split_row(line) for line in body_lines]
    width = max([len(header)] + [len(row) for row in rows])
    header = header + [""] * (width - len(header))
    rows = [row + [""] * (width - len(row)) for row in rows]

    parts = ['<div class="table-wrap">', "<table>", "<thead>", "<tr>"]
    parts.extend(f"<th>{inline(cell)}</th>" for cell in header)
    parts.extend(["</tr>", "</thead>"])
    if rows:
        parts.append("<tbody>")
        for row in rows:
            parts.append("<tr>")
            parts.extend(f"<td>{inline(cell)}</td>" for cell in row)
            parts.append("</tr>")
        parts.append("</tbody>")
    parts.extend(["</table>", "</div>"])
    return "\n".join(parts)


def md_to_html(md_text):
    """标准库实现的 Markdown → HTML 转换"""
    lines = md_text.splitlines()
    total = len(lines)
    out = []
    index = 0
    skip_first_h1 = True
    heading_count = 0

    while index < total:
        line = lines[index]

        # fenced code block
        if line.strip().startswith("```"):
            index += 1
            code = []
            while index < total and not lines[index].strip().startswith("```"):
                code.append(lines[index])
                index += 1
            if index < total:
                index += 1
            out.append(
                "<pre><code>" + html.escape("\n".join(code)) + "</code></pre>"
            )
            continue

        # table
        if (
            line.strip().startswith("|")
            and index + 1 < total
            and is_separator(lines[index + 1])
        ):
            header_line = line
            index += 2
            body = []
            while index < total and lines[index].strip().startswith("|"):
                body.append(lines[index])
                index += 1
            out.append(render_table(header_line, body))
            continue

        # heading
        match = re.match(r"^(#{1,6})\s+(.*?)\s*$", line)
        if match:
            level = len(match.group(1))
            if level == 1 and skip_first_h1:
                skip_first_h1 = False
                index += 1
                continue
            heading_count += 1
            out.append(
                f'<h{level} id="h-{heading_count}">'
                f"{inline(match.group(2))}</h{level}>"
            )
            index += 1
            continue

        # blockquote
        if line.lstrip().startswith(">"):
            quote_blocks = []
            current = []
            while index < total and lines[index].lstrip().startswith(">"):
                content = lines[index].lstrip()[1:].strip()
                if content:
                    current.append(content)
                elif current:
                    quote_blocks.append(current)
                    current = []
                index += 1
            if current:
                quote_blocks.append(current)
            inner = "".join(
                f"<p>{inline(smart_join(block))}</p>" for block in quote_blocks
            )
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # horizontal rule
        if HR_RE.fullmatch(line):
            out.append("<hr>")
            index += 1
            continue

        # list
        list_match = LIST_RE.match(line)
        if list_match:
            ordered = bool(re.match(r"^\s*\d+[.)]\s+", line))
            tag = "ol" if ordered else "ul"
            items = []
            while index < total:
                item_match = LIST_RE.match(lines[index])
                if not item_match:
                    break
                item_ordered = bool(
                    re.match(r"^\s*\d+[.)]\s+", lines[index])
                )
                if item_ordered != ordered:
                    break
                items.append(f"<li>{inline(item_match.group(1))}</li>")
                index += 1
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
            continue

        # blank line
        if not line.strip():
            index += 1
            continue

        # paragraph
        paragraph = []
        while index < total:
            current = lines[index]
            if not current.strip():
                break
            if current.strip().startswith("```"):
                break
            if (
                current.strip().startswith("|")
                and index + 1 < total
                and is_separator(lines[index + 1])
            ):
                break
            if re.match(r"^(#{1,6})\s+", current):
                break
            if current.lstrip().startswith(">"):
                break
            if HR_RE.fullmatch(current):
                break
            if LIST_RE.match(current):
                break
            paragraph.append(current.strip())
            index += 1
        if paragraph:
            out.append("<p>" + inline(smart_join(paragraph)) + "</p>")

    return "\n".join(out)


def find_first_h1(md_text):
    """跳过代码块，返回第一个一级标题文本"""
    in_fence = False
    for line in md_text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^#\s+(.+?)\s*$", line)
        if match:
            return match.group(1).strip()
    return ""


def split_meta_line(md_text):
    """取出报告元信息行并从正文移除，避免页头与正文重复"""
    lines = md_text.splitlines()
    in_fence = False
    for index, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        candidate = line.strip().lstrip(">").strip()
        if any(
            key in candidate
            for key in ("研究时间", "所属领域", "研究对象类型")
        ):
            del lines[index]
            return "\n".join(lines), candidate
    return md_text, ""


def convert(
    md_text,
    title="时空分析报告",
    subtitle="时空分析法深度研究报告",
    meta_line="",
    author="",
):
    """把 Markdown 转为带页头的完整 HTML"""
    body = md_to_html(md_text)
    meta_html = (
        f'<div class="doc-meta">{html.escape(meta_line)}</div>'
        if meta_line
        else ""
    )
    author_html = (
        f'<div class="doc-author">作者: {html.escape(author)}</div>'
        if author
        else ""
    )
    header_html = f"""
    <header class="doc-header">
        <div class="doc-kicker">{html.escape(subtitle)}</div>
        <h1>{html.escape(title)}</h1>
        {meta_html}
        {author_html}
    </header>
    """
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="color-scheme" content="light dark">
    <title>{html.escape(title)}</title>
    <style>{CSS}</style>
</head>
<body>
{header_html}
{body}
</body>
</html>"""


def main():
    parser = argparse.ArgumentParser(description="时空分析报告 Markdown → HTML")
    parser.add_argument("input", help="输入的 Markdown 文件路径")
    parser.add_argument("output", help="输出的 HTML 文件路径")
    parser.add_argument("--title", default=None, help="报告标题（默认取第一个一级标题）")
    parser.add_argument("--author", default=None, help="作者名（不传则页头不显示作者）")
    args = parser.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8-sig") as f:
            md_text = f.read()
    except OSError as exc:
        print(f"[ERROR] 无法读取输入文件: {exc}", file=sys.stderr)
        return 1

    md_text, meta_line = split_meta_line(md_text)
    title = args.title or find_first_h1(md_text) or "时空分析报告"
    page = convert(
        md_text,
        title=title,
        meta_line=meta_line,
        author=args.author or "",
    )

    try:
        output_dir = os.path.dirname(os.path.abspath(args.output))
        os.makedirs(output_dir, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(page)
    except OSError as exc:
        print(f"[ERROR] 无法写入输出文件: {exc}", file=sys.stderr)
        return 1

    size_kb = os.path.getsize(args.output) / 1024
    print(f"[OK] HTML 已生成: {args.output} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
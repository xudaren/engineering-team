#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""时空分析项目目录管理工具

用法:
    python project_manager.py init <topic> [--workspace <dir>]
    python project_manager.py list [--workspace <dir>]
    python project_manager.py cleanup [--workspace <dir>] [--execute]
    python project_manager.py status <project_dir>
    python project_manager.py refresh <project_dir> [--status <state>]

未指定 --workspace 时，默认工作目录为执行脚本时的当前工作目录（即
Agent 当前工作目录）；不要把 cwd 切到技能目录，否则项目会建在技能目录下。
可用环境变量 SPATIO_RESEARCH_DIR 覆盖默认值。

退出码:
    0  成功
    1  目标不存在或读取失败
    2  参数错误
"""

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime

STATUSES = ("pending", "collecting", "writing", "completed")
SOURCE_DIMS = ("temporal", "spatial", "debate")
OUTPUT_FILES = (
    ("markdown", "report.md"),
    ("html", "report.html"),
)


def get_default_workspace():
    """默认使用当前工作目录；SPATIO_RESEARCH_DIR 作为外部覆盖"""
    env_dir = os.environ.get("SPATIO_RESEARCH_DIR")
    if env_dir:
        return os.path.expanduser(env_dir)
    return os.getcwd()


def sanitize_topic(topic):
    """把研究对象名转成跨平台安全的目录名片段"""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", topic)
    cleaned = re.sub(r"\s+", "-", cleaned.strip())
    cleaned = cleaned.strip(".-")[:80].strip(".-")
    return cleaned or "research"


def read_meta(project_dir):
    with open(os.path.join(project_dir, "meta.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def write_meta(project_dir, meta):
    path = os.path.join(project_dir, "meta.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def create_project(topic, workspace=None):
    """创建新的研究项目目录并初始化 meta.json"""
    workspace = os.path.expanduser(workspace) if workspace else get_default_workspace()
    os.makedirs(workspace, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    project_dir = os.path.join(workspace, f"{sanitize_topic(topic)}-{timestamp}")

    for subdir in ("sources", "drafts", "output"):
        os.makedirs(os.path.join(project_dir, subdir), exist_ok=True)

    meta = {
        "topic": topic,
        "created": datetime.now().isoformat(),
        "status": "pending",  # pending | collecting | writing | completed
        "sources": {
            dim: {"exists": False, "lines": 0, "sources_count": 0}
            for dim in SOURCE_DIMS
        },
        "output": {fmt: False for fmt, _ in OUTPUT_FILES},
    }
    write_meta(project_dir, meta)

    print(f"[OK] 项目已创建: {project_dir}")
    print(f"     元数据: {os.path.join(project_dir, 'meta.json')}")
    return project_dir


def list_projects(workspace=None):
    """列出工作目录下的所有研究项目"""
    workspace = os.path.expanduser(workspace) if workspace else get_default_workspace()
    if not os.path.isdir(workspace):
        print(f"[ERROR] 工作目录不存在: {workspace}")
        return 1

    projects = []
    for item in os.listdir(workspace):
        item_path = os.path.join(workspace, item)
        if not os.path.isdir(item_path):
            continue
        try:
            meta = read_meta(item_path)
        except (OSError, json.JSONDecodeError):
            continue
        projects.append(
            {
                "name": item,
                "topic": meta.get("topic", "unknown"),
                "created": meta.get("created", "unknown"),
                "status": meta.get("status", "unknown"),
                "output": meta.get("output", {}),
            }
        )

    if not projects:
        print("没有找到任何研究项目")
        return 0

    projects.sort(key=lambda item: item["created"], reverse=True)
    print(f"\n找到 {len(projects)} 个研究项目:\n")
    for project in projects:
        icon = {
            "pending": "⏳",
            "collecting": "🔍",
            "writing": "✍️",
            "completed": "✅",
        }.get(project["status"], "❓")
        outputs = [
            fmt for fmt, _ in OUTPUT_FILES if project["output"].get(fmt)
        ]
        print(f"  {icon} {project['name']}")
        print(f"     主题: {project['topic']}")
        print(f"     创建: {project['created']}")
        print(f"     状态: {project['status']}")
        print(f"     产出: {', '.join(outputs) if outputs else '无'}")
        print()
    return 0


def cleanup_projects(workspace=None, dry_run=True):
    """清理 pending/collecting 状态的项目；默认只预览"""
    workspace = os.path.expanduser(workspace) if workspace else get_default_workspace()
    if not os.path.isdir(workspace):
        print(f"[ERROR] 工作目录不存在: {workspace}")
        return 1

    to_remove = []
    for item in os.listdir(workspace):
        item_path = os.path.join(workspace, item)
        if not os.path.isdir(item_path):
            continue
        try:
            meta = read_meta(item_path)
        except (OSError, json.JSONDecodeError):
            continue
        if meta.get("status") in ("pending", "collecting"):
            to_remove.append(
                {
                    "name": item,
                    "path": item_path,
                    "status": meta.get("status"),
                    "created": meta.get("created", "unknown"),
                }
            )

    if not to_remove:
        print("没有需要清理的项目")
        return 0

    print(f"\n找到 {len(to_remove)} 个未完成项目:\n")
    for project in to_remove:
        print(
            f"  ⚠️  {project['name']} "
            f"(状态: {project['status']}, 创建: {project['created']})"
        )

    if dry_run:
        print("\n这是预览模式。添加 --execute 参数执行删除。")
        return 0

    failed = 0
    print("\n正在删除...")
    for project in to_remove:
        try:
            shutil.rmtree(project["path"])
            print(f"  ✅ 已删除: {project['name']}")
        except OSError as exc:
            failed += 1
            print(f"  ❌ 删除失败 {project['name']}: {exc}")
    return 1 if failed else 0


def show_status(project_dir):
    """显示项目详细状态"""
    try:
        meta = read_meta(project_dir)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] 无法读取 meta.json: {exc}")
        return 1

    print(f"\n项目状态: {meta.get('topic', 'unknown')}")
    print(f"创建时间: {meta.get('created', 'unknown')}")
    print(f"当前状态: {meta.get('status', 'unknown')}\n")

    print("数据来源:")
    for dim, info in meta.get("sources", {}).items():
        icon = "✅" if info.get("exists") else "❌"
        print(
            f"  {icon} {dim}: {info.get('lines', 0)} 行, "
            f"{info.get('sources_count', 0)} 个来源"
        )

    print("\n产出文件:")
    for fmt, exists in meta.get("output", {}).items():
        print(f"  {'✅' if exists else '❌'} {fmt}")

    print("\n实际文件:")
    for subdir in ("sources", "drafts", "output"):
        subdir_path = os.path.join(project_dir, subdir)
        if not os.path.isdir(subdir_path):
            continue
        files = [name for name in os.listdir(subdir_path) if not name.startswith(".")]
        if not files:
            continue
        print(f"  {subdir}/")
        for name in sorted(files):
            path = os.path.join(subdir_path, name)
            print(f"    - {name} ({os.path.getsize(path):,} bytes)")
    return 0


def refresh_project(project_dir, status=None):
    """扫描 sources/ 与 output/，回填 meta.json 并可选更新状态"""
    if status is not None and status not in STATUSES:
        print(f"[ERROR] 非法状态: {status}（可选: {', '.join(STATUSES)}）")
        return 2
    try:
        meta = read_meta(project_dir)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] 无法读取 meta.json: {exc}")
        return 1

    sources = meta.setdefault("sources", {})
    for dim in SOURCE_DIMS:
        info = sources.setdefault(dim, {})
        path = os.path.join(project_dir, "sources", f"{dim}.md")
        if not os.path.isfile(path):
            info.update({"exists": False, "lines": 0, "sources_count": 0})
            continue
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                text = f.read()
        except OSError as exc:
            print(f"[WARN] 无法读取 {path}: {exc}")
            info.update({"exists": False, "lines": 0, "sources_count": 0})
            continue
        info["exists"] = True
        info["lines"] = len(text.splitlines())
        match = re.search(r"^sources_count:\s*(\d+)", text, re.MULTILINE)
        if match:
            info["sources_count"] = int(match.group(1))
        else:
            info["sources_count"] = len(
                set(re.findall(r"https?://[^\s)\]>]+", text))
            )

    output = meta.setdefault("output", {})
    output.pop("pdf", None)
    for fmt, filename in OUTPUT_FILES:
        output[fmt] = os.path.isfile(os.path.join(project_dir, "output", filename))

    if status:
        meta["status"] = status

    try:
        write_meta(project_dir, meta)
    except OSError as exc:
        print(f"[ERROR] 无法写入 meta.json: {exc}")
        return 1

    print(f"[OK] 已刷新: {project_dir}")
    for dim in SOURCE_DIMS:
        info = sources[dim]
        print(
            f"     {dim}: exists={info['exists']}, "
            f"lines={info['lines']}, sources_count={info['sources_count']}"
        )
    print(
        "     output: "
        + ", ".join(f"{fmt}={output[fmt]}" for fmt, _ in OUTPUT_FILES)
    )
    print(f"     status: {meta.get('status')}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="时空分析项目目录管理工具")
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    init_parser = subparsers.add_parser("init", help="创建新项目")
    init_parser.add_argument("topic", help="研究主题")
    init_parser.add_argument(
        "--workspace", default=None, help="工作目录（默认: 当前工作目录）"
    )

    list_parser = subparsers.add_parser("list", help="列出所有项目")
    list_parser.add_argument(
        "--workspace", default=None, help="工作目录（默认: 当前工作目录）"
    )

    cleanup_parser = subparsers.add_parser("cleanup", help="清理未完成项目")
    cleanup_parser.add_argument(
        "--workspace", default=None, help="工作目录（默认: 当前工作目录）"
    )
    cleanup_parser.add_argument(
        "--execute", action="store_true", help="实际执行删除（默认预览）"
    )

    status_parser = subparsers.add_parser("status", help="查看项目状态")
    status_parser.add_argument("project_dir", help="项目目录路径")

    refresh_parser = subparsers.add_parser("refresh", help="刷新 meta.json")
    refresh_parser.add_argument("project_dir", help="项目目录路径")
    refresh_parser.add_argument(
        "--status", default=None, choices=STATUSES, help="同时更新项目状态"
    )

    args = parser.parse_args()

    if args.command == "init":
        create_project(args.topic, args.workspace)
        return 0
    if args.command == "list":
        return list_projects(args.workspace)
    if args.command == "cleanup":
        return cleanup_projects(args.workspace, dry_run=not args.execute)
    if args.command == "status":
        return show_status(args.project_dir)
    if args.command == "refresh":
        return refresh_project(args.project_dir, args.status)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
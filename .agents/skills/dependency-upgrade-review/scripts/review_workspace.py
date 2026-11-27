"""Create inspectable, local Markdown records for a dependency upgrade."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote


FOLDERS = {
    "usage": "每项记录一次已定位的源码交接，跟踪输入、输出和消费方。候选位置见 [candidates.md](candidates.md)。",
    "investigations": "每项围绕一个可以独立判断的问题，记录证据、下游影响、决定和验收条件。",
    "prs": "按可独立合并的交付目标组织本地评审草稿，关联调查、真实提交和任务验收结果。",
    "tools": "保存可复现的扫描参数和本项目共用的探测工具。本次扫描输入见 [review.json](review.json)。",
    "archive": "保存带来源、归档原因和摘要的历史原件。当前复现脚本和输出放在相应调查旁。",
}
KINDS = {"usage": ("usage", r"U[0-9]+"), "investigation": ("investigations", r"[0-9]+"),
         "pr": ("prs", r"PR-[0-9]+")}


def git(repo, *args, allow_no_match=False):
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if result.returncode and not (allow_no_match and result.returncode == 1 and not result.stderr):
        raise ValueError(result.stderr.decode(errors="replace").strip() or "Git command failed")
    return result.stdout


def md_cell(value):
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", r"\|")


def scaffold(args):
    sha = git(args.repo, "rev-parse", "--verify", "--end-of-options", args.rev + "^{commit}").decode().strip()
    patterns = [arg for term in args.match for arg in ("-e", term)]
    if any(not term or "\n" in term for term in args.match):
        raise ValueError("--match 需要非空的单行文本")
    raw = git(args.repo, "grep", "-n", "-I", "-F", "--full-name", "--no-color", "-z",
              *patterns, sha, "--", allow_no_match=True)
    rows = []
    hits = raw.removesuffix(b"\n").split(b"\n") if raw else []
    for hit in hits:
        path, number, source = hit.decode("utf-8", errors="replace").split("\0", 2)
        rows.append(f"| {md_cell(path.removeprefix(sha + ':'))} | {number} | {md_cell(source.strip())} |")
    config = {"caller_commit": sha, "old_version": args.old, "target_version": args.new, "match": args.match}
    files = {"tools/review.json": json.dumps(config, ensure_ascii=False, indent=2) + "\n"}
    print(f"调用方 {sha}　依赖 {args.old} → {args.new}　文本命中 {len(rows)} 行")
    links = []
    for folder, purpose in FOLDERS.items():
        files[f"{folder}/README.md"] = f"# {folder}\n\n{purpose}\n"
        links.append(f"- [{folder}]({folder}/README.md)　{purpose.split('。')[0]}。")
    files["README.md"] = (f"# 依赖升级审查\n\n调用方提交 `{sha}`，依赖 {args.old} → {args.new}。\n\n"
                          + "\n".join(links) + "\n")
    files["usage/candidates.md"] = (f"# 待分类的源码位置\n\n提交 `{sha}`。固定文本匹配，关键词和版本见"
                                    " [review.json](../tools/review.json)。动态调用、别名和反向回调需要沿源码另查。"
                                    "每行都是候选，同一用法可以涉及多行。\n\n| 文件 | 行 | 命中原行 |\n"
                                    "| --- | --- | --- |\n" + "\n".join(rows) + "\n")
    return args.root, files


def record_path(root, kind, identifier):
    folder, pattern = KINDS[kind]
    if not re.fullmatch(pattern, identifier):
        raise ValueError(f"无效的 {kind} 编号 {identifier!r}，应匹配 {pattern}")
    return root / folder / identifier


def source_excerpt(repo, sha, site):
    path, sep, number = site.rpartition(":")
    if not path or not sep or not number.isascii() or not number.isdigit() or int(number) < 1:
        raise ValueError("--site 使用仓库相对路径:行号")
    lines = git(repo, "show", f"{sha}:{path}").decode().splitlines()
    if int(number) > len(lines):
        raise ValueError(f"行号超出固定提交的文件范围：{site}")
    return f"- `{sha[:12]}:{site}`\n\n      {lines[int(number) - 1]}\n"


def add_record(args, config):
    dest = record_path(args.root, args.kind, args.id)
    title = f"# {args.id} · {args.title}\n\n"
    if args.kind == "usage":
        if not (args.repo and args.site) or args.related:
            raise ValueError("用法需要 --repo 与至少一个 --site")
        excerpts = "\n".join(source_excerpt(args.repo, config["caller_commit"], site) for site in args.site)
        body = ("状态：已定位源码，运行行为待核实。\n\n## 固定版本源码\n\n" + excerpts
                + "\n## 调用与消费\n\n调用方 → 被调用接口 → 首个消费结果的组件：待核实。\n\n"
                "| 比较对象 | 实际输入 | 返回值或副作用 | 消费端观察与证据 |\n| --- | --- | --- | --- |\n"
                + f"| 原调用方 + {config['old_version']} | 待核实 | 待核实 | 待核实 |\n"
                + f"| 原调用方 + {config['target_version']} | 待核实 | 待核实 | 待核实 |\n"
                + f"| 候选修复 + {config['target_version']} | 待核实 | 待核实 | 待核实 |\n")
    else:
        if not args.related or args.repo or args.site:
            raise ValueError("调查或 PR 需要 --related 指向已有记录")
        parent_kind = "usage" if args.kind == "investigation" else "investigation"
        links = []
        for identifier in dict.fromkeys(args.related):
            parent = record_path(args.root, parent_kind, identifier) / "README.md"
            if not parent.is_file():
                raise ValueError(f"缺少关联记录：{parent}")
            links.append(f"[{identifier}]({quote(os.path.relpath(parent, dest))})")
        body = "关联记录　" + " · ".join(links) + "\n\n"
        if args.kind == "investigation":
            body += ("## 当前判断\n\n待调查。\n\n## 修改前的上下文\n\n"
                     "调用方、接口差异、下游预期、修前实测和拟改位置：待核实。\n\n"
                     "## 验收与决定\n\n故障输入、相邻正常分支、消费端断言：待核实。\n\n"
                     "## 判断记录\n\n记录版本、命令和结果。发生修复后登记提交 SHA 和 PR。\n")
        else:
            body += ("本地评审草稿。\n\n## 交付范围\n\n拟改变的行为、依赖和可独立合入的依据：待核实。\n\n"
                     "## 实际提交与验收\n\n记录真实 SHA、任务入口、下游结果和待验范围。\n\n"
                     "## 上游评审\n\n创建后登记 PR 链接，合并后登记最终 SHA。\n")
    return dest, {"README.md": title + body}


def snapshot(args):
    if not re.fullmatch(r"[\w.-]+", args.label) or args.label in {".", ".."}:
        raise ValueError("--label 需要单个目录名")
    data = args.source.read_bytes()
    original = "original/" + args.source.name
    digest = hashlib.sha256(data).hexdigest()
    page = (f"# {args.label}\n\n来源：{args.origin}\n\n归档原因：{args.reason}\n\n"
            f"原件：[打开文件]({quote(original)})\n\nSHA-256：`{digest}`\n")
    return args.root / "archive" / args.label, {"README.md": page, original: data}


def publish(dest, files, write):
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"目标已存在，保留原记录：{dest}")
    for name in files:
        print(f"{'写入计划' if write else '预览'}　{dest / name}")
    if not write:
        print("\n" + files["README.md"])
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        staged = Path(temp) / "record"
        for name, data in files.items():
            path = staged / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data if isinstance(data, bytes) else data.encode())
        staged.rename(dest)
    print(f"已生成　{dest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    init = commands.add_parser("init", help="从固定 Git 提交初始化审查目录和候选清单")
    init.add_argument("--repo", type=Path, required=True)
    init.add_argument("--rev", default="HEAD")
    init.add_argument("--match", action="append", required=True)
    init.add_argument("--old", required=True)
    init.add_argument("--new", required=True)
    add = commands.add_parser("add", help="根据源码位置或已有记录开一项用法、调查或 PR 草稿")
    add.add_argument("kind", choices=KINDS)
    add.add_argument("--id", required=True)
    add.add_argument("--title", required=True)
    add.add_argument("--related", action="append", default=[])
    add.add_argument("--site", action="append", default=[])
    add.add_argument("--repo", type=Path)
    archive = commands.add_parser("archive", help="复制一份历史文件并登记来源和 SHA-256")
    archive.add_argument("--source", type=Path, required=True)
    archive.add_argument("--label", required=True)
    archive.add_argument("--origin", required=True)
    archive.add_argument("--reason", required=True)
    for command in (init, add, archive):
        command.add_argument("--root", type=Path, required=True)
        command.add_argument("--write", action="store_true", help="写入预览中的文件")
    args = parser.parse_args()
    try:
        if args.cmd == "init":
            dest, files = scaffold(args)
        elif args.cmd == "add":
            config = json.loads((args.root / "tools/review.json").read_text())
            dest, files = add_record(args, config)
        else:
            if not (args.root / "archive").is_dir():
                raise ValueError("先指定含 archive/ 的审查工作区")
            dest, files = snapshot(args)
        publish(dest, files, args.write)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()


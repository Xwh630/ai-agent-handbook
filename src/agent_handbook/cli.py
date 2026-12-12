"""命令行入口。设计原则：每条命令都要在 30 秒内给出可见价值。"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from . import __version__, __repo__, __site__
from ._paths import chapters_dir, data_dir
from . import doctor as doctor_mod
from . import ros
from . import scaffold
from . import search as search_mod

# Windows 默认控制台用 GBK 编码，打印 emoji（如 🩺）会直接 UnicodeEncodeError。
# 启动时把 stdout/stderr 重配为 UTF-8，保证 `doctor` 在 PowerShell / cmd 下也能正常输出。
for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

BANNER = "📖 agent-handbook CLI v{}  ——  {}".format(__version__, __repo__)


def cmd_search(args):
    hits = search_mod.search(args.query, limit=args.limit)
    if not hits:
        print(f"没找到「{args.query}」。试试更短的词，或 `handbook list` 看全部章节。")
        return 1
    print(f"\n🔍 「{args.query}」命中 {len(hits)} 处：\n")
    for h in hits:
        print(f"  📄 {h['file']}:{h['lineno']}  （{h['title'][:40]}）")
        body = h["text"].replace("\n", "\n     ")
        print(f"     {body}\n")
    return 0


def cmd_list(args):
    rows = search_mod.list_chapters()
    if not rows:
        print("没找到 chapters/ 目录。")
        return 1
    print(f"\n共 {len(rows)} 章：\n")
    total = 0
    for fn, title, n in rows:
        total += n
        print(f"  {fn:<34} {n:>5} 行   {title[:44]}")
    print(f"\n  合计 {total} 行")
    return 0


def cmd_open(args):
    key = args.chapter.strip()
    d = chapters_dir()
    target = None
    for p in sorted(d.glob("*.md")):
        if p.stem == key or p.stem.startswith(key) or p.name == key:
            target = p
            break
    if not target:
        for p in sorted(d.glob("*.md")):
            if key.lstrip("0") in p.stem or key in p.name:
                target = p
                break
    if not target:
        print(f"没找到第 {key} 章。`handbook list` 看编号。")
        return 1
    slug = target.stem
    print(f"📄 {target.name}")
    print(f"   本地：{target}")
    print(f"   在线：{__site__}{'chapters/' + slug if not slug.startswith('99') else 'chapters/' + slug}")
    print(f"   原文：{__repo__}/blob/main/chapters/{target.name}")
    return 0


def cmd_doctor(args):
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"路径不存在：{root}")
        return 1
    report = doctor_mod.scan_project(root)
    if args.md:
        print(doctor_mod.to_markdown(report))
        return exit_code_for(report, args)
    if args.json:
        # --json 只吐机器可读结果（给人看的那份走默认输出或 --md），
        # 这样 `handbook doctor . --json | jq .total` 才能真正跑通，也方便 GitHub Action 取值。
        print(json.dumps({
            "total": report["total"],
            "max": report["max"],
            "grade": report["grade"],
            "verdict": report["verdict"],
            "files": report["files"],
            "pillars": {r["pillar"]: r["score"] for r in report["results"]},
            "weakest": report["weakest"]["pillar"],
            "findings": report.get("findings", []),
        }, ensure_ascii=False, indent=2))
        return exit_code_for(report, args)
    print(doctor_mod.render(report))
    return exit_code_for(report, args)


def exit_code_for(report, args):
    """给 CI 用：低于阈值就红。默认关闭，避免本地随手一跑就非零退出。"""
    if getattr(args, "exit_code", False):
        return 0 if report["total"] >= args.min_score else 1
    return 0


def _level_arg(value):
    text = str(value).strip().upper()
    if text not in ros.LEVELS:
        raise argparse.ArgumentTypeError("level must be one of: {}".format(", ".join(ros.LEVELS)))
    return text


def _score_arg(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("score must be an integer between 0 and 100")
    if not 0 <= number <= 100:
        raise argparse.ArgumentTypeError("score must be between 0 and 100")
    return number


def _write_text(path_value, text):
    """显式输出路径 + 原子写入；不创建父目录，避免悄悄写错位置。"""
    target = Path(path_value).resolve()
    parent = target.parent
    if not parent.is_dir():
        print("输出目录不存在：{}".format(parent), file=sys.stderr)
        return False
    fd, tmp_name = tempfile.mkstemp(prefix=".handbook-", dir=str(parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    except OSError as exc:
        print("写入失败：{}".format(exc), file=sys.stderr)
        return False
    finally:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    return True


def _contract_error(exc, args):
    """契约错误：--json 时仍输出机器可读错误，退出码固定为 2。"""
    if getattr(args, "json", False):
        payload = {
            "schema_version": 1,
            "root": ".",
            "tool": {"name": "agent-handbook", "version": __version__},
            "error": {"code": exc.code, "message": exc.message, "field": exc.field},
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("❌ 契约不合法（{}）：{}".format(exc.code, exc.message), file=sys.stderr)
        print("   契约必须是版本化 JSON 或安全 YAML 子集；见 docs/agent-ros.md。", file=sys.stderr)
    return 2


def _load_ros(args):
    root = Path(args.path).resolve()
    if not root.is_dir():
        print("路径不存在或不是目录：{}".format(root), file=sys.stderr)
        return None, None, 1
    try:
        assessment, _contract = ros.load_assessment(root, getattr(args, "contract", None))
    except ros.ContractError as exc:
        return None, None, _contract_error(exc, args)
    return root, assessment, 0


def _gate_active(args):
    return getattr(args, "min_level", None) is not None or getattr(args, "min_score", None) is not None


def cmd_assess(args):
    _root, assessment, code = _load_ros(args)
    if assessment is None:
        return code
    gate = None
    if _gate_active(args):
        gate = ros.evaluate_gate(assessment, args.min_level, args.min_score)
    if args.json:
        text = json.dumps(ros.to_dict(assessment, gate), ensure_ascii=False, indent=2) + "\n"
    elif args.md:
        text = ros.to_markdown(assessment, gate) + "\n"
    else:
        text = ros.to_terminal(assessment, gate) + "\n"
    if args.output:
        if not _write_text(args.output, text):
            return 2
    else:
        sys.stdout.write(text)
    if gate is not None and not gate["passed"]:
        return 1
    return 0


def cmd_report(args):
    _root, assessment, code = _load_ros(args)
    if assessment is None:
        return code
    gate = None
    if _gate_active(args):
        gate = ros.evaluate_gate(assessment, args.min_level, args.min_score)
    if args.format == "json":
        text = json.dumps(ros.to_dict(assessment, gate), ensure_ascii=False, indent=2) + "\n"
    else:
        text = ros.to_markdown(assessment, gate, detailed=True) + "\n"
    if args.output:
        if not _write_text(args.output, text):
            return 2
        print("✅ 报告已写入 {}".format(Path(args.output).resolve()), file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0



def cmd_new(args):
    try:
        root = scaffold.create(args.name, Path(args.dir).resolve() if args.dir else None)
    except FileExistsError as e:
        print(f"❌ {e}")
        return 1
    print(f"\n✅ 已生成 {root}\n")
    for f in sorted(root.iterdir()):
        print(f"   {f.name}")
    print("\n下一步：")
    print(f"   cd {root}")
    print("   cp .env.example .env    # 填上模型地址与 Key")
    print('   python main.py "你的任务"')
    print("   handbook assess .       # 当前为 E1：声明已写，证据待补")
    print("   handbook doctor .       # 旧版五支柱启发式扫描")
    return 0


def cmd_stars(args):
    p = data_dir() / "stars.json"
    if not p.exists():
        print("没有找到 data/stars.json（每周五自动刷新）。")
        return 1
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        print("读取失败：", e)
        return 1
    print("\n⭐ 框架热度（%s 快照）\n" % (data[0].get("snapshot_date", "?") if data else "?"))
    print(f"{'项目':<20}{'Stars':>12}   最新版本")
    print("-" * 52)
    for item in sorted(data, key=lambda x: -x.get("stars", 0)):
        rel = item.get("latest_release") or "—"
        print(f"{item['name']:<20}{item.get('stars_formatted', 'N/A'):>12}   {rel}")
    print()
    return 0


def build_parser():
    ap = argparse.ArgumentParser(
        prog="handbook",
        description="AI Agent 实战手册命令行工具：检索 31 章、Harness 体检、Agent ROS 证据评估与评审报告",
    )
    ap.add_argument("-v", "--version", action="version", version=BANNER)
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("search", help="31 章全文检索")
    p.add_argument("query", help="关键词，空格分词")
    p.add_argument("-n", "--limit", type=int, default=8)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("list", help="列出全部章节")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("open", help="给出某章的本地路径与在线地址")
    p.add_argument("chapter", help="章节号，如 25 / 07 / 99")
    p.set_defaults(func=cmd_open)

    p = sub.add_parser("doctor", help="按 Harness 五支柱给 Agent 项目体检")
    p.add_argument("path", nargs="?", default=".", help="项目路径，默认当前目录")
    p.add_argument("--json", action="store_true", help="额外输出机器可读结果")
    p.add_argument("--md", action="store_true", help="输出 Markdown 表格（可直接贴进 issue / README）")
    p.add_argument("--exit-code", action="store_true", help="总分低于阈值时以非零码退出（给 CI 用）")
    p.add_argument("--min-score", type=int, default=6, help="配合 --exit-code 的阈值，默认 6/10")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("assess", help="按 Agent ROS 八维评估证据等级（E0–E4）")
    p.add_argument("path", nargs="?", default=".", help="项目路径，默认当前目录")
    p.add_argument(
        "--contract",
        default=None,
        help="契约路径（相对项目根），默认自动查找 handbook.contract.{json,yaml,yml}",
    )
    group = p.add_mutually_exclusive_group()
    group.add_argument("--json", action="store_true", help="输出机器可读 JSON（确定性）")
    group.add_argument("--md", action="store_true", help="输出 Markdown 表格")
    p.add_argument("--min-level", type=_level_arg, default=None, help="CI 门禁：最低总体等级 E0–E4")
    p.add_argument("--min-score", type=_score_arg, default=None, help="CI 门禁：最低总分 0–100")
    p.add_argument("--exit-code", action="store_true", help="保留参数；门禁由 --min-level/--min-score 触发")
    p.add_argument("-o", "--output", default=None, help="写入文件而不是标准输出")
    p.set_defaults(func=cmd_assess)

    p = sub.add_parser("report", help="生成自包含的 Agent ROS 评审报告（Markdown/JSON）")
    p.add_argument("path", nargs="?", default=".", help="项目路径，默认当前目录")
    p.add_argument("--contract", default=None, help="契约路径（相对项目根）")
    p.add_argument("--format", choices=("md", "json"), default="md", help="输出格式，默认 Markdown")
    p.add_argument("--min-level", type=_level_arg, default=None, help="可选：在报告中附带门禁结论")
    p.add_argument("--min-score", type=_score_arg, default=None, help="可选：在报告中附带门禁结论")
    p.add_argument("-o", "--output", default=None, help="写入文件而不是标准输出")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("new", help="生成一个自带 Harness 的 Agent 项目")
    p.add_argument("name", help="项目名")
    p.add_argument("-d", "--dir", default=None, help="生成到哪个目录，默认当前")
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("stars", help="打印框架热度表")
    p.set_defaults(func=cmd_stars)

    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        print("\n💡 先试这几条：")
        print("   handbook search 上下文压缩")
        print("   handbook doctor .")
        print("   handbook assess . --md")
        print("   handbook report . -o agent-ros-report.md\n")
        return 0
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())

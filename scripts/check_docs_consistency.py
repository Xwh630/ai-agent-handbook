#!/usr/bin/env python3
"""Cheap deterministic checks for Markdown links, chapters, nav, and v2 terms."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "site", "site-content", "dist", "build"}
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"(?ms)^\s*(```+|~~~+).*?^\s*\1\s*$")
V2_TERMS = (
    "Agent ROS",
    "E0",
    "E1",
    "E2",
    "E3",
    "E4",
    "outcome",
    "context",
    "state",
    "recovery",
    "authority",
    "observability",
    "evaluation",
    "economics",
)


def markdown_files(root: Path):
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if relative.as_posix().startswith(("src/agent_handbook/chapters/", "src/agent_handbook/data/")):
            continue
        if relative.as_posix() == "radar/TEMPLATE.md":
            continue
        yield path


def strip_code(text: str) -> str:
    return FENCE_RE.sub("", text)


def slugify(title: str) -> str:
    title = re.sub(r"[`*_~]", "", title).strip().lower()
    title = re.sub(r"[^\w\-\s]", "", title, flags=re.UNICODE)
    return re.sub(r"\s", "-", title)


def headings(text: str):
    result = set()
    counts = {}
    in_fence = False
    for line in text.splitlines():
        if re.match(r"^\s*(```+|~~~+)", line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not match:
            continue
        slug = slugify(match.group(1))
        index = counts.get(slug, 0)
        counts[slug] = index + 1
        result.add(slug if index == 0 else f"{slug}-{index}")
    return result


def nav_targets(config: Path):
    targets = []
    for line in config.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*-\s+[^:]+:\s*([^#]+?)\s*(?:#.*)?$", line)
        if match and ".md" in match.group(1):
            targets.append(match.group(1).strip())
    return targets


def check(root: Path):
    errors = []
    stats = {"markdown_files": 0, "internal_links": 0, "chapters": 0, "nav_targets": 0}
    files = list(markdown_files(root))
    stats["markdown_files"] = len(files)
    anchors = {}
    texts = {}

    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        texts[path] = text
        anchors[path] = headings(strip_code(text))

    for path in files:
        text = strip_code(texts[path])
        for match in LINK_RE.finditer(text):
            raw = match.group(1).strip()
            if raw.startswith("<") and raw.endswith(">"):
                raw = raw[1:-1]
            parts = urlsplit(raw)
            if parts.scheme or parts.netloc or raw.startswith(("mailto:", "tel:", "data:")):
                continue
            if not parts.path:
                target = path
            else:
                decoded = unquote(parts.path)
                candidate = Path(decoded)
                if candidate.is_absolute():
                    errors.append(f"{path.relative_to(root)}: unsafe local link {raw}")
                    continue
                target = (path.parent / candidate).resolve()
                try:
                    target.relative_to(root.resolve())
                except ValueError:
                    errors.append(f"{path.relative_to(root)}: link escapes root {raw}")
                    continue
            stats["internal_links"] += 1
            if not target.exists():
                errors.append(f"{path.relative_to(root)}: missing link target {raw}")
                continue
            if parts.fragment and target.suffix.lower() == ".md":
                fragment = unquote(parts.fragment)
                if fragment not in anchors.get(target, set()):
                    errors.append(f"{path.relative_to(root)}: missing anchor {raw}")

    chapter_files = sorted((root / "chapters").glob("[0-9][0-9]-*.md"))
    expected = [f"{number:02d}" for number in range(31)] + ["99"]
    actual = [path.name[:2] for path in chapter_files]
    stats["chapters"] = len(chapter_files)
    if actual != expected:
        errors.append(f"chapters: expected numbers {expected}, got {actual}")
    for path in chapter_files:
        body = strip_code(texts.get(path, path.read_text(encoding="utf-8-sig")))
        h1 = re.findall(r"(?m)^#\s+.+$", body)
        if len(h1) != 1:
            errors.append(f"{path.relative_to(root)}: expected exactly one H1, got {len(h1)}")
        if not re.search(r"最后校验:\s*\d{4}-\d{2}-\d{2}", body):
            errors.append(f"{path.relative_to(root)}: missing or invalid 最后校验 date")

    config = root / "mkdocs.yml"
    for target in nav_targets(config):
        stats["nav_targets"] += 1
        if not (root / target).exists():
            errors.append(f"mkdocs.yml: missing nav target {target}")

    required_docs = [
        "docs/v2-quickstart.md",
        "docs/agent-ros.md",
        "docs/v2-product-review.md",
        "docs/red-team-review.md",
        "docs/release-checklist-v2.md",
        "docs/content-architecture.md",
    ]
    for relative in required_docs:
        path = root / relative
        if not path.exists():
            errors.append(f"missing v2 document {relative}")
            continue
        text = texts.get(path, path.read_text(encoding="utf-8"))
        if relative == "docs/agent-ros.md":
            for term in V2_TERMS:
                if term not in text:
                    errors.append(f"{relative}: missing v2 term {term}")

    quickstart = root / "docs/v2-quickstart.md"
    if quickstart.exists() and "handbook assess . --json" not in quickstart.read_text(encoding="utf-8"):
        errors.append("docs/v2-quickstart.md: first assess command is missing")

    return errors, stats


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    parser.add_argument("--json", action="store_true", help="emit machine-readable result")
    args = parser.parse_args(argv)
    errors, stats = check(args.root.resolve())
    if args.json:
        print(json.dumps({"ok": not errors, "stats": stats, "errors": errors}, ensure_ascii=False, indent=2))
    elif errors:
        print("Documentation consistency check FAILED:")
        for error in errors:
            print(f"  - {error}")
    else:
        print(
            "OK: {markdown_files} Markdown files, {internal_links} internal links, "
            "{chapters} chapters, {nav_targets} nav targets; v2 terms consistent".format(**stats)
        )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

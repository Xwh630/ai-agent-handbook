"""Shared helpers for the Agent ROS unittest suite."""

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_json(path: Path, payload: Any) -> None:
    write_text(path, json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def evidence(kind: str, path: Optional[str] = None, **assertions: Any) -> Dict[str, Any]:
    item: Dict[str, Any] = {"kind": kind}
    if path is not None:
        item["path"] = path
    if assertions:
        item["assert"] = assertions
    return item


def dimension(claim: str, items: Iterable[Dict[str, Any]] = ()) -> Dict[str, Any]:
    return {"claim": claim, "evidence": list(items)}


def contract_payload(
    dimensions: Optional[Dict[str, Any]] = None,
    *,
    name: str = "test-agent",
    version: int = 1,
    options: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "version": version,
        "agent": {"name": name, "entrypoint": "agent.py"},
        "dimensions": dimensions if dimensions is not None else {},
    }
    if options is not None:
        payload["options"] = options
    return payload


def all_dimensions(
    *,
    claim: str = "claim",
    items: Iterable[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    keys = (
        "outcome",
        "context",
        "state",
        "recovery",
        "authority",
        "observability",
        "evaluation",
        "economics",
    )
    return {key: dimension(claim, items) for key in keys}


def make_project(root: Path, payload: Dict[str, Any], files: Optional[Dict[str, str]] = None) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    write_json(root / "handbook.contract.json", payload)
    for name, content in (files or {}).items():
        target = root / name
        write_text(target, content)
    return root


def level_map(assessment) -> Dict[str, str]:
    return {item.key: item.level for item in assessment.dimensions}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def listed_files(root: Path) -> List[str]:
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())

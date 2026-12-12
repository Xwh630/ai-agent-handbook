"""证据校验：只读、保守、可解释。

一条证据的判定顺序是固定的：路径安全 → 存在 → 是普通文件 → 大小上限 →
UTF-8 文本 → 声明式断言。任何一步失败都给出稳定的 reason code，报告里
不会出现「看起来像通过」的模糊状态。

刻意不支持执行命令：契约来自不可信仓库，评估器不运行它提供的任何命令。
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .contract import EvidenceSpec
from .paths import PathSafetyError, resolve_within

MAX_EVIDENCE_BYTES = 1024 * 1024
MAX_TOTAL_EVIDENCE_BYTES = 8 * 1024 * 1024
MAX_DETAIL_CHARS = 240

STATUS_VERIFIED = "verified"
STATUS_FAILED = "failed"
STATUS_MISSING = "missing"
STATUS_UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class EvidenceResult:
    index: int
    kind: str
    path: Optional[str]
    status: str
    reason: str
    detail: str
    checks: Tuple[str, ...] = ()
    size_bytes: int = 0

    @property
    def verified(self) -> bool:
        return self.status == STATUS_VERIFIED


def _short(text: str) -> str:
    text = str(text).replace("\r", " ").replace("\n", " ")
    if len(text) > MAX_DETAIL_CHARS:
        return text[: MAX_DETAIL_CHARS - 3] + "..."
    return text


def _get_json_path(document: Any, json_path: str) -> Tuple[bool, Any]:
    current = document
    for part in json_path.split("."):
        if isinstance(current, dict):
            if part not in current:
                return False, None
            current = current[part]
        elif isinstance(current, list):
            if not part.isdigit():
                return False, None
            index = int(part)
            if index >= len(current):
                return False, None
            current = current[index]
        else:
            return False, None
    return True, current


def _values_equal(left: Any, right: Any) -> bool:
    # YAML/JSON 里 true 和 1 在 Python 中相等，但契约比较必须区分它们。
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return float(left) == float(right)
    return left == right


def _check_assertions(
    assertions: Mapping[str, Any], text: str, size: int
) -> Tuple[bool, str, str, List[str]]:
    """返回 (ok, reason, detail, checks)。"""
    checks: List[str] = []
    if "min_bytes" in assertions:
        checks.append("min_bytes")
        if size < int(assertions["min_bytes"]):
            return False, "assertion_failed:min_bytes", "file has {} bytes, expected at least {}".format(
                size, assertions["min_bytes"]
            ), checks

    for key in ("contains", "not_contains"):
        if key not in assertions:
            continue
        expected = assertions[key]
        needles = [expected] if isinstance(expected, str) else list(expected)
        checks.append(key)
        for needle in needles:
            present = needle in text
            if key == "contains" and not present:
                return False, "assertion_failed:contains", "missing required text: {!r}".format(
                    _short(needle)
                ), checks
            if key == "not_contains" and present:
                return False, "assertion_failed:not_contains", "found forbidden text: {!r}".format(
                    _short(needle)
                ), checks

    if "json_path" in assertions:
        json_path = assertions["json_path"]
        checks.append("json_path:{}".format(json_path))
        try:
            document = json.loads(text)
        except json.JSONDecodeError as exc:
            return False, "invalid_json", "file is not valid JSON: {}".format(exc), checks
        found, value = _get_json_path(document, json_path)
        if not found:
            return False, "json_path_missing", "JSON path not found: {}".format(json_path), checks
        if "equals" in assertions:
            checks.append("equals")
            if not _values_equal(value, assertions["equals"]):
                return False, "assertion_failed:equals", "{} is {!r}, expected {!r}".format(
                    json_path, _short(repr(value)), _short(repr(assertions["equals"]))
                ), checks
        for key, comparator in (("min_value", ">="), ("max_value", "<=")):
            if key not in assertions:
                continue
            checks.append(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False, "assertion_failed:{}".format(key), "{} is not a number: {!r}".format(
                    json_path, _short(repr(value))
                ), checks
            bound = assertions[key]
            if key == "min_value" and value < bound:
                return False, "assertion_failed:min_value", "{} is {}, expected >= {}".format(
                    json_path, value, bound
                ), checks
            if key == "max_value" and value > bound:
                return False, "assertion_failed:max_value", "{} is {}, expected <= {}".format(
                    json_path, value, bound
                ), checks

    return True, "ok", "", checks


def inspect_evidence(
    spec: EvidenceSpec,
    root: Path,
    index: int = 0,
    byte_budget: Optional[int] = None,
) -> EvidenceResult:
    """校验单条证据，永不抛异常（路径/IO 错误都转成失败状态）。"""
    if spec.kind == "command":
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_UNSUPPORTED,
            reason="command_execution_disabled",
            detail="command evidence is never executed; use a committed artifact instead",
        )
    if spec.path is None:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=None,
            status=STATUS_FAILED,
            reason="missing_path",
            detail="evidence has no path",
        )
    try:
        candidate = resolve_within(root, spec.path, field="evidence path")
    except PathSafetyError as exc:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason=exc.code,
            detail=exc.message,
        )
    try:
        exists = candidate.exists()
    except OSError:
        exists = False
    if not exists:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_MISSING,
            reason="file_missing",
            detail="referenced file does not exist",
        )
    if not candidate.is_file():
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="not_a_file",
            detail="referenced path is not a regular file",
        )
    try:
        size = os.path.getsize(candidate)
    except OSError as exc:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="unreadable",
            detail="cannot stat file: {}".format(_short(exc)),
        )
    if size == 0:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="empty_file",
            detail="referenced file is empty",
        )
    if size > MAX_EVIDENCE_BYTES:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="file_too_large",
            detail="file is {} bytes, limit is {}".format(size, MAX_EVIDENCE_BYTES),
            size_bytes=size,
        )
    if byte_budget is not None and size > byte_budget:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="total_size_limit",
            detail="total evidence budget would be exceeded",
            size_bytes=size,
        )
    try:
        raw = candidate.read_bytes()
    except OSError as exc:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="unreadable",
            detail="cannot read file: {}".format(_short(exc)),
        )
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="not_utf8",
            detail="evidence must be UTF-8 text",
            size_bytes=size,
        )
    ok, reason, detail, checks = _check_assertions(spec.assertions, text, size)
    checks = ["exists", "non_empty", "utf8"] + checks
    if not ok:
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason=reason,
            detail=detail,
            checks=tuple(checks),
            size_bytes=size,
        )
    if spec.kind == "ci" and "handbook assess" not in text:
        # CI 证据必须真的调用本评估器的门禁；随便一个 workflow 文件不算持续验证。
        return EvidenceResult(
            index=index,
            kind=spec.kind,
            path=spec.path,
            status=STATUS_FAILED,
            reason="ci_gate_missing",
            detail="CI evidence must invoke `handbook assess`",
            checks=tuple(checks),
            size_bytes=size,
        )
    return EvidenceResult(
        index=index,
        kind=spec.kind,
        path=spec.path,
        status=STATUS_VERIFIED,
        reason="ok",
        detail="inspected (not re-executed)",
        checks=tuple(checks),
        size_bytes=size,
    )


def inspect_all(specs: Tuple[EvidenceSpec, ...], root: Path) -> Tuple[EvidenceResult, ...]:
    results: List[EvidenceResult] = []
    remaining = MAX_TOTAL_EVIDENCE_BYTES
    for index, spec in enumerate(specs):
        result = inspect_evidence(spec, root, index=index, byte_budget=remaining)
        results.append(result)
        if result.size_bytes:
            remaining = max(0, remaining - result.size_bytes)
    return tuple(results)

"""评估引擎：把契约 + 证据折成每维度等级、总分、置信度与缺口原因。

等级判定规则（写死在代码里，作者不能自报）：

- E0：没有 claim。证据再多也不算「声明」。
- E1：有 claim，但没有可验证的运行产物。
- E2：至少一个可验证的运行产物（trace/replay/checkpoint/report/cost/eval）。
- E3：E2 + 测试定义（test/adversarial）+ 结果产物（eval/report/replay）。
- E4：E3 + CI 门禁证据 + 监控/指标证据。

总分 = Σ(维度权重 × 等级折合比例)，满分 100。总体等级取八个维度的
最低值（短板决定水位），而不是平均值——这正是「生产可用」的含义。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .contract import Contract
from .evidence import (
    STATUS_FAILED,
    STATUS_MISSING,
    STATUS_UNSUPPORTED,
    STATUS_VERIFIED,
    EvidenceResult,
    inspect_all,
)
from .model import (
    CI_KINDS,
    DIMENSIONS,
    DISCLAIMER,
    LEVEL_CONFIDENCE,
    LEVEL_LABELS,
    LEVEL_POINTS,
    LEVELS,
    MONITOR_KINDS,
    RESULT_KINDS,
    RUN_ARTIFACT_KINDS,
    SCHEMA_VERSION,
    TEST_KINDS,
    Dimension,
    level_index,
)

MAX_REASONS = 24


@dataclass(frozen=True)
class Reason:
    code: str
    detail: str = ""


@dataclass(frozen=True)
class DimensionAssessment:
    key: str
    name: str
    weight: int
    question: str
    remediation: str
    claim: str
    level: str
    points: float
    confidence: float
    evidence: Tuple[EvidenceResult, ...]
    reasons: Tuple[Reason, ...]


@dataclass(frozen=True)
class Assessment:
    root: Path
    contract: Optional[Contract]
    contract_relpath: Optional[str]
    dimensions: Tuple[DimensionAssessment, ...]
    level: str
    score: int
    confidence: float
    warnings: Tuple[str, ...]

    def dimension(self, key: str) -> DimensionAssessment:
        for item in self.dimensions:
            if item.key == key:
                return item
        raise KeyError(key)


def _level_for_dimension(
    claim: str, results: Tuple[EvidenceResult, ...]
) -> Tuple[str, Tuple[Reason, ...]]:
    reasons: List[Reason] = []
    verified = [item for item in results if item.status == STATUS_VERIFIED]

    failed = [item for item in results if item.status == STATUS_FAILED]
    missing = [item for item in results if item.status == STATUS_MISSING]
    unsupported = [item for item in results if item.status == STATUS_UNSUPPORTED]
    for item in failed:
        reasons.append(Reason("evidence_failed", "{}: {} ({})".format(item.path, item.reason, item.detail)))
    for item in missing:
        reasons.append(Reason("evidence_missing", "{}: {}".format(item.path, item.detail)))
    for item in unsupported:
        reasons.append(Reason("evidence_unsupported", "{}: {}".format(item.path, item.detail)))

    if not claim:
        reasons.append(Reason("claim_missing", "dimension has no claim"))
        return "E0", tuple(reasons[:MAX_REASONS])
    if not results:
        reasons.append(Reason("no_evidence", "claim is not backed by any evidence"))
        return "E1", tuple(reasons[:MAX_REASONS])
    if not verified:
        reasons.append(Reason("no_verified_evidence", "no evidence passed inspection"))
        return "E1", tuple(reasons[:MAX_REASONS])

    kinds = {item.kind for item in verified}
    if not (kinds & RUN_ARTIFACT_KINDS):
        reasons.append(
            Reason(
                "no_run_artifact",
                "only static evidence was verified; add a trace/report/checkpoint/cost/eval artifact",
            )
        )
        return "E1", tuple(reasons[:MAX_REASONS])

    level = "E2"
    has_test = bool(kinds & TEST_KINDS)
    has_result = bool(kinds & RESULT_KINDS)
    if not has_test:
        reasons.append(Reason("test_definition_missing", "E3 requires a test or adversarial definition"))
    if not has_result:
        reasons.append(Reason("result_artifact_missing", "E3 requires an eval/report/replay result artifact"))
    if has_test and has_result:
        level = "E3"
        has_ci = bool(kinds & CI_KINDS)
        has_monitor = bool(kinds & MONITOR_KINDS)
        if not has_ci:
            reasons.append(Reason("ci_evidence_missing", "E4 requires a CI gate that runs `handbook assess`"))
        if not has_monitor:
            reasons.append(Reason("monitor_evidence_missing", "E4 requires a monitor config or metric artifact"))
        if has_ci and has_monitor:
            level = "E4"
    return level, tuple(reasons[:MAX_REASONS])


def _confidence_for(level: str, results: Tuple[EvidenceResult, ...]) -> float:
    if level == "E0":
        return 0.0
    total = len(results)
    verified = sum(1 for item in results if item.status == STATUS_VERIFIED)
    ratio = (verified / total) if total else 0.0
    # 全部证据通过时保留等级基准；有失败证据时按通过比例压低。
    value = LEVEL_CONFIDENCE[level] * (0.5 + 0.5 * ratio)
    return round(value, 3)


def _overall_confidence(dimensions: Tuple[DimensionAssessment, ...]) -> float:
    total_weight = sum(item.weight for item in dimensions)
    if not total_weight:
        return 0.0
    weighted = sum(item.confidence * item.weight for item in dimensions) / total_weight
    return round(weighted, 3)


def confidence_label(score: float) -> str:
    if score >= 0.75:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


def _contract_relpath(contract: Optional[Contract], root: Path) -> Optional[str]:
    if contract is None:
        return None
    try:
        return contract.source.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        # load_contract 已保证在 root 内，这里只是防御。
        return contract.source.name


def assess(root: Path, contract: Optional[Contract] = None) -> Assessment:
    """评估一个已加载的契约；contract=None 表示目录里没有契约。"""
    root = root.resolve()
    dimensions: List[DimensionAssessment] = []
    warnings: List[str] = list(contract.warnings) if contract else []

    for dimension in DIMENSIONS:
        spec = contract.dimension(dimension.key) if contract is not None else None
        claim = spec.claim if spec is not None else ""
        results = inspect_all(spec.evidence, root) if spec is not None else ()
        if contract is None:
            level, reasons = "E0", (Reason("contract_missing", "no handbook.contract.{json,yaml,yml} found"),)
        else:
            level, reasons = _level_for_dimension(claim, results)
        points = round(dimension.weight * LEVEL_POINTS[level], 2)
        dimensions.append(
            DimensionAssessment(
                key=dimension.key,
                name=dimension.name,
                weight=dimension.weight,
                question=dimension.question,
                remediation=dimension.remediation,
                claim=claim,
                level=level,
                points=points,
                confidence=_confidence_for(level, results),
                evidence=results,
                reasons=reasons,
            )
        )

    overall_index = min(level_index(item.level) for item in dimensions)
    overall_level = LEVELS[overall_index]
    score = int(round(sum(item.points for item in dimensions)))
    return Assessment(
        root=root,
        contract=contract,
        contract_relpath=_contract_relpath(contract, root),
        dimensions=tuple(dimensions),
        level=overall_level,
        score=score,
        confidence=_overall_confidence(tuple(dimensions)),
        warnings=tuple(warnings),
    )


def evaluate_gate(
    assessment: Assessment,
    min_level: Optional[str] = None,
    min_score: Optional[int] = None,
) -> Dict[str, Any]:
    """计算 CI 门禁结果。两项都未设置时 active=False。"""
    active = min_level is not None or min_score is not None
    passed = True
    reasons: List[str] = []
    if min_level is not None:
        if level_index(assessment.level) < level_index(min_level):
            passed = False
            reasons.append(
                "overall level {} is below required {}".format(assessment.level, min_level)
            )
    if min_score is not None:
        if assessment.score < min_score:
            passed = False
            reasons.append("score {} is below required {}".format(assessment.score, min_score))
    return {
        "active": active,
        "min_level": min_level,
        "min_score": min_score,
        "passed": passed if active else None,
        "reasons": reasons,
    }


def _evidence_dict(item: EvidenceResult) -> Dict[str, Any]:
    return {
        "index": item.index,
        "kind": item.kind,
        "path": item.path,
        "status": item.status,
        "reason": item.reason,
        "detail": item.detail,
        "checks": list(item.checks),
        "size_bytes": item.size_bytes,
    }


def summary_counts(assessment: Assessment) -> Dict[str, int]:
    counts = {
        STATUS_VERIFIED: 0,
        STATUS_FAILED: 0,
        STATUS_MISSING: 0,
        STATUS_UNSUPPORTED: 0,
    }
    for dimension in assessment.dimensions:
        for item in dimension.evidence:
            counts[item.status] = counts.get(item.status, 0) + 1
    counts["dimensions_at_e3_plus"] = sum(
        1 for item in assessment.dimensions if level_index(item.level) >= level_index("E3")
    )
    counts["dimensions_at_e4"] = sum(1 for item in assessment.dimensions if item.level == "E4")
    return counts


def next_action(assessment: Assessment) -> Dict[str, Any]:
    """Return one deterministic, risk-first action for human and CI consumers."""
    weakest = sorted(
        assessment.dimensions,
        key=lambda item: (
            level_index(item.level),
            item.points,
            {dimension.key: index for index, dimension in enumerate(DIMENSIONS)}[item.key],
        ),
    )[0]
    if weakest.level == "E4":
        return {
            "priority": 0,
            "dimension": weakest.key,
            "reason_code": "maintain",
            "command": "handbook assess . --json",
        }
    reason_code = weakest.reasons[0].code if weakest.reasons else "evidence_gap"
    return {
        "priority": 1,
        "dimension": weakest.key,
        "reason_code": reason_code,
        "command": "handbook report . -o agent-ros-report.md",
    }


def to_dict(assessment: Assessment, gate: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """稳定的机器可读结构：无时间戳、相对路径、固定顺序。"""
    contract = assessment.contract
    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "root": ".",
        "contract": None,
        "level": assessment.level,
        "level_label": LEVEL_LABELS[assessment.level],
        "score": assessment.score,
        "max_score": 100,
        "confidence": {
            "score": assessment.confidence,
            "label": confidence_label(assessment.confidence),
        },
        "dimensions": [],
        "summary": summary_counts(assessment),
        "next_action": next_action(assessment),
        "warnings": list(assessment.warnings),
        "disclaimer": DISCLAIMER,
    }
    if contract is not None:
        payload["contract"] = {
            "path": assessment.contract_relpath,
            "version": contract.version,
            "agent": {
                "name": contract.agent_name,
                "entrypoint": contract.entrypoint,
                "description": contract.description,
            },
        }
    for dimension in assessment.dimensions:
        payload["dimensions"].append(
            {
                "key": dimension.key,
                "name": dimension.name,
                "weight": dimension.weight,
                "question": dimension.question,
                "claim": dimension.claim,
                "level": dimension.level,
                "level_label": LEVEL_LABELS[dimension.level],
                "points": dimension.points,
                "confidence": dimension.confidence,
                "evidence": [_evidence_dict(item) for item in dimension.evidence],
                "reasons": [{"code": reason.code, "detail": reason.detail} for reason in dimension.reasons],
                "remediation": dimension.remediation,
            }
        )
    if gate is not None:
        payload["gate"] = gate
    return payload

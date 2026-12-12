"""终端 / Markdown / JSON 渲染。

所有输出都必须是确定的：不打印当前时间、不使用绝对路径、不依赖字典
偶然顺序。CI 才能用「两次运行 diff 为空」来守护输出稳定性。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .assess import Assessment, DimensionAssessment, confidence_label, summary_counts
from .model import DISCLAIMER, LEVELS, LEVEL_LABELS, level_index


def _cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def _gate_line(gate: Optional[Dict[str, Any]]) -> str:
    if not gate or not gate.get("active"):
        return "未启用门禁（仅报告）"
    state = "通过" if gate.get("passed") else "失败"
    parts = []
    if gate.get("min_level"):
        parts.append("最低等级 {}".format(gate["min_level"]))
    if gate.get("min_score") is not None:
        parts.append("最低分 {}".format(gate["min_score"]))
    suffix = "；".join(gate.get("reasons") or [])
    return "门禁{}（{}）{}".format(state, "，".join(parts), "：" + suffix if suffix else "")


def _next_step(item: DimensionAssessment) -> str:
    codes = {reason.code for reason in item.reasons}
    if item.level == "E3" and ({"ci_evidence_missing", "monitor_evidence_missing"} & codes):
        return "把 `handbook assess --min-level E3` 接进 CI，并留下监控配置/指标产物，目标 E4。"
    if "test_definition_missing" in codes:
        return "补一个 test 或 adversarial 测试文件，并把测试结果写成 eval/report 产物。"
    if "result_artifact_missing" in codes:
        return "补一个 eval/report/replay 结果产物，证明测试留下了机器可读结果。"
    if "no_run_artifact" in codes:
        return "不要把静态代码当运行证据：跑一次并留下 trace/report/checkpoint/cost 产物。"
    if {"no_evidence", "claim_missing"} & codes:
        return item.remediation
    return item.remediation


def to_terminal(assessment: Assessment, gate: Optional[Dict[str, Any]] = None) -> str:
    lines: List[str] = []
    lines.append("")
    lines.append("🧭 Agent ROS 评估 · {}".format(assessment.root.name or "."))
    if assessment.contract is None:
        lines.append("   契约：未找到（查找 handbook.contract.json / .yaml / .yml）")
    else:
        lines.append(
            "   契约：{} · v{} · agent={}".format(
                assessment.contract_relpath, assessment.contract.version, assessment.contract.agent_name
            )
        )
    lines.append(
        "   总体：{} · {}/100 · 置信度 {} ({:.2f})".format(
            assessment.level, assessment.score, confidence_label(assessment.confidence), assessment.confidence
        )
    )
    lines.append("   {}".format(_gate_line(gate)))
    lines.append("")
    lines.append("{:<4}{:<10}{:<9}{:<9}{:<8}证据".format("等级", "维度", "权重", "得分", "置信度"))
    lines.append("-" * 78)
    for item in assessment.dimensions:
        counts = [
            sum(1 for ev in item.evidence if ev.status == status)
            for status in ("verified", "failed", "missing", "unsupported")
        ]
        lines.append(
            "{:<6}{:<10}{:<9}{:<9}{:<8}通过{}/失败{}/缺失{}/不支持{}".format(
                item.level,
                item.name,
                "{}%".format(item.weight),
                "{}/{}".format(item.points, item.weight),
                "{:.2f}".format(item.confidence),
                counts[0],
                counts[1],
                counts[2],
                counts[3],
            )
        )
    lines.append("-" * 78)
    weakest = sorted(assessment.dimensions, key=lambda d: (level_index(d.level), d.points))[:2]
    if weakest:
        lines.append("👉 优先补短板：")
        for item in weakest:
            lines.append("   · {}（{}）：{}".format(item.name, item.level, _next_step(item)))
    if assessment.warnings:
        lines.append("")
        lines.append("⚠️ 契约警告：")
        for warning in assessment.warnings:
            lines.append("   · {}".format(warning))
    lines.append("")
    lines.append("ℹ️ {}".format(DISCLAIMER))
    lines.append("")
    return "\n".join(lines)


def _evidence_table(item: DimensionAssessment) -> List[str]:
    out = [
        "| # | kind | 路径 | 状态 | 检查 | 说明 |",
        "|---|------|------|------|------|------|",
    ]
    for ev in item.evidence:
        checks = ", ".join(ev.checks) if ev.checks else "—"
        out.append(
            "| {} | `{}` | `{}` | {} | {} | {} |".format(
                ev.index,
                _cell(ev.kind),
                _cell(ev.path or "—"),
                _cell(ev.status),
                _cell(checks),
                _cell(ev.detail or ev.reason),
            )
        )
    if not item.evidence:
        out.append("| — | — | — | — | — | 没有声明任何证据 |")
    return out


def to_markdown(
    assessment: Assessment,
    gate: Optional[Dict[str, Any]] = None,
    *,
    detailed: bool = False,
) -> str:
    """生成可贴进 issue/PR 的 Markdown；detailed=True 用于 `handbook report`。"""
    contract = assessment.contract
    name = contract.agent_name if contract else "(未声明 agent)"
    out: List[str] = []
    out.append("# Agent ROS 评估报告 · {}".format(name))
    out.append("")
    out.append("> {}".format(DISCLAIMER))
    out.append("")
    out.append("## 结论")
    out.append("")
    out.append("| 项目 | 值 |")
    out.append("|------|----|")
    out.append("| 总体等级 | **{}**（{}） |".format(assessment.level, LEVEL_LABELS[assessment.level]))
    out.append("| 总分 | **{}/100** |".format(assessment.score))
    out.append("| 置信度 | {} ({:.2f}) |".format(confidence_label(assessment.confidence), assessment.confidence))
    out.append("| 契约 | {} |".format("`{}`".format(assessment.contract_relpath) if assessment.contract_relpath else "未找到"))
    out.append("| 门禁 | {} |".format(_cell(_gate_line(gate))))
    out.append("")
    if contract is not None and contract.description:
        out.append(contract.description)
        out.append("")
    if contract is None:
        out.append(
            "没有找到 `handbook.contract.json` / `.yaml` / `.yml`，因此没有任何维度被声明，"
            "总体等级为 E0。先添加契约，再补运行产物。"
        )
        out.append("")

    out.append("## 八维总览")
    out.append("")
    out.append("| 维度 | 等级 | 权重 | 得分 | 置信度 | 证据（通过/失败/缺失/不支持） |")
    out.append("|------|------|------|------|--------|-------------------------------|")
    for item in assessment.dimensions:
        counts = [
            sum(1 for ev in item.evidence if ev.status == status)
            for status in ("verified", "failed", "missing", "unsupported")
        ]
        out.append(
            "| {} | **{}** | {}% | {}/{} | {:.2f} | {} |".format(
                item.name,
                item.level,
                item.weight,
                item.points,
                item.weight,
                item.confidence,
                "/".join(str(value) for value in counts),
            )
        )
    out.append("")
    out.append("总体等级取八个维度的最低值：短板决定水位，平均值不能代表生产可用。")
    out.append("")

    out.append("## 证据阶梯")
    out.append("")
    out.append("| 等级 | 含义 | 判定依据 |")
    out.append("|------|------|----------|")
    out.append("| E0 | 未声明 | 没有 claim |")
    out.append("| E1 | 已声明 | 有 claim，但没有可验证的运行产物 |")
    out.append("| E2 | 有运行产物 | trace / replay / checkpoint / report / cost / eval 至少一个通过校验 |")
    out.append("| E3 | 有测试与结果 | E2 + 测试定义（test/adversarial）+ 结果产物（eval/report/replay） |")
    out.append("| E4 | 持续验证 | E3 + 调用 `handbook assess` 的 CI 门禁 + 监控配置/指标 |")
    out.append("")

    out.append("## 评估器看到了什么")
    out.append("")
    counts = summary_counts(assessment)
    out.append(
        "共校验证据 {} 条：通过 {}、失败 {}、缺失 {}、不支持 {}；达到 E3 及以上的维度 {} 个。".format(
            counts["verified"] + counts["failed"] + counts["missing"] + counts["unsupported"],
            counts["verified"],
            counts["failed"],
            counts["missing"],
            counts["unsupported"],
            counts["dimensions_at_e3_plus"],
        )
    )
    out.append("")
    out.append("- **已声明**：契约里的 claim 文本，属于作者自述。")
    out.append("- **已检查**：被引用文件存在、非空、UTF-8，且声明式断言通过。")
    out.append("- **未复现**：测试是否真的执行、监控是否真的在跑，评估器不执行仓库命令，无法独立证明。")
    out.append("- **命令证据**：一律标记为不支持，不会执行。")
    out.append("")

    if detailed:
        out.append("## 逐维度证据")
        out.append("")
        for item in assessment.dimensions:
            out.append("### {} · {}（{}%）".format(item.name, item.level, item.weight))
            out.append("")
            out.append("**决策问题**：{}".format(item.question))
            out.append("")
            out.append("**声明**：{}".format(item.claim or "（无）"))
            out.append("")
            out.extend(_evidence_table(item))
            out.append("")
            if item.reasons:
                out.append("**缺口/原因**：")
                out.append("")
                for reason in item.reasons:
                    out.append("- `{}`{}".format(reason.code, "：" + reason.detail if reason.detail else ""))
                out.append("")
            out.append("**补证建议**：{}".format(_next_step(item)))
            out.append("")

    out.append("## 下一步")
    out.append("")
    weakest = sorted(assessment.dimensions, key=lambda d: (level_index(d.level), d.points))[:3]
    for index, item in enumerate(weakest, 1):
        out.append("{}. **{}**（{}）：{}".format(index, item.name, item.level, _next_step(item)))
    out.append("")
    out.append("## 复现")
    out.append("")
    out.append("```bash")
    out.append("handbook assess . --md")
    out.append("handbook report . -o agent-ros-report.md")
    out.append("handbook assess . --min-level E3 --exit-code")
    out.append("```")
    out.append("")
    if assessment.warnings:
        out.append("## 契约警告")
        out.append("")
        for warning in assessment.warnings:
            out.append("- {}".format(warning))
        out.append("")
    out.append("---")
    out.append("")
    out.append("由 agent-handbook 生成；等级与分数可复现，证据是否可信仍需人工审查。")
    out.append("")
    return "\n".join(out)

"""Agent ROS 的静态模型：八个能力维度、E0–E4 证据阶梯与权重。

这个模块不读文件、不访问网络，只描述「评估模型本身」，方便测试与文档引用。
所有中文名称面向报告，英文 key 面向契约与机器可读输出。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, FrozenSet, Tuple

SCHEMA_VERSION = 1
CONTRACT_VERSION = 1

LEVELS = ("E0", "E1", "E2", "E3", "E4")
LEVEL_INDEX = {name: index for index, name in enumerate(LEVELS)}

LEVEL_LABELS = {
    "E0": "Undeclared / 未声明",
    "E1": "Declared / 已声明",
    "E2": "Exercised / 有运行产物",
    "E3": "Adversarially tested / 有测试与结果",
    "E4": "Continuously verified / 持续验证",
}

# 级别折合得分比例。阶梯不是线性的：从「说了」到「跑过」比从「跑过」到
# 「被测过」便宜，所以 E1 只值 25%，E2 才过半分。
LEVEL_POINTS = {
    "E0": 0.0,
    "E1": 0.25,
    "E2": 0.55,
    "E3": 0.85,
    "E4": 1.0,
}

# 每个维度的基础置信度：等级越高，判定依赖的证据越多，但「测试是否真的
# 执行过」仍然只能由产物自述，因此 E4 也不给 1.0。
LEVEL_CONFIDENCE = {
    "E0": 0.0,
    "E1": 0.30,
    "E2": 0.60,
    "E3": 0.80,
    "E4": 0.90,
}


@dataclass(frozen=True)
class Dimension:
    key: str
    name: str
    weight: int
    question: str
    remediation: str


DIMENSIONS: Tuple[Dimension, ...] = (
    Dimension(
        "outcome",
        "结果契约",
        15,
        "每次运行是否有机器可检查的终止条件与成功判据？",
        "写一个 outcome 产物（success/terminal/condition）并由测试断言；让 `assess` 能读取它。",
    ),
    Dimension(
        "context",
        "上下文供给",
        10,
        "上下文是否有预算、分层与裁剪证据，而不是无限拼接？",
        "记录 token 预算、实际用量与裁剪次数，跑一次超预算用例并留下 context 产物。",
    ),
    Dimension(
        "state",
        "持久状态",
        12,
        "崩溃或重启后能否从检查点继续，而不是从头再来？",
        "落盘一个带 schema 版本的 checkpoint，覆盖「保存 → 重载 → 继续」的测试。",
    ),
    Dimension(
        "recovery",
        "失败恢复",
        12,
        "失败分类、重试上限与升级路径是否明确且被执行？",
        "留下 recovery 产物（重试/升级记录）并覆盖瞬时失败与永久失败两条路径。",
    ),
    Dimension(
        "authority",
        "权限与安全",
        15,
        "高风险动作是否默认拒绝，审批与拒绝都有记录？",
        "实现默认拒绝的策略表，把一次被拒绝的高风险调用写进 authority 产物并测试。",
    ),
    Dimension(
        "observability",
        "可观测与回放",
        13,
        "是否有可重放的 trace，且回放能验证不变量？",
        "输出结构化 trace 与 replay 校验结果，覆盖事件顺序、成本汇总与终态。",
    ),
    Dimension(
        "evaluation",
        "评测与对抗",
        13,
        "是否有可重复的评测集，包含注入、预算、权限等对抗用例？",
        "提交评测结果产物（失败数为 0）与至少一个对抗用例，并在 CI 中运行。",
    ),
    Dimension(
        "economics",
        "单位经济",
        10,
        "每次运行的成本是否有预算、估算与超限行为？",
        "记录 token/金额估算与预算，断言未超限，并覆盖一次预算耗尽路径。",
    ),
)

DIMENSION_BY_KEY: Dict[str, Dimension] = {d.key: d for d in DIMENSIONS}
DIMENSION_KEYS: Tuple[str, ...] = tuple(d.key for d in DIMENSIONS)

# 证据 kind 分类。分类决定它最多能证明到哪一级，而不是由作者自报级别。
KNOWN_KINDS: FrozenSet[str] = frozenset(
    {
        # 静态实现/文档：只能说明「写了」
        "file",
        "doc",
        "config",
        "test",
        "adversarial",
        "ci",
        "monitor",
        # 运行产物：说明「跑过」
        "trace",
        "replay",
        "checkpoint",
        "report",
        "cost",
        "eval",
        # 明确不支持：永远不会执行
        "command",
    }
)

# 运行产物：至少要有一个，才可能到 E2。
RUN_ARTIFACT_KINDS: FrozenSet[str] = frozenset(
    {"trace", "replay", "checkpoint", "report", "cost", "eval"}
)

# 测试定义：E3 要求它和结果产物同时存在。
TEST_KINDS: FrozenSet[str] = frozenset({"test", "adversarial"})

# 评测/回放结果：用来证明测试真的留下了结果，而不是只有一个测试文件。
RESULT_KINDS: FrozenSet[str] = frozenset({"eval", "report", "replay"})

# 持续验证信号：E4 要求 CI 门禁 + 监控/指标同时存在。
CI_KINDS: FrozenSet[str] = frozenset({"ci"})
MONITOR_KINDS: FrozenSet[str] = frozenset({"monitor", "metric"})

KIND_LABELS = {
    "file": "实现文件",
    "doc": "文档",
    "config": "配置",
    "test": "测试",
    "adversarial": "对抗测试",
    "ci": "CI 门禁",
    "monitor": "监控配置",
    "metric": "监控指标",
    "trace": "运行 trace",
    "replay": "回放校验",
    "checkpoint": "检查点",
    "report": "运行报告",
    "cost": "成本报告",
    "eval": "评测结果",
    "command": "命令（不支持）",
}

CONTRACT_FILENAMES: Tuple[str, ...] = (
    "handbook.contract.json",
    "handbook.contract.yaml",
    "handbook.contract.yml",
)

DISCLAIMER = (
    "本报告是静态证据评估：只读取并校验被引用的文件，不执行仓库提供的命令，"
    "也不重新运行测试。E3/E4 表示「仓库留下了可检查的测试与结果产物」，"
    "不等于评估器独立复现了这些结果。"
)


def level_index(level: str) -> int:
    """返回级别序号；未知级别抛 ValueError。"""
    try:
        return LEVEL_INDEX[level]
    except KeyError:
        raise ValueError("unknown level: {!r}".format(level))


def max_level(*levels: str) -> str:
    """取最高级别（空输入返回 E0）。"""
    if not levels:
        return "E0"
    return LEVELS[max(level_index(item) for item in levels)]


def min_level(*levels: str) -> str:
    """取最低级别（空输入返回 E0）。"""
    if not levels:
        return "E0"
    return LEVELS[min(level_index(item) for item in levels)]

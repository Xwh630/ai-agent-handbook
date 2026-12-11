"""Agent Reliability Operating System（Agent ROS）评估核心。

对外只暴露少量稳定入口：

- :func:`load_assessment`：发现/读取契约并完成评估；
- :func:`assess`：对已加载契约做评估；
- :func:`to_dict` / :func:`to_markdown` / :func:`to_terminal`：确定性渲染。

模块内部不执行子进程、不访问网络、不写被评估仓库。
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from .assess import Assessment, assess, evaluate_gate, to_dict
from .contract import Contract, ContractError, discover_contract, load_contract
from .model import DIMENSIONS, DISCLAIMER, LEVELS
from .render import to_markdown, to_terminal


def load_assessment(
    root: Path, contract_arg: Optional[str] = None
) -> Tuple[Assessment, Optional[Contract]]:
    """发现契约并评估。没有契约时返回 E0 评估，而不是抛错。"""
    root = root.resolve()
    if contract_arg:
        candidate = Path(contract_arg)
        contract_path = candidate if candidate.is_absolute() else root / candidate
        contract = load_contract(contract_path, root)
    else:
        discovered = discover_contract(root)
        contract = load_contract(discovered, root) if discovered is not None else None
    return assess(root, contract), contract


__all__ = [
    "Assessment",
    "Contract",
    "ContractError",
    "DIMENSIONS",
    "DISCLAIMER",
    "LEVELS",
    "assess",
    "discover_contract",
    "evaluate_gate",
    "load_assessment",
    "load_contract",
    "to_dict",
    "to_markdown",
    "to_terminal",
]

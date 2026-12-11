"""Readiness contract：版本化、严格校验、不可信输入。

契约是仓库交给评估器的声明。所有字段都做显式校验：拼错维度名、拼错
断言键、绝对路径、`..`、过大的文件都会在加载阶段失败，而不是在评估
中途静默跳过。这样「评估结果为空」永远有明确原因。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from . import yamlmini
from .model import CONTRACT_FILENAMES, CONTRACT_VERSION, DIMENSION_KEYS, KNOWN_KINDS
from .paths import PathSafetyError, is_within, normalize_relpath

MAX_CONTRACT_BYTES = 1024 * 1024
MAX_EVIDENCE_PER_DIMENSION = 64
MAX_CLAIM_CHARS = 2000
ALLOWED_ASSERT_KEYS = frozenset(
    {"contains", "not_contains", "json_path", "equals", "min_value", "max_value", "min_bytes"}
)
_JSON_PATH_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]*(\.[A-Za-z0-9_-]+)*$")


class ContractError(ValueError):
    """契约不合法。code 稳定，message 面向人，field 指向出错位置。"""

    def __init__(self, code: str, message: str, field: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field


@dataclass(frozen=True)
class EvidenceSpec:
    kind: str
    path: Optional[str]
    assertions: Mapping[str, Any] = field(default_factory=dict)
    note: str = ""


@dataclass(frozen=True)
class DimensionSpec:
    key: str
    claim: str
    evidence: Tuple[EvidenceSpec, ...]


@dataclass(frozen=True)
class Contract:
    version: int
    agent_name: str
    entrypoint: Optional[str]
    description: str
    dimensions: Mapping[str, DimensionSpec]
    source: Path
    warnings: Tuple[str, ...] = ()

    def dimension(self, key: str) -> DimensionSpec:
        return self.dimensions.get(key, DimensionSpec(key=key, claim="", evidence=()))


def _expect_mapping(value: Any, field_name: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise ContractError("invalid_type", "{} must be a mapping".format(field_name), field_name)
    return value


def _expect_str(value: Any, field_name: str, *, allow_empty: bool = False, max_chars: int = 2000) -> str:
    if not isinstance(value, str):
        raise ContractError("invalid_type", "{} must be a string".format(field_name), field_name)
    text = value.strip()
    if not text and not allow_empty:
        raise ContractError("empty_value", "{} must not be empty".format(field_name), field_name)
    if len(text) > max_chars:
        raise ContractError(
            "too_long", "{} exceeds {} characters".format(field_name, max_chars), field_name
        )
    return text


def _validate_assertions(raw: Any, field_name: str) -> Dict[str, Any]:
    if raw is None:
        return {}
    mapping = _expect_mapping(raw, field_name)
    unknown = sorted(set(mapping) - ALLOWED_ASSERT_KEYS)
    if unknown:
        raise ContractError(
            "unknown_assertion",
            "{} has unsupported assertion keys: {}".format(field_name, ", ".join(unknown)),
            field_name,
        )
    result: Dict[str, Any] = {}
    if "contains" in mapping:
        value = mapping["contains"]
        if isinstance(value, str):
            if not value:
                raise ContractError("empty_value", "{}.contains must not be empty".format(field_name), field_name)
            result["contains"] = value
        elif isinstance(value, list) and value and all(isinstance(item, str) and item for item in value):
            result["contains"] = list(value)
        else:
            raise ContractError(
                "invalid_type",
                "{}.contains must be a non-empty string or list of strings".format(field_name),
                field_name,
            )
    if "not_contains" in mapping:
        value = mapping["not_contains"]
        if isinstance(value, str):
            if not value:
                raise ContractError("empty_value", "{}.not_contains must not be empty".format(field_name), field_name)
            result["not_contains"] = value
        elif isinstance(value, list) and value and all(isinstance(item, str) and item for item in value):
            result["not_contains"] = list(value)
        else:
            raise ContractError(
                "invalid_type",
                "{}.not_contains must be a non-empty string or list of strings".format(field_name),
                field_name,
            )
    if "regex" in mapping:
        raise ContractError(
            "unsupported_assertion",
            "{}.regex is intentionally unsupported: untrusted patterns can cause "
            "catastrophic backtracking. Use literal contains/not_contains instead.".format(field_name),
            field_name,
        )
    json_path = None
    if "json_path" in mapping:
        json_path = _expect_str(mapping["json_path"], "{}.json_path".format(field_name), max_chars=256)
        if not _JSON_PATH_RE.match(json_path):
            raise ContractError(
                "invalid_json_path",
                "{}.json_path must be dotted keys such as 'result.ok'".format(field_name),
                field_name,
            )
        result["json_path"] = json_path
    for key in ("equals", "min_value", "max_value"):
        if key in mapping:
            if json_path is None:
                raise ContractError(
                    "missing_json_path",
                    "{}.{} requires json_path".format(field_name, key),
                    field_name,
                )
            value = mapping[key]
            if key == "equals":
                if isinstance(value, (dict, list)):
                    # 允许结构化相等，但大小要有上限，避免契约塞入巨大对象。
                    if len(json.dumps(value, ensure_ascii=False)) > 4096:
                        raise ContractError("too_long", "{}.equals is too large".format(field_name), field_name)
                    result[key] = value
                elif isinstance(value, (str, int, float, bool)) or value is None:
                    result[key] = value
                else:
                    raise ContractError("invalid_type", "{}.equals has unsupported type".format(field_name), field_name)
            else:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ContractError("invalid_type", "{}.{} must be a number".format(field_name, key), field_name)
                result[key] = value
    if "min_bytes" in mapping:
        value = mapping["min_bytes"]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ContractError("invalid_type", "{}.min_bytes must be a non-negative integer".format(field_name), field_name)
        result["min_bytes"] = value
    if "max_value" in result and "min_value" in result and result["max_value"] < result["min_value"]:
        raise ContractError(
            "invalid_range", "{}.min_value exceeds max_value".format(field_name), field_name
        )
    return result


def _validate_evidence(raw: Any, field_name: str) -> EvidenceSpec:
    mapping = _expect_mapping(raw, field_name)
    allowed = {"kind", "path", "assert", "note"}
    unknown = sorted(set(mapping) - allowed)
    if unknown:
        raise ContractError(
            "unknown_evidence_field",
            "{} has unsupported fields: {}".format(field_name, ", ".join(unknown)),
            field_name,
        )
    kind = mapping.get("kind")
    if not isinstance(kind, str) or not kind:
        raise ContractError("missing_kind", "{}.kind is required".format(field_name), field_name)
    if kind not in KNOWN_KINDS:
        raise ContractError(
            "unknown_kind",
            "{}.kind {!r} is not supported (known: {})".format(
                field_name, kind, ", ".join(sorted(KNOWN_KINDS))
            ),
            field_name,
        )
    path: Optional[str] = None
    if "path" in mapping:
        try:
            path = normalize_relpath(mapping["path"], field="{}.path".format(field_name))
        except PathSafetyError as exc:
            raise ContractError("unsafe_path", "{}.path: {}".format(field_name, exc.message), field_name)
    elif kind != "command":
        raise ContractError("missing_path", "{}.path is required for kind {!r}".format(field_name, kind), field_name)
    assertions = _validate_assertions(mapping.get("assert"), "{}.assert".format(field_name))
    note = ""
    if "note" in mapping:
        note = _expect_str(mapping["note"], "{}.note".format(field_name), allow_empty=True, max_chars=300)
    return EvidenceSpec(kind=kind, path=path, assertions=assertions, note=note)


def _parse_document(text: str, suffix: str, source: Path) -> Any:
    if suffix == ".json":
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ContractError(
                "invalid_json",
                "invalid JSON in {} at line {} column {}: {}".format(
                    source.name, exc.lineno, exc.colno, exc.msg
                ),
            )
    try:
        return yamlmini.loads(text)
    except yamlmini.YamlError as exc:
        raise ContractError("invalid_yaml", "invalid YAML subset in {}: {}".format(source.name, exc))


def parse_contract(text: str, *, source: Path = Path("handbook.contract.yaml"), suffix: Optional[str] = None) -> Contract:
    """解析并校验契约文本。source 仅用于错误信息与报告，不要求存在。"""
    if suffix is None:
        suffix = source.suffix.lower()
    data = _parse_document(text, suffix, source)
    root = _expect_mapping(data, "contract")
    allowed_top = {"version", "agent", "dimensions", "options", "description"}
    unknown_top = sorted(key for key in root if key not in allowed_top and not str(key).startswith("x-"))
    if unknown_top:
        raise ContractError(
            "unknown_field", "contract has unsupported top-level fields: {}".format(", ".join(unknown_top))
        )
    version = root.get("version")
    if isinstance(version, bool) or not isinstance(version, int) or version != CONTRACT_VERSION:
        raise ContractError(
            "unsupported_version",
            "contract version must be {} (got {!r})".format(CONTRACT_VERSION, version),
            "version",
        )
    agent = _expect_mapping(root.get("agent"), "agent")
    agent_name = _expect_str(agent.get("name"), "agent.name", max_chars=128)
    entrypoint = None
    if "entrypoint" in agent:
        try:
            entrypoint = normalize_relpath(agent["entrypoint"], field="agent.entrypoint")
        except PathSafetyError as exc:
            raise ContractError("unsafe_path", "agent.entrypoint: {}".format(exc.message), "agent.entrypoint")
    description = ""
    if "description" in agent:
        description = _expect_str(agent["description"], "agent.description", allow_empty=True, max_chars=1000)

    raw_dimensions = _expect_mapping(root.get("dimensions", {}), "dimensions")
    unknown_dims = sorted(set(raw_dimensions) - set(DIMENSION_KEYS))
    if unknown_dims:
        raise ContractError(
            "unknown_dimension",
            "unknown dimensions: {} (expected: {})".format(
                ", ".join(unknown_dims), ", ".join(DIMENSION_KEYS)
            ),
        )
    dimensions: Dict[str, DimensionSpec] = {}
    for key in DIMENSION_KEYS:
        if key not in raw_dimensions:
            continue
        field_name = "dimensions.{}".format(key)
        dim_map = _expect_mapping(raw_dimensions[key], field_name)
        claim = ""
        if "claim" in dim_map:
            claim = _expect_str(dim_map["claim"], "{}.claim".format(field_name), allow_empty=True, max_chars=MAX_CLAIM_CHARS)
        raw_evidence = dim_map.get("evidence", [])
        if not isinstance(raw_evidence, list):
            raise ContractError("invalid_type", "{}.evidence must be a list".format(field_name), field_name)
        if len(raw_evidence) > MAX_EVIDENCE_PER_DIMENSION:
            raise ContractError(
                "too_many_evidence",
                "{}.evidence exceeds {} items".format(field_name, MAX_EVIDENCE_PER_DIMENSION),
                field_name,
            )
        evidence = tuple(
            _validate_evidence(item, "{}.evidence[{}]".format(field_name, index))
            for index, item in enumerate(raw_evidence)
        )
        dimensions[key] = DimensionSpec(key=key, claim=claim, evidence=evidence)

    warnings: List[str] = []
    options = root.get("options", {})
    if options is None:
        options = {}
    options_map = _expect_mapping(options, "options")
    unknown_options = sorted(set(options_map) - {"allow_commands"})
    if unknown_options:
        raise ContractError(
            "unknown_option", "options has unsupported fields: {}".format(", ".join(unknown_options)), "options"
        )
    if options_map.get("allow_commands"):
        # 明确记录：即使作者要求，也绝不执行命令。该选项不会解锁任何能力。
        warnings.append(
            "options.allow_commands is set but command evidence is never executed; "
            "command evidence is reported as unsupported"
        )
    if not dimensions:
        warnings.append("contract declares no dimensions; every dimension is E0")

    return Contract(
        version=CONTRACT_VERSION,
        agent_name=agent_name,
        entrypoint=entrypoint,
        description=description,
        dimensions=dimensions,
        source=source,
        warnings=tuple(warnings),
    )


def load_contract(path: Path, root: Path) -> Contract:
    """读取 root 内的契约文件。文件必须在 root 内且大小受限。"""
    resolved = path.resolve()
    if not is_within(root, resolved):
        raise ContractError("contract_outside_root", "contract must live inside the project root", str(path))
    if not resolved.is_file():
        raise ContractError("contract_not_found", "contract file does not exist: {}".format(path.name))
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        raise ContractError("contract_unreadable", "cannot stat contract: {}".format(exc))
    if size > MAX_CONTRACT_BYTES:
        raise ContractError(
            "contract_too_large",
            "contract exceeds {} bytes".format(MAX_CONTRACT_BYTES),
        )
    try:
        text = resolved.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ContractError("contract_not_utf8", "contract must be UTF-8 text")
    except OSError as exc:
        raise ContractError("contract_unreadable", "cannot read contract: {}".format(exc))
    suffix = resolved.suffix.lower()
    if suffix not in (".json", ".yaml", ".yml"):
        raise ContractError("unsupported_contract_format", "contract must be .json, .yaml or .yml")
    return parse_contract(text, source=resolved, suffix=suffix)


def discover_contract(root: Path) -> Optional[Path]:
    """按固定顺序查找契约，保证同一目录的发现结果确定。"""
    for name in CONTRACT_FILENAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None

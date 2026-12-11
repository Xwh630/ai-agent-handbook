"""极小、严格的 YAML 子集读取器，用于 readiness contract。

为什么不用 PyYAML：运行时必须零依赖，而且「安全解析」比「YAML 兼容」重要。
本读取器只支持契约需要的结构：

- 缩进用空格，禁止 tab 缩进；
- 映射 `key: value`、序列 `- item`、序列内联映射 `- key: value`；
- 标量：普通字符串、单/双引号字符串、整数、浮点、true/false/null/~；
- `#` 注释（引号内不算）；
- 拒绝锚点、别名、标签、流式集合、多文档、块标量、复杂键。

不支持的结构一律报错并给出行号，绝不「猜一个差不多能跑的解释」。
"""

from __future__ import annotations

import json
import re
from typing import Any, List, NamedTuple, Optional, Tuple

_MAX_LINES = 20000
_MAX_DEPTH = 32

_MAP_RE = re.compile(
    r"^(?P<key>[A-Za-z0-9_][A-Za-z0-9_.-]*|\"(?:[^\"\\]|\\.)*\"|'(?:[^']|'')*')"
    r"\s*:(?:\s+(?P<value>.*))?$"
)
_INT_RE = re.compile(r"^[+-]?\d+$")
_FLOAT_RE = re.compile(r"^[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$")
_FORBIDDEN_START = ("[", "{", "&", "*", "!", "|", ">", "%", "@", "`")


class YamlError(ValueError):
    def __init__(self, message: str, lineno: int = 0):
        prefix = "line {}: ".format(lineno) if lineno else ""
        super().__init__(prefix + message)
        self.lineno = lineno


class _Line(NamedTuple):
    indent: int
    text: str
    lineno: int


def _strip_comment(raw: str) -> str:
    out: List[str] = []
    quote: Optional[str] = None
    i = 0
    while i < len(raw):
        ch = raw[i]
        if quote == '"':
            out.append(ch)
            if ch == "\\" and i + 1 < len(raw):
                out.append(raw[i + 1])
                i += 2
                continue
            if ch == '"':
                quote = None
        elif quote == "'":
            out.append(ch)
            if ch == "'":
                if i + 1 < len(raw) and raw[i + 1] == "'":
                    out.append("'")
                    i += 2
                    continue
                quote = None
        else:
            if ch in "\"'":
                quote = ch
                out.append(ch)
            elif ch == "#" and (i == 0 or raw[i - 1] in " \t"):
                break
            else:
                out.append(ch)
        i += 1
    return "".join(out).rstrip()


def _split_mapping(text: str) -> Optional[Tuple[str, str]]:
    match = _MAP_RE.match(text)
    if not match:
        return None
    key = match.group("key")
    value = match.group("value") or ""
    if key.startswith('"'):
        key = json.loads(key) if key.endswith('"') else key
    elif key.startswith("'"):
        key = key[1:-1].replace("''", "'")
    return key, value


def _parse_scalar(text: str, lineno: int) -> Any:
    value = text.strip()
    if not value:
        raise YamlError("empty scalar is not allowed", lineno)
    if value[0] in _FORBIDDEN_START:
        raise YamlError(
            "flow collections, anchors, aliases, tags and block scalars are not supported",
            lineno,
        )
    if value[0] == '"':
        if not value.endswith('"') or len(value) < 2:
            raise YamlError("unterminated double-quoted string", lineno)
        try:
            return json.loads(value)
        except ValueError as exc:
            raise YamlError("invalid double-quoted string: {}".format(exc), lineno)
    if value[0] == "'":
        if not value.endswith("'") or len(value) < 2:
            raise YamlError("unterminated single-quoted string", lineno)
        return value[1:-1].replace("''", "'")
    lowered = value.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("null", "~"):
        return None
    if _INT_RE.match(value):
        try:
            return int(value)
        except ValueError:
            raise YamlError("invalid integer", lineno)
    if _FLOAT_RE.match(value):
        try:
            return float(value)
        except ValueError:
            raise YamlError("invalid float", lineno)
    return value


def _is_list_item(text: str) -> bool:
    return text == "-" or text.startswith("- ")


def _parse_map_into(
    result: dict, tokens: List[_Line], index: int, indent: int, depth: int
) -> int:
    if depth > _MAX_DEPTH:
        raise YamlError("nesting is too deep", tokens[index].lineno if index < len(tokens) else 0)
    while index < len(tokens):
        tok = tokens[index]
        if tok.indent != indent:
            break
        if _is_list_item(tok.text):
            raise YamlError("cannot mix a sequence item into a mapping", tok.lineno)
        split = _split_mapping(tok.text)
        if split is None:
            raise YamlError("expected 'key: value' mapping entry", tok.lineno)
        key, raw_value = split
        if key in result:
            raise YamlError("duplicate key {!r}".format(key), tok.lineno)
        index += 1
        if raw_value == "":
            if index < len(tokens) and tokens[index].indent > indent:
                value, index = _parse_node(tokens, index, tokens[index].indent, depth + 1)
            else:
                value = None
        else:
            value = _parse_scalar(raw_value, tok.lineno)
        result[key] = value
    if index < len(tokens) and tokens[index].indent > indent:
        raise YamlError("unexpected indentation", tokens[index].lineno)
    return index


def _parse_list(tokens: List[_Line], index: int, indent: int, depth: int) -> Tuple[List[Any], int]:
    if depth > _MAX_DEPTH:
        raise YamlError("nesting is too deep", tokens[index].lineno)
    items: List[Any] = []
    while index < len(tokens):
        tok = tokens[index]
        if tok.indent != indent:
            break
        if not _is_list_item(tok.text):
            raise YamlError("cannot mix a mapping entry into a sequence", tok.lineno)
        rest = tok.text[1:].strip()
        index += 1
        if not rest:
            if index < len(tokens) and tokens[index].indent > indent:
                value, index = _parse_node(tokens, index, tokens[index].indent, depth + 1)
            else:
                value = None
            items.append(value)
            continue
        split = _split_mapping(rest)
        if split is not None:
            item: dict = {}
            key, raw_value = split
            if raw_value == "":
                # 列表项内联空值：只接受更深缩进的子块，避免和下一个
                # 同层映射键产生歧义。
                if index < len(tokens) and tokens[index].indent > indent + 2:
                    value, index = _parse_node(tokens, index, tokens[index].indent, depth + 1)
                else:
                    value = None
            else:
                value = _parse_scalar(raw_value, tok.lineno)
            item[key] = value
            if index < len(tokens) and tokens[index].indent == indent + 2:
                if _is_list_item(tokens[index].text):
                    raise YamlError("unexpected sequence item in mapping", tokens[index].lineno)
                index = _parse_map_into(item, tokens, index, indent + 2, depth + 1)
            elif index < len(tokens) and tokens[index].indent > indent + 2:
                raise YamlError("unexpected indentation after list item", tokens[index].lineno)
            items.append(item)
        else:
            items.append(_parse_scalar(rest, tok.lineno))
            if index < len(tokens) and tokens[index].indent > indent:
                raise YamlError(
                    "a scalar list item cannot have a nested block", tokens[index].lineno
                )
    return items, index


def _parse_node(
    tokens: List[_Line], index: int, indent: int, depth: int
) -> Tuple[Any, int]:
    if depth > _MAX_DEPTH:
        raise YamlError("nesting is too deep", tokens[index].lineno)
    tok = tokens[index]
    if tok.indent != indent:
        raise YamlError("inconsistent indentation", tok.lineno)
    if _is_list_item(tok.text):
        return _parse_list(tokens, index, indent, depth)
    result: dict = {}
    index = _parse_map_into(result, tokens, index, indent, depth)
    return result, index


def loads(text: str) -> Any:
    """解析 YAML 子集。空文档返回空 dict。"""
    if not isinstance(text, str):
        raise YamlError("document must be text")
    raw_lines = text.splitlines()
    if len(raw_lines) > _MAX_LINES:
        raise YamlError("document has too many lines (>{})".format(_MAX_LINES), _MAX_LINES)
    tokens: List[_Line] = []
    for lineno, raw in enumerate(raw_lines, 1):
        leading = raw[: len(raw) - len(raw.lstrip(" \t"))]
        if "\t" in leading:
            raise YamlError("tabs are not allowed in indentation", lineno)
        cleaned = _strip_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        content = cleaned.strip()
        if content in ("---", "..."):
            raise YamlError("multi-document markers are not supported", lineno)
        tokens.append(_Line(indent, content, lineno))
    if not tokens:
        return {}
    if tokens[0].indent != 0:
        raise YamlError("document must start at indentation 0", tokens[0].lineno)
    value, index = _parse_node(tokens, 0, 0, 0)
    if index != len(tokens):
        raise YamlError("unexpected trailing content", tokens[index].lineno)
    return value

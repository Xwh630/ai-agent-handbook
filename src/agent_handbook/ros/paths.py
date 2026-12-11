"""受控路径解析：证据路径必须是相对路径，且解析后仍留在项目根内。

威胁模型：契约来自被评估仓库，属于不可信输入。一个恶意契约可能写
`../../.ssh/id_rsa`、绝对路径、Windows 盘符或指向外部的符号链接。
这里统一拒绝，而不是「读一下再判断」。
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath


class PathSafetyError(ValueError):
    """证据路径不安全。code 是稳定的机器可读原因。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


_DRIVE_RE = re.compile(r"^[A-Za-z]:")
_EMPTY_SEGMENTS = ("", ".")


def normalize_relpath(value: str, field: str = "path") -> str:
    """把契约里的路径规范化为 POSIX 相对路径，不安全则抛 PathSafetyError。

    允许反斜杠（Windows 作者习惯），但统一转成 `/` 后再做安全检查。
    不做 URL 解码、不做 glob 展开、不跟随通配符。
    """
    if not isinstance(value, str):
        raise PathSafetyError("not_a_string", "{} must be a string".format(field))
    if not value.strip():
        raise PathSafetyError("empty_path", "{} must not be empty".format(field))
    if "\x00" in value:
        raise PathSafetyError("nul_byte", "{} contains a NUL byte".format(field))
    text = value.strip().replace("\\", "/")
    if _DRIVE_RE.match(text) or text.startswith("//"):
        raise PathSafetyError("absolute_path", "{} must be relative: {!r}".format(field, value))
    raw_parts = text.split("/")
    if any(part in _EMPTY_SEGMENTS for part in raw_parts):
        raise PathSafetyError("empty_path", "{} has an empty or dot segment: {!r}".format(field, value))
    if any(part == ".." for part in raw_parts):
        raise PathSafetyError("parent_traversal", "{} must not contain '..': {!r}".format(field, value))
    # Colons are valid POSIX filename characters but become drive/ADS syntax on
    # Windows. Contracts must be portable across assessment hosts.
    if any(":" in part for part in raw_parts):
        raise PathSafetyError("portable_path", "{} contains a colon: {!r}".format(field, value))
    if any(part.endswith((" ", ".")) for part in raw_parts):
        raise PathSafetyError("portable_path", "{} has a non-portable path segment: {!r}".format(field, value))
    pure = PurePosixPath(text)
    if pure.is_absolute():
        raise PathSafetyError("absolute_path", "{} must be relative: {!r}".format(field, value))
    parts = pure.parts
    if not parts:
        raise PathSafetyError("empty_path", "{} has an empty segment: {!r}".format(field, value))
    return "/".join(parts)


def resolve_within(root: Path, value: str, field: str = "path") -> Path:
    """在 root 内解析相对路径，拒绝逃逸（含符号链接逃逸）。"""
    rel = normalize_relpath(value, field=field)
    root_resolved = root.resolve()
    candidate = (root_resolved / rel).resolve()
    try:
        candidate.relative_to(root_resolved)
    except ValueError:
        raise PathSafetyError(
            "escapes_root",
            "{} resolves outside the project root: {!r}".format(field, value),
        )
    return candidate


def is_within(root: Path, path: Path) -> bool:
    """path 是否位于 root 之内（都按真实路径判断）。"""
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False

"""极简 multipart/form-data 解析（单文件字段）。

背景：本机无法安装 `python-multipart`（Win 沙箱拒绝 pip 写临时文件，见
docs/team/B-进度与通知记录.md §13），而契约 §5.10 要求导入接口接受 `multipart/form-data`。
这里用标准库实现「单文件字段」的解析，足够覆盖 CSV 上传场景，不引入新依赖：

- 解析 `Content-Type` 里的 `boundary`；
- 按 `--boundary` 切分 part，取 `Content-Disposition` 中 `name="<field>"` 的部分；
- 返回 `(filename, payload)`；头尾 CRLF 已去除。

不处理嵌套 multipart、多文件、base64 传输编码——导入接口不需要。
"""

from __future__ import annotations

from typing import Optional


class MultipartParseError(ValueError):
    """multipart 体不合法（缺 boundary / 缺文件字段）。"""


def parse_single_file(
    content_type: str, body: bytes, field: str = "file"
) -> tuple[Optional[str], bytes]:
    """从 multipart 请求体中取出单个文件字段。

    返回 ``(filename or None, content)``；``content`` 为空表示未找到该字段。
    """
    boundary = _boundary_of(content_type)
    if not boundary:
        raise MultipartParseError("multipart boundary missing")

    delimiter = b"--" + boundary.encode("utf-8")
    for part in body.split(delimiter):
        if not part or part in (b"--\r\n", b"--"):
            continue
        # 去掉 part 起始的 CRLF
        if part.startswith(b"\r\n"):
            part = part[2:]
        head, sep, payload = part.partition(b"\r\n\r\n")
        if not sep:
            continue
        filename = _filename_of(head, field)
        if filename is None and not _is_target_field(head, field):
            continue
        # 去掉结尾 CRLF（分隔符前）
        if payload.endswith(b"\r\n"):
            payload = payload[:-2]
        return filename, payload
    return None, b""


def _boundary_of(content_type: str) -> Optional[str]:
    for segment in content_type.split(";"):
        key, _, value = segment.strip().partition("=")
        if key.lower() == "boundary":
            return value.strip().strip('"')
    return None


def _is_target_field(headers: bytes, field: str) -> bool:
    return f'name="{field}"'.encode() in headers


def _filename_of(headers: bytes, field: str) -> Optional[str]:
    for line in headers.split(b"\r\n"):
        if not line.lower().startswith(b"content-disposition:"):
            continue
        text = line.decode("utf-8", "replace")
        if f'name="{field}"' not in text:
            return None
        for chunk in text.split(";"):
            key, _, value = chunk.strip().partition("=")
            if key.lower() == "filename":
                return value.strip().strip('"')
    return None

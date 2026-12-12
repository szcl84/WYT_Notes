"""JSON 行协议。

约定：一条消息 = 一行 UTF-8 JSON + '\\n'。
服务端与客户端都用同一套打包/解析，避免两边格式不一致。
"""
from __future__ import annotations

import json
from typing import Any

import config


class ProtocolError(Exception):
    """消息不合法（超长、非 JSON、非对象）。"""


def encode(msg: dict[str, Any]) -> bytes:
    """把消息编码成一行字节，附带换行符。"""
    try:
        text = json.dumps(msg, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:  # 不该发生，但别让线程因它崩掉
        raise ProtocolError(f"无法序列化消息: {exc}") from exc
    return (text + config.DELIM).encode(config.ENC)


def decode_line(line: bytes) -> dict[str, Any]:
    """把一行字节解析成字典。空行抛 ProtocolError。"""
    if len(line) > config.MAX_LINE_BYTES:
        raise ProtocolError(f"消息过长（{len(line)} 字节）")
    if not line.strip():
        raise ProtocolError("空消息")
    try:
        obj = json.loads(line.decode(config.ENC))
    except UnicodeDecodeError as exc:
        raise ProtocolError(f"不是合法的 UTF-8: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ProtocolError(f"JSON 格式错误: {exc}") from exc
    if not isinstance(obj, dict):
        raise ProtocolError("消息必须是一个 JSON 对象")
    return obj


class LineBuffer:
    """把 TCP 字节流切成一行一行的消息。

    TCP 不保证一次 recv 就是一条完整消息，可能半条、也可能三条，
    所以必须先攒进缓冲区，再按 '\\n' 切分。
    """

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, data: bytes) -> list[bytes]:
        """喂入新收到的字节，返回本次解析出的完整行列表。"""
        self._buf.extend(data)
        if len(self._buf) > config.MAX_LINE_BYTES * 4:
            raise ProtocolError("缓冲区溢出，疑似对端发送了超长数据")
        lines: list[bytes] = []
        while True:
            idx = self._buf.find(b"\n")
            if idx < 0:
                break
            line = bytes(self._buf[:idx])
            del self._buf[: idx + 1]
            if line.strip():
                lines.append(line)
        return lines


def send_msg(sock, msg: dict[str, Any]) -> None:
    """发送一条消息（调用方负责异常处理）。"""
    sock.sendall(encode(msg))

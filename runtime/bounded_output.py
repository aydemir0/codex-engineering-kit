"""Drain subprocess pipes while retaining a bounded tail per stream."""

from __future__ import annotations

import subprocess
import time
from collections import deque
from dataclasses import dataclass
from threading import Lock, Thread
from typing import BinaryIO


@dataclass(frozen=True)
class CapturedOutput:
    stdout: bytes
    stderr: bytes
    truncated: bool


class _StreamTail:
    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.chunks: deque[bytes] = deque()
        self.size = 0
        self.lock = Lock()
        self.truncated = False
        self.error: OSError | None = None

    def drain(self, stream: BinaryIO) -> None:
        try:
            with stream:
                while chunk := stream.read(8192):
                    with self.lock:
                        self.chunks.append(chunk)
                        self.size += len(chunk)
                        if self.size > self.limit:
                            self.truncated = True
                            while self.size - len(self.chunks[0]) >= self.limit:
                                self.size -= len(self.chunks.popleft())
                            self.chunks[0] = self.chunks[0][self.size - self.limit:]
                            self.size = self.limit
        except OSError as error:
            self.error = error

    def snapshot(self) -> bytes:
        with self.lock:
            return b"".join(self.chunks)


def capture_output(process: subprocess.Popen[bytes], timeout: float, limit: int) -> CapturedOutput:
    if process.stdout is None or process.stderr is None or limit < 1:
        raise ValueError("bounded capture requires two pipes and a positive byte limit")
    deadline = time.monotonic() + timeout
    stdout = _StreamTail(limit)
    stderr = _StreamTail(limit)
    readers = (
        Thread(target=stdout.drain, args=(process.stdout,), daemon=True),
        Thread(target=stderr.drain, args=(process.stderr,), daemon=True),
    )
    for reader in readers:
        reader.start()
    try:
        process.wait(timeout=max(0, deadline - time.monotonic()))
        for reader in readers:
            reader.join(timeout=max(0, deadline - time.monotonic()))
        if any(reader.is_alive() for reader in readers):
            raise subprocess.TimeoutExpired(process.args, timeout)
    except subprocess.TimeoutExpired:
        raise subprocess.TimeoutExpired(
            process.args, timeout, output=stdout.snapshot(), stderr=stderr.snapshot()
        ) from None
    if stdout.error or stderr.error:
        raise OSError("subprocess output could not be read") from (stdout.error or stderr.error)
    return CapturedOutput(stdout.snapshot(), stderr.snapshot(), stdout.truncated or stderr.truncated)

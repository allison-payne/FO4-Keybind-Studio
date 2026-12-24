"""Dependency-free Windows named pipe client for live Fallout 4 input context updates."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import threading
import time
from ctypes import wintypes
from typing import Any, Optional

PIPE_NAME = r"\\.\pipe\FO4KeybindStudio"

_GENERIC_READ = 0x80000000
_OPEN_EXISTING = 3
_INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
_ERROR_PIPE_BUSY = 231
_ERROR_FILE_NOT_FOUND = 2

_LOGGER = logging.getLogger("fo4_keybind_studio")


class LiveStatePipeClient:
    """Connects to the F4SE companion DLL's named pipe and tracks the latest game state JSON."""

    def __init__(self, pipe_name: str = PIPE_NAME) -> None:
        self._pipe_name = pipe_name
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._connected = False
        self._state: Optional[dict[str, Any]] = None
        self._last_update_ts: float = 0.0

    def start(self) -> None:
        if os.name != "nt":
            return
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="FO4LiveStatePipe", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "connected": self._connected,
                "pipeName": self._pipe_name,
                "state": dict(self._state) if self._state is not None else None,
                "lastUpdate": self._last_update_ts,
            }

    def _set_disconnected(self) -> None:
        with self._lock:
            if self._connected:
                _LOGGER.info("Live state pipe disconnected: %s", self._pipe_name)
            self._connected = False
            self._state = None

    def _run_loop(self) -> None:
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateFileW.restype = wintypes.HANDLE
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        kernel32.ReadFile.restype = wintypes.BOOL
        kernel32.ReadFile.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
            ctypes.c_void_p,
        ]
        kernel32.WaitNamedPipeW.restype = wintypes.BOOL
        kernel32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
        kernel32.CloseHandle.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

        buf = ctypes.create_string_buffer(4096)
        bytes_read = wintypes.DWORD(0)

        while not self._stop_event.is_set():
            handle = kernel32.CreateFileW(
                self._pipe_name,
                _GENERIC_READ,
                0,
                None,
                _OPEN_EXISTING,
                0,
                None,
            )
            if not handle or handle == _INVALID_HANDLE_VALUE:
                err = ctypes.GetLastError()
                self._set_disconnected()
                if err == _ERROR_PIPE_BUSY:
                    kernel32.WaitNamedPipeW(self._pipe_name, 500)
                elif err == _ERROR_FILE_NOT_FOUND:
                    self._stop_event.wait(1.0)
                else:
                    self._stop_event.wait(0.75)
                continue

            with self._lock:
                self._connected = True
            _LOGGER.info("Live state pipe connected: %s", self._pipe_name)

            pending = b""
            try:
                while not self._stop_event.is_set():
                    ok = kernel32.ReadFile(handle, buf, len(buf), ctypes.byref(bytes_read), None)
                    if not ok or bytes_read.value == 0:
                        break
                    pending += buf.raw[: bytes_read.value]
                    while b"\n" in pending:
                        raw_line, pending = pending.split(b"\n", 1)
                        line = raw_line.decode("utf-8", "replace").strip()
                        if not line:
                            continue
                        try:
                            parsed = json.loads(line)
                            if isinstance(parsed, dict):
                                with self._lock:
                                    self._state = parsed
                                    self._last_update_ts = time.time()
                        except json.JSONDecodeError:
                            _LOGGER.warning("Ignoring malformed live state JSON: %s", line[:120])
            finally:
                kernel32.CloseHandle(handle)
                self._set_disconnected()

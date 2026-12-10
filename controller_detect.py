"""Hardware controller detection for Xbox, PlayStation, and Steam controllers on Windows."""

from __future__ import annotations

import ctypes
import os
import re
from ctypes import wintypes
from typing import Any

STEAM_VID = 0x28DE
SONY_VID = 0x054C
MICROSOFT_VID = 0x045E

STEAM_PIDS: dict[int, str] = {
    0x1102: "Steam Controller (Wired)",
    0x1105: "Steam Controller",
    0x1106: "Steam Controller",
    0x1142: "Steam Controller (Wireless)",
    0x1205: "Steam Deck Controller",
}

SONY_PIDS: dict[int, str] = {
    0x0268: "PlayStation DualShock 3",
    0x05C4: "PlayStation DualShock 4",
    0x09CC: "PlayStation DualShock 4 (v2)",
    0x0BA0: "PlayStation DualShock 4 Wireless Adaptor",
    0x0CE6: "PlayStation DualSense",
    0x0DF2: "PlayStation DualSense Edge",
}

MICROSOFT_PIDS: dict[int, str] = {
    0x028E: "Xbox 360 Controller",
    0x028F: "Xbox 360 Wireless Receiver",
    0x02D1: "Xbox One Controller",
    0x02DD: "Xbox One S Controller",
    0x02E0: "Xbox One S Wireless Controller",
    0x02E3: "Xbox One Elite Controller",
    0x02FD: "Xbox One Bluetooth Controller",
    0x02FE: "Xbox Wireless Controller",
    0x02FF: "Xbox Wireless Controller",
    0x0B00: "Xbox Elite Series 2 Controller",
    0x0B12: "Xbox Series X|S Controller",
    0x0B13: "Xbox Series X|S Wireless Controller",
    0x0B20: "Xbox Wireless Controller",
    0x0B21: "Xbox Wireless Controller",
    0x0B22: "Xbox Adaptive Controller",
}

XBOX_COMPAT_VIDS: dict[int, str] = {
    0x0E6F: "PDP Xbox Controller",
    0x0F0D: "Hori Xbox Controller",
    0x0738: "Mad Catz Xbox Controller",
    0x20D6: "PowerA Xbox Controller",
    0x24C6: "PowerA Xbox Controller",
    0x2DC8: "8BitDo Controller (XInput)",
}

_VID_PID_RE = re.compile(r"VID_([0-9A-Fa-f]{4})&PID_([0-9A-Fa-f]{4})")

_RIM_TYPEHID = 2
_RIDI_DEVICENAME = 0x20000007
_RIDI_DEVICEINFO = 0x2000000B
_HID_PAGE_GENERIC_DESKTOP = 0x01
_HID_USAGE_JOYSTICK = 0x04
_HID_USAGE_GAMEPAD = 0x05


class _RAWINPUTDEVICELIST(ctypes.Structure):
    _fields_ = [("hDevice", wintypes.HANDLE), ("dwType", wintypes.DWORD)]


class _RID_DEVICE_INFO_HID(ctypes.Structure):
    _fields_ = [
        ("dwVendorId", wintypes.DWORD),
        ("dwProductId", wintypes.DWORD),
        ("dwVersionNumber", wintypes.DWORD),
        ("usUsagePage", wintypes.USHORT),
        ("usUsage", wintypes.USHORT),
    ]


class _RID_INFO_UNION(ctypes.Union):
    _fields_ = [("hid", _RID_DEVICE_INFO_HID), ("_pad", ctypes.c_byte * 24)]


class _RID_DEVICE_INFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("dwType", wintypes.DWORD),
        ("u", _RID_INFO_UNION),
    ]


def classify_hid_device(vid: int, pid: int, name: str = "") -> dict[str, Any]:
    """Classify a HID gamepad/joystick into steam, playstation, or xbox."""
    low_name = name.lower()
    is_xinput_virtual = "&ig_" in low_name or "xusb" in low_name

    if vid == STEAM_VID:
        label = STEAM_PIDS.get(pid, "Steam Input Controller")
        return {
            "type": "steam",
            "name": label,
            "vid": f"0x{vid:04X}",
            "pid": f"0x{pid:04X}",
            "virtual": is_xinput_virtual,
            "priority": 35 if not is_xinput_virtual else 15,
        }

    if vid == SONY_VID:
        label = SONY_PIDS.get(pid, "PlayStation Controller")
        return {
            "type": "playstation",
            "name": label,
            "vid": f"0x{vid:04X}",
            "pid": f"0x{pid:04X}",
            "virtual": False,
            "priority": 35,
        }

    if vid == MICROSOFT_VID:
        label = MICROSOFT_PIDS.get(pid, "Xbox Controller")
        return {
            "type": "xbox",
            "name": label,
            "vid": f"0x{vid:04X}",
            "pid": f"0x{pid:04X}",
            "virtual": is_xinput_virtual,
            "priority": 10 if is_xinput_virtual else 25,
        }

    if vid in XBOX_COMPAT_VIDS or is_xinput_virtual:
        label = XBOX_COMPAT_VIDS.get(vid, "Xbox / XInput Controller")
        return {
            "type": "xbox",
            "name": label,
            "vid": f"0x{vid:04X}",
            "pid": f"0x{pid:04X}",
            "virtual": is_xinput_virtual,
            "priority": 12 if is_xinput_virtual else 22,
        }

    return {
        "type": "xbox",
        "name": f"Generic Gamepad ({vid:04X}:{pid:04X})",
        "vid": f"0x{vid:04X}",
        "pid": f"0x{pid:04X}",
        "virtual": is_xinput_virtual,
        "priority": 5,
    }


def active_xinput_slots() -> list[int]:
    """Return currently connected XInput controller indices (0..3)."""
    if os.name != "nt":
        return []
    for dll_name in ("xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll"):
        try:
            xi = ctypes.WinDLL(dll_name)
        except OSError:
            continue
        slots: list[int] = []
        buf = (ctypes.c_byte * 16)()
        for idx in range(4):
            try:
                if xi.XInputGetState(idx, buf) == 0:
                    slots.append(idx)
            except Exception:
                pass
        return slots
    return []


def _enumerate_hid_gamepads() -> list[dict[str, Any]]:
    """Query Windows RawInput HID devices filtered to Joystick (0x04) & Gamepad (0x05)."""
    if os.name != "nt":
        return []
    user32 = ctypes.windll.user32
    count = wintypes.UINT(0)
    if user32.GetRawInputDeviceList(None, ctypes.byref(count), ctypes.sizeof(_RAWINPUTDEVICELIST)) != 0:
        return []
    if count.value == 0:
        return []

    arr = (_RAWINPUTDEVICELIST * count.value)()
    written = user32.GetRawInputDeviceList(arr, ctypes.byref(count), ctypes.sizeof(_RAWINPUTDEVICELIST))
    if written == 0xFFFFFFFF:
        return []

    found: list[dict[str, Any]] = []
    seen_keys: set[tuple[int, int, str]] = set()
    for idx in range(min(written, count.value)):
        item = arr[idx]
        if item.dwType != _RIM_TYPEHID:
            continue
        info = _RID_DEVICE_INFO()
        info.cbSize = ctypes.sizeof(_RID_DEVICE_INFO)
        sz = wintypes.UINT(ctypes.sizeof(_RID_DEVICE_INFO))
        if user32.GetRawInputDeviceInfoW(item.hDevice, _RIDI_DEVICEINFO, ctypes.byref(info), ctypes.byref(sz)) == 0:
            continue
        hid = info.u.hid
        if hid.usUsagePage != _HID_PAGE_GENERIC_DESKTOP or hid.usUsage not in (
            _HID_USAGE_JOYSTICK,
            _HID_USAGE_GAMEPAD,
        ):
            continue

        name_len = wintypes.UINT(0)
        user32.GetRawInputDeviceInfoW(item.hDevice, _RIDI_DEVICENAME, None, ctypes.byref(name_len))
        dev_name = ""
        if name_len.value > 0:
            buf = ctypes.create_unicode_buffer(name_len.value)
            user32.GetRawInputDeviceInfoW(item.hDevice, _RIDI_DEVICENAME, buf, ctypes.byref(name_len))
            dev_name = buf.value

        vid = int(hid.dwVendorId)
        pid = int(hid.dwProductId)
        if vid == 0 and pid == 0 and dev_name:
            m = _VID_PID_RE.search(dev_name)
            if m:
                vid = int(m.group(1), 16)
                pid = int(m.group(2), 16)

        sig = (vid, pid, dev_name.lower())
        if sig in seen_keys:
            continue
        seen_keys.add(sig)
        found.append(classify_hid_device(vid, pid, dev_name))
    return found


def detect_connected_controllers() -> dict[str, Any]:
    """Detect connected Xbox, PlayStation, or Steam controllers via RawInput HID + XInput."""
    slots = active_xinput_slots()
    hid_devices = _enumerate_hid_gamepads()

    # If a virtual &IG_ device exists while zero XInput slots are live, drop powered-off dongles.
    active_devices = [d for d in hid_devices if not d["virtual"] or bool(slots)]

    if not active_devices and slots:
        active_devices = [
            {
                "type": "xbox",
                "name": f"Xbox Controller (XInput Slot {slots[0] + 1})",
                "vid": "0x045E",
                "pid": "0x028E",
                "virtual": True,
                "priority": 10,
            }
        ]

    active_devices.sort(key=lambda d: (-int(d["priority"]), str(d["name"])))
    primary = active_devices[0] if active_devices else None
    return {
        "detectedType": primary["type"] if primary else None,
        "detectedName": primary["name"] if primary else "None detected (default: Xbox)",
        "xinputSlots": slots,
        "devices": active_devices,
        "defaultType": "xbox",
    }

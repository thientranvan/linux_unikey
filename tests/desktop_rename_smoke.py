#!/usr/bin/env python3
"""Rename one empty temporary Desktop folder using real Telex key events."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import time

import pyatspi

x11 = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
display = x11.XOpenDisplay(None)
assert display


def event(name, pressed):
    code = x11.XKeysymToKeycode(display, x11.XStringToKeysym(name.encode()))
    assert code, name
    xtst.XTestFakeKeyEvent(display, code, pressed, 0)
    x11.XFlush(display)


def key(name):
    event(name, 1)
    event(name, 0)
    time.sleep(0.05)


def label(node, name):
    if node.getRoleName() == "label" and node.name.replace("\n", "").replace("\u200b", "") == name:
        return node
    for child in node:
        found = label(child, name)
        if found is not None:
            return found
    return None


desktop = subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip()
file_test = os.getenv("SMOKE_RENAME_FILE", "false").lower() == "true"
if file_test:
    descriptor, filename = tempfile.mkstemp(prefix="linux-unikey-test-", dir=desktop)
    os.close(descriptor)
    folder = Path(filename)
else:
    folder = Path(tempfile.mkdtemp(prefix="linux-unikey-test-", dir=desktop))
target = folder.with_name(folder.name + " con mèo")
try:
    showing = subprocess.check_output(["xprop", "-root", "_NET_SHOWING_DESKTOP"], text=True)
    if not showing.strip().endswith("= 1"):
        event("Super_L", 1)
        key("d")
        event("Super_L", 0)
    time.sleep(1)
    app = next(a for a in pyatspi.Registry.getDesktop(0) if a.name == "gjs")
    deadline = time.monotonic() + 5
    icon = None
    while icon is None and time.monotonic() < deadline:
        icon = label(app, folder.name)
        time.sleep(0.2)
    assert icon is not None, folder.name
    rect = icon.queryComponent().getExtents(pyatspi.DESKTOP_COORDS)
    xtst.XTestFakeMotionEvent(display, -1, rect.x + rect.width // 2, rect.y + rect.height // 2, 0)
    xtst.XTestFakeButtonEvent(display, 1, 1, 0)
    xtst.XTestFakeButtonEvent(display, 1, 0, 0)
    x11.XFlush(display)
    time.sleep(0.3)
    key("F2")
    time.sleep(0.8)
    key("End")
    for character in " con meof":
        key("space" if character == " " else character)
    key("Return")
    time.sleep(1)
    assert (target.is_file() if file_test else target.is_dir()), (folder.exists(), target)
    print(target.name)
finally:
    for path in (folder, target):
        if path.is_dir():
            os.rmdir(path)
        elif path.is_file():
            path.unlink()
    current = subprocess.check_output(["xprop", "-root", "_NET_SHOWING_DESKTOP"], text=True)
    if not showing.strip().endswith("= 1") and current.strip().endswith("= 1"):
        event("Super_L", 1)
        key("d")
        event("Super_L", 0)

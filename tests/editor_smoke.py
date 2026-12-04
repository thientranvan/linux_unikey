#!/usr/bin/env python3
import ctypes
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time


app = sys.argv[1] if len(sys.argv) > 1 else "gedit"
sequence = os.getenv("SMOKE_SEQUENCE", "con meof maf treof caay cau")
expected = os.getenv("SMOKE_EXPECTED", "con mèo mà trèo cây cau")
key_delay = float(os.getenv("SMOKE_KEY_DELAY", "0.05"))

x11 = ctypes.CDLL("libX11.so.6")
xtst = ctypes.CDLL("libXtst.so.6")
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
x11.XDefaultRootWindow.restype = ctypes.c_ulong
x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
x11.XInternAtom.restype = ctypes.c_ulong
x11.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p]
x11.XSetInputFocus.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
x11.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XKeysymToKeycode.restype = ctypes.c_ubyte
x11.XFlush.argtypes = [ctypes.c_void_p]
xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]

display = x11.XOpenDisplay(None)
assert display


class ClientMessageData(ctypes.Union):
    _fields_ = [("l", ctypes.c_long * 5)]


class ClientMessageEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("serial", ctypes.c_ulong),
        ("send_event", ctypes.c_int),
        ("display", ctypes.c_void_p),
        ("window", ctypes.c_ulong),
        ("message_type", ctypes.c_ulong),
        ("format", ctypes.c_int),
        ("data", ClientMessageData),
    ]


class XEvent(ctypes.Union):
    _fields_ = [("xclient", ClientMessageEvent), ("pad", ctypes.c_long * 24)]


def windows():
    tree = subprocess.run(
        ["xwininfo", "-root", "-tree"], text=True, capture_output=True
    ).stdout
    pattern = r'^\s+(0x[0-9a-f]+) ".*": \("([^"]*)" "([^"]*)"\)'
    return {
        int(window, 16)
        for window, name, cls in re.findall(pattern, tree, re.MULTILINE)
        if app in (name + " " + cls).lower()
    }


def window_area(window):
    info = subprocess.run(
        ["xwininfo", "-id", hex(window)], text=True, capture_output=True
    ).stdout
    if "Map State: IsViewable" not in info:
        return 0
    width = re.search(r"Width: (\d+)", info)
    height = re.search(r"Height: (\d+)", info)
    return int(width.group(1)) * int(height.group(1)) if width and height else 0


def keycode(name):
    result = x11.XKeysymToKeycode(display, x11.XStringToKeysym(name.encode()))
    assert result, name
    return result


def key(name, control=False):
    if control:
        xtst.XTestFakeKeyEvent(display, keycode("Control_L"), 1, 0)
    xtst.XTestFakeKeyEvent(display, keycode(name), 1, 0)
    xtst.XTestFakeKeyEvent(display, keycode(name), 0, 0)
    if control:
        xtst.XTestFakeKeyEvent(display, keycode("Control_L"), 0, 0)
    x11.XFlush(display)
    time.sleep(key_delay)


def focus(window):
    event = XEvent()
    event.xclient.type = 33
    event.xclient.display = display
    event.xclient.window = window
    event.xclient.message_type = x11.XInternAtom(display, b"_NET_ACTIVE_WINDOW", 0)
    event.xclient.format = 32
    event.xclient.data.l[0] = 1
    root = x11.XDefaultRootWindow(display)
    x11.XSendEvent(display, root, 0, (1 << 19) | (1 << 20), ctypes.byref(event))
    x11.XRaiseWindow(display, window)
    x11.XFlush(display)
    time.sleep(0.5)
    x11.XSetInputFocus(display, window, 1, 0)
    x11.XFlush(display)


before = windows()
profile = tempfile.mkdtemp(prefix="linux-unikey-libreoffice-") if app == "libreoffice" else None
rename_directory = tempfile.mkdtemp(prefix="linux-unikey-rename-") if app == "nautilus" else None
if rename_directory:
    if os.getenv("SMOKE_RENAME_FILE"):
        with open(os.path.join(rename_directory, "rename-me.txt"), "x"):
            pass
    else:
        os.mkdir(os.path.join(rename_directory, "rename-me"))
command = (["gedit", "--standalone", "--new-window"] if app == "gedit" else [
    "libreoffice", f"-env:UserInstallation=file://{profile}", "--writer", "--nologo", "--norestore",
])
if rename_directory:
    command = ["nautilus", "--new-window", rename_directory]
process = subprocess.Popen(
    command, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)
clipboard = subprocess.run(
    ["xclip", "-selection", "clipboard", "-o"], text=True, capture_output=True
).stdout

try:
    deadline = time.monotonic() + 10
    created = set()
    while time.monotonic() < deadline:
        time.sleep(0.2)
        created = windows() - before
        if created and max(map(window_area, created)) > 0:
            break
    assert created, f"{app} window did not open"
    window = max(created, key=window_area)
    assert window_area(window) > 0
    focus(window)
    time.sleep(1)
    if os.getenv("SMOKE_DEBUG"):
        print(subprocess.check_output(["xprop", "-root", "_NET_ACTIVE_WINDOW"], text=True).strip())
        print(subprocess.check_output(["xprop", "-id", hex(window), "WM_CLASS"], text=True).strip())

    if rename_directory:
        key("l", control=True)
        subprocess.run(["xclip", "-selection", "clipboard"], input=rename_directory, text=True, check=True)
        key("v", control=True)
        key("Return")
        time.sleep(1)
        key("Escape")
        key("a", control=True)
        time.sleep(0.3)
        key("F2")
        time.sleep(0.8)

    for character in sequence:
        key({" ": "space", "\b": "BackSpace", "\n": "Return"}.get(character, character))
    time.sleep(0.5)
    if rename_directory:
        key("Return")
        time.sleep(0.5)
        assert os.path.exists(os.path.join(rename_directory, expected)), os.listdir(rename_directory)
        print(expected)
        key("w", control=True)
        sys.exit(0)
    key("a", control=True)
    time.sleep(0.1)
    key("c", control=True)
    time.sleep(0.2)
    result = subprocess.check_output(["xclip", "-selection", "clipboard", "-o"], text=True)
    assert result.strip() == expected, (result, expected)
    print(result.strip())
finally:
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=5)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        pass
    if profile is not None:
        shutil.rmtree(profile, ignore_errors=True)
    if rename_directory is not None:
        shutil.rmtree(rename_directory, ignore_errors=True)
    subprocess.run(["xclip", "-selection", "clipboard"], input=clipboard, text=True)

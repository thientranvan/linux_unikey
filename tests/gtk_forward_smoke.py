#!/usr/bin/env python3
import ctypes
import os
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gio, GLib, Gtk

custom_sequence = os.getenv("SMOKE_SEQUENCE")
sequence = (list(custom_sequence) if custom_sequence is not None else
            list("tieengs") + ["BackSpace"] + list(" con meof maf treof caay cau") + ["BackSpace", "BackSpace"])
expected = os.getenv("SMOKE_EXPECTED", "tiến con mèo mà trèo cây c")
result = []

settings = Gio.Settings.new("org.freedesktop.ibus.engine.unikey")
assert settings.get_boolean("direct-forward")
original_auto_capitalize = settings.get_boolean("auto-capitalize")
settings.set_boolean("auto-capitalize", os.getenv("SMOKE_AUTO_CAPITALIZE", "false").lower() == "true")

window = Gtk.Window(title="linux-unikey-lag-smoke")
if os.getenv("SMOKE_WM_CLASS"):
    window.set_wmclass(os.environ["SMOKE_WM_CLASS"], os.environ["SMOKE_WM_CLASS"])
text_view = os.getenv("SMOKE_TEXT_VIEW", "false").lower() == "true"
entry = Gtk.TextView() if text_view else Gtk.Entry()
rename_popover = os.getenv("SMOKE_RENAME_POPOVER", "false").lower() == "true"
search_keys = []
if rename_popover:
    button = Gtk.Button(label="Rename test")
    window.add(button)
    popover = Gtk.Popover.new(button)
    popover.add(entry)
    window.connect("key-press-event", lambda widget, event: search_keys.append(event.keyval) or False)
else:
    window.add(entry)
window.set_default_size(480, 60)
window.show_all()
window.present()
if rename_popover:
    popover.show_all()
    popover.popup()
entry.grab_focus()


def send_keys():
    x11 = ctypes.CDLL("libX11.so.6")
    xtst = ctypes.CDLL("libXtst.so.6")
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
    x11.XStringToKeysym.restype = ctypes.c_ulong
    x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    x11.XKeysymToKeycode.restype = ctypes.c_ubyte
    x11.XFlush.argtypes = [ctypes.c_void_p]
    xtst.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]

    display = x11.XOpenDisplay(None)
    assert display
    for key in sequence:
        if key == "\x14":
            for name, pressed in ((b"Control_L", 1), (b"Shift_L", 1),
                                  (b"Shift_L", 0), (b"Control_L", 0)):
                code = x11.XKeysymToKeycode(display, x11.XStringToKeysym(name))
                xtst.XTestFakeKeyEvent(display, code, pressed, 0)
            x11.XFlush(display)
            time.sleep(0.05)
            continue
        names = {" ": "space", "\n": "Return", ".": "period", "!": "1", "?": "slash"}
        name = names.get(key, key).encode()
        keycode = x11.XKeysymToKeycode(display, x11.XStringToKeysym(name))
        assert keycode
        shift = key in "!?"
        shift_keycode = x11.XKeysymToKeycode(display, x11.XStringToKeysym(b"Shift_L"))
        if shift:
            xtst.XTestFakeKeyEvent(display, shift_keycode, 1, 0)
        xtst.XTestFakeKeyEvent(display, keycode, 1, 0)
        xtst.XTestFakeKeyEvent(display, keycode, 0, 0)
        if shift:
            xtst.XTestFakeKeyEvent(display, shift_keycode, 0, 0)
        x11.XFlush(display)
        time.sleep(0.001)


def finish():
    if text_view:
        buffer = entry.get_buffer()
        result.append(buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), True))
    else:
        result.append(entry.get_text())
    window.destroy()
    Gtk.main_quit()
    return False


def lag_while_typing():
    threading.Thread(target=send_keys, daemon=True).start()
    time.sleep(0.5)
    GLib.timeout_add(800, finish)
    return False


GLib.timeout_add(700, lag_while_typing)
GLib.timeout_add_seconds(5, lambda: (Gtk.main_quit(), False)[1])
try:
    Gtk.main()
    assert result == [expected], (result, expected)
    if rename_popover:
        assert not search_keys, search_keys
    print(result[0])
finally:
    settings.set_boolean("auto-capitalize", original_auto_capitalize)

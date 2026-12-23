import os
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from Platform import IS_WINDOWS

FACE = "#f0f0f0"
WINDOW = "#ffffff"
TEXT = "#000000"
GRAY_TEXT = "#6d6d6d"
ACCENT = "#0078d7"
ACCENT_TEXT = "#ffffff"

BTN_BG = "#e1e1e1"
BTN_BORDER = "#adadad"
BTN_HOVER_BG = "#e5f1fb"
BTN_PRESSED_BG = "#cce4f7"
BTN_PRESSED_BORDER = "#005499"
BTN_DISABLED_TEXT = "#838383"

MENU_ACTIVE = "#91c9f7"
SCROLL_THUMB = "#cdcdcd"
SCROLL_THUMB_ACTIVE = "#a6a6a6"

_UI_FONTS = ("Segoe UI", "Selawik", "Open Sans", "Noto Sans", "Cantarell",
             "Ubuntu", "DejaVu Sans", "Liberation Sans", "Arial")
_MONO_FONTS = ("Consolas", "DejaVu Sans Mono", "Liberation Mono",
               "Noto Sans Mono", "Courier New")
_NAMED_FONTS = ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                "TkTooltipFont", "TkIconFont", "TkSmallCaptionFont")


_ui_family = "Segoe UI"


def ui_font(size: int = 9, weight: str = "normal"):
    return (_ui_family, size, weight)


def _pick_family(root, candidates, fallback):
    available = {name.lower(): name for name in tkfont.families(root)}
    for name in candidates:
        if name.lower() in available:
            return available[name.lower()]
    return fallback


def _setup_scaling(root):
    raw = os.getenv("MINICUBE_UI_SCALING")
    try:
        scaling = float(raw) if raw else 96 / 72
    except ValueError:
        scaling = 96 / 72
    root.tk.call("tk", "scaling", scaling)


def _setup_fonts(root):
    global _ui_family
    family = _pick_family(root, _UI_FONTS, "TkDefaultFont")
    _ui_family = family
    mono = _pick_family(root, _MONO_FONTS, "TkFixedFont")
    for name in _NAMED_FONTS:
        try:
            tkfont.nametofont(name, root=root).configure(family=family, size=9, weight="normal")
        except tk.TclError:
            pass
    try:
        tkfont.nametofont("TkCaptionFont", root=root).configure(family=family, size=9, weight="bold")
        tkfont.nametofont("TkFixedFont", root=root).configure(family=mono, size=9)
    except tk.TclError:
        pass


def _setup_options(root):
    def opt(pattern, value):
        root.option_add(pattern, value, 60)

    root.configure(background=FACE)

    for cls in ("Frame", "Toplevel", "Label", "Labelframe", "Message", "Scale"):
        opt(f"*{cls}.background", FACE)
        opt(f"*{cls}.foreground", TEXT)
        opt(f"*{cls}.highlightBackground", FACE)

    for cls in ("Checkbutton", "Radiobutton"):
        opt(f"*{cls}.background", FACE)
        opt(f"*{cls}.foreground", TEXT)
        opt(f"*{cls}.activeBackground", FACE)
        opt(f"*{cls}.activeForeground", TEXT)
        opt(f"*{cls}.highlightBackground", FACE)
        opt(f"*{cls}.selectColor", WINDOW)
        opt(f"*{cls}.disabledForeground", BTN_DISABLED_TEXT)

    opt("*Button.background", BTN_BG)
    opt("*Button.foreground", TEXT)
    opt("*Button.activeBackground", BTN_HOVER_BG)
    opt("*Button.activeForeground", TEXT)
    opt("*Button.disabledForeground", BTN_DISABLED_TEXT)
    opt("*Button.relief", "flat")
    opt("*Button.borderWidth", "0")
    opt("*Button.highlightThickness", "1")
    opt("*Button.highlightBackground", BTN_BORDER)
    opt("*Button.highlightColor", ACCENT)
    opt("*Button.padX", "11")
    opt("*Button.padY", "1")

    for cls in ("Entry", "Spinbox", "Text", "Listbox"):
        opt(f"*{cls}.background", WINDOW)
        opt(f"*{cls}.foreground", TEXT)
        opt(f"*{cls}.selectBackground", ACCENT)
        opt(f"*{cls}.selectForeground", ACCENT_TEXT)
        opt(f"*{cls}.highlightBackground", FACE)
        opt(f"*{cls}.highlightColor", FACE)
        opt(f"*{cls}.insertBackground", TEXT)
        opt(f"*{cls}.disabledForeground", GRAY_TEXT)
    opt("*Entry.relief", "sunken")
    opt("*Entry.borderWidth", "2")

    opt("*Menu.background", FACE)
    opt("*Menu.foreground", TEXT)
    opt("*Menu.activeBackground", MENU_ACTIVE)
    opt("*Menu.activeForeground", TEXT)
    opt("*Menu.disabledForeground", BTN_DISABLED_TEXT)
    opt("*Menu.selectColor", TEXT)
    opt("*Menu.relief", "flat")
    opt("*Menu.borderWidth", "1")
    opt("*Menu.activeBorderWidth", "0")

    opt("*Scrollbar.background", SCROLL_THUMB)
    opt("*Scrollbar.activeBackground", SCROLL_THUMB_ACTIVE)
    opt("*Scrollbar.troughColor", FACE)
    opt("*Scrollbar.highlightThickness", "0")
    opt("*Scrollbar.borderWidth", "0")
    opt("*Scrollbar.elementBorderWidth", "1")
    opt("*Scrollbar.width", "17")

    opt("*TCombobox*Listbox.background", WINDOW)
    opt("*TCombobox*Listbox.foreground", TEXT)
    opt("*TCombobox*Listbox.selectBackground", ACCENT)
    opt("*TCombobox*Listbox.selectForeground", ACCENT_TEXT)


def _setup_button_states(root):
    def safe(widget, **kwargs):
        try:
            if str(widget.cget("state")) != "disabled":
                widget.configure(**kwargs)
        except tk.TclError:
            pass

    root.bind_class("Button", "<Enter>", lambda e: safe(e.widget, highlightbackground=ACCENT), add="+")
    root.bind_class("Button", "<Leave>", lambda e: safe(
        e.widget, highlightbackground=BTN_BORDER, activebackground=BTN_HOVER_BG), add="+")
    root.bind_class("Button", "<ButtonPress-1>", lambda e: safe(
        e.widget, activebackground=BTN_PRESSED_BG, highlightbackground=BTN_PRESSED_BORDER), add="+")
    root.bind_class("Button", "<ButtonRelease-1>", lambda e: safe(
        e.widget, activebackground=BTN_HOVER_BG, highlightbackground=ACCENT), add="+")


def apply_windows_look(root: tk.Tk):
    if IS_WINDOWS:
        return
    _setup_scaling(root)
    _setup_fonts(root)
    _setup_options(root)
    _setup_button_states(root)
    ttk.Style(root).theme_use("default")
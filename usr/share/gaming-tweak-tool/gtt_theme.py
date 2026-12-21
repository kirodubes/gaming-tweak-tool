"""The GTK theme to start with, resolved the way archlinux-tweak-tool does it, set before GTK opens the display.

GTK 4.24 fails to load a theme's gtk.gresource when the theme changes at runtime, so gresource themes (every Arc
theme) left the window unstyled and light while ATT, which sets GTK_THEME first, followed the desktop (riker,
Cinnamon, 2026-12-21). No GTK import here: importing Gtk 4 opens the display. Byte-identical in both apps.
"""

import os
import subprocess
from pathlib import Path

THEME_DIRS = (Path("/usr/share/themes"), Path.home() / ".themes")


def _read_gtk_theme():
    theme = os.environ.get("GTK_THEME", "").strip("\"'") or None
    if not theme:
        try:
            for line in Path("/etc/environment").read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("GTK_THEME="):
                    theme = line.split("=", 1)[1].strip().strip("\"'")
                    break
        except OSError:
            pass
    return theme


def parse_gtk_theme(raw):
    """(name without a -dark ending, dark) for a theme name."""
    if not raw:
        return None, False
    is_dark = raw.lower().endswith("-dark")
    return (raw[:-5] if is_dark else raw), is_dark


def _theme_dir_exists(name):
    return any((base / name).is_dir() for base in THEME_DIRS)


def _is_plasma_session():
    try:
        if subprocess.run(["pgrep", "-u", str(os.getuid()), "-x", "plasmashell"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode == 0:
            return True
    except OSError:
        pass
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    return "kde" in desktop or "plasma" in desktop


def plasma_dark(kdeglobals_text):
    """True when a kdeglobals colour scheme is dark, judged by the window background's luminance."""
    background, scheme_name, section = None, "", ""
    for line in kdeglobals_text.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line
        elif section == "[General]" and line.startswith("ColorScheme="):
            scheme_name = line.split("=", 1)[1]
        elif section == "[Colors:Window]" and line.startswith("BackgroundNormal="):
            background = line.split("=", 1)[1]
    if background:
        try:
            r, g, b = (int(v) for v in background.split(",")[:3])
            return (0.299 * r + 0.587 * g + 0.114 * b) < 128
        except ValueError:
            pass
    return "dark" in scheme_name.lower()


def _gsetting(key):
    try:
        out = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", key], capture_output=True,
                             text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = out.stdout.strip().strip("'\"")
    return value if out.returncode == 0 and value else None


def resolve():
    """(theme name, dark) to start with, or (None, False) to leave GTK alone."""
    raw = _read_gtk_theme()
    if raw:
        name, dark = parse_gtk_theme(raw)
        # Some themes ship only their dark folder (e.g. Sweet-Dark): keep the full name then
        if not _theme_dir_exists(name) and _theme_dir_exists(raw):
            name = raw
        return name, dark
    if _is_plasma_session():
        try:
            dark = plasma_dark((Path.home() / ".config/kdeglobals").read_text(encoding="utf-8"))
        except OSError:
            dark = False
        breeze = "Breeze-Dark" if dark else "Breeze"
        return (breeze if _theme_dir_exists(breeze) else "Adwaita"), dark
    raw, scheme = _gsetting("gtk-theme"), _gsetting("color-scheme")
    if not raw and not scheme:
        return None, False
    stripped, name_dark = parse_gtk_theme(raw)
    dark = scheme == "prefer-dark" or name_dark
    for candidate in (raw, stripped):
        if candidate and _theme_dir_exists(candidate):
            return candidate, dark
    return "Adwaita", dark


def apply():
    """Put the resolved theme into GTK_THEME; call before Gtk is imported."""
    name, dark = resolve()
    if name:
        os.environ["GTK_THEME"] = name + (":dark" if dark else "")

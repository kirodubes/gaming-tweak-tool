#!/usr/bin/env python3
"""Gaming Tweak Tool: get Steam working on Arch Linux."""

# ── Force Python UTF-8 mode on a non-UTF-8 locale ─────────────────────────
# Never crash on a non-UTF-8 system locale (e.g. latin-1 fr_BE). Under such a
# locale Python encodes stdout and subprocess output with latin-1, so any
# non-ASCII glyph raises a Unicode error. UTF-8 mode forces UTF-8 regardless of
# LANG. Re-exec only when the locale's encoding is not UTF-8 — a normal UTF-8
# desktop is left untouched; the guard is loop-safe (the re-exec'd process is
# UTF-8 already).
import codecs
import os
import sys

if codecs.lookup(sys.getfilesystemencoding()).name != "utf-8":
    os.environ["PYTHONUTF8"] = "1"
    os.execv(sys.executable, [sys.executable, "-X", "utf8", *sys.argv])

# Spawned shells inherit our locale; if it is not UTF-8 their output renders as
# mojibake. Keep the user's locale when it is already UTF-8, otherwise fall back
# to C.UTF-8 so child output stays readable.
_cur_locale = os.environ.get("LC_ALL") or os.environ.get("LC_CTYPE") or os.environ.get("LANG") or ""
if "utf-8" not in _cur_locale.lower() and "utf8" not in _cur_locale.lower():
    os.environ["LANG"] = "C.UTF-8"
    os.environ["LC_ALL"] = "C.UTF-8"

# The theme goes in through GTK_THEME before GTK opens the display, as in archlinux-tweak-tool: set later,
# gresource themes (Arc) never load and the window stays light while the desktop is dark
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gtt_theme  # noqa: E402

gtt_theme.apply()

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk  # noqa: E402

# sidebar + an 800 px picture of a Premium page + margins
DEFAULT_WIDTH = 1100
DEFAULT_HEIGHT = 900

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import gtt_config  # noqa: E402
import gtt_shell  # noqa: E402
import log  # noqa: E402


class GamingTweakApp(Gtk.Application):
    """GTK4 application entry point for gaming-tweak-tool."""

    def __init__(self):
        # the window said "python3" (WM_CLASS), so the Cinnamon panel showed a generic gear (riker, 2026-12-20)
        GLib.set_prgname("gaming-tweak-tool")
        Gtk.Window.set_default_icon_name("applications-games")
        super().__init__(application_id="com.kiro.gaming-tweak-tool")
        self.connect("activate", self.on_activate)

    def on_activate(self, _app):
        # A second launch activates this running instance again: raise its window, don't add a second one
        window = self.get_active_window() or Main(self)
        window.present()


class Main(Gtk.ApplicationWindow):
    """Main application window."""

    def __init__(self, app):
        super().__init__(application=app, title="Gaming Tweak Tool")
        self._prefs = gtt_config.load_prefs()
        # A saved size smaller than the default would hide the GameMode buttons: never open below it
        w = max(self._prefs.get("window_width", 0), DEFAULT_WIDTH)
        h = max(self._prefs.get("window_height", 0), DEFAULT_HEIGHT)
        self.set_default_size(w, h)
        self.connect("close-request", self._on_close)
        self._load_css()
        self._build_headerbar()
        gtt_shell.build(self)
        log.log_timing("GUI built")

    def _build_headerbar(self):
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        self.set_titlebar(header)

    def _load_css(self):
        css_path = os.path.join(BASE_DIR, "gtt.css")
        if not os.path.isfile(css_path):
            return
        provider = Gtk.CssProvider()
        provider.load_from_path(css_path)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def _on_close(self, _window):
        w, h = self.get_default_size()
        gtt_config.update_prefs({"window_width": w, "window_height": h})
        return False


def main():
    """Parse the debug flags and run the application."""
    if "--debug" in sys.argv:
        log.DEBUG = True
    if "--dev" in sys.argv:
        log.DEV = True
    if "--page" in sys.argv[:-1]:
        gtt_shell.START_PAGE = sys.argv[sys.argv.index("--page") + 1]
    log.log_section("Gaming Tweak Tool")
    app = GamingTweakApp()
    app.run(None)


if __name__ == "__main__":
    main()

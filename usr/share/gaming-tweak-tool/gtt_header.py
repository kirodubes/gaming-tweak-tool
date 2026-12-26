"""Top row shared with the other Kiro tweak tools: title, version, language, Support, Quit."""

import os
import shutil
import subprocess
import sys
import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

import gtt_i18n
import log
from gtt_i18n import _
from gtt_spinner import to_window

_FUNDING = [
    ("GitHub Sponsors", "https://github.com/sponsors/erikdubois", _("best value — almost all goes to the project")),
    ("Ko-fi", "https://ko-fi.com/erikdubois", _("buy a coffee — one-off tip")),
    ("Patreon", "https://www.patreon.com/kiroproject", _("membership tiers + perks")),
    (_("YouTube membership"), "https://www.youtube.com/@ErikDubois/join", _("join on YouTube")),
    ("PayPal", "https://www.paypal.me/erikdubois", _("direct one-off")),
]


# Last resort when neither the default handler nor xdg-open opens a URL (same list as ATT's _KNOWN_BROWSERS).
_BROWSERS = ("firefox", "chromium", "brave", "librewolf", "vivaldi", "opera", "google-chrome-stable", "falkon",
             "qutebrowser", "epiphany", "thorium-browser")

_PACKAGES = "/var/lib/pacman/local"


def _open_url(_parent, url):
    # Not Gtk.UriLauncher: it asks the xdg-desktop-portal, which in a bare X11 WM session often has no working
    # OpenURI backend, and then nothing opens and nothing is reported (2026-12-17, Get Premium on Ko-fi on awesome).
    try:
        if Gio.AppInfo.launch_default_for_uri(url, None):
            return
    except GLib.Error as error:
        log.log_warn(f"No default browser opened {url}: {error.message}")
    threading.Thread(target=_open_url_fallback, args=(url,), daemon=True).start()


def _open_url_fallback(url):
    # xdg-open without a desktop waits for the browser it starts: still running after 5 s means it opened.
    for command in (["xdg-open", url], *([browser, url] for browser in _BROWSERS)):
        if not shutil.which(command[0]):
            continue
        try:
            process = subprocess.Popen(command, start_new_session=True, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if process.wait(timeout=5) == 0:
                return
        except subprocess.TimeoutExpired:
            return
        except OSError as error:
            log.log_warn(f"{command[0]} failed for {url}: {error}")
            continue
        log.log_warn(f"{command[0]} could not open {url}")
    log.log_error(f"No browser found to open {url}")


def _language_controls():
    """Build the header-row language dropdown, its Restart now button and the saved note."""
    codes = [None, *gtt_i18n.available()]
    labels = [_("System ({language})").format(language=gtt_i18n.name(gtt_i18n.SYSTEM))]
    labels.extend(gtt_i18n.name(code) for code in codes[1:])
    dropdown = Gtk.DropDown.new_from_strings(labels)
    dropdown.set_tooltip_text(_("Language"))
    dropdown.set_valign(Gtk.Align.CENTER)
    dropdown.set_selected(codes.index(gtt_i18n.chosen()))
    note = Gtk.Label(xalign=1, wrap=True, visible=False)
    note.set_margin_end(12)
    restart = Gtk.Button(label=_("Restart now"), visible=False)
    restart.set_valign(Gtk.Align.CENTER)

    def on_language_changed(_dropdown, _pspec):
        code = codes[dropdown.get_selected()]
        gtt_i18n.save_choice(code)
        changed = (code or gtt_i18n.SYSTEM) != (gtt_i18n.ACTIVE or gtt_i18n.SYSTEM)
        note.set_text(_("Saved. The app shows the new language when it starts again.") if changed else "")
        note.set_visible(changed)
        restart.set_visible(changed)

    def on_restart(_widget):
        argv = [sys.executable, os.path.abspath(sys.argv[0]), *sys.argv[1:]]
        gtt_i18n.restore_environment()
        os.execv(sys.executable, argv)

    dropdown.connect("notify::selected", on_language_changed)
    restart.connect("clicked", on_restart)
    return dropdown, note, restart


def _show_support_dialog(window):
    support_title = _("Support {product}").format(product="Kiro")
    dlg = Gtk.Window(title=support_title, transient_for=window, modal=True)
    dlg.set_default_size(440, -1)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    for side in ("start", "end", "top", "bottom"):
        getattr(box, f"set_margin_{side}")(18)

    heading = Gtk.Label(xalign=0)
    heading.set_markup(f"<b>{GLib.markup_escape_text(support_title)}</b>")
    box.append(heading)

    intro = Gtk.Label(xalign=0)
    intro.add_css_class("info-label")
    intro.set_wrap(True)
    intro.set_max_width_chars(52)
    intro.set_label(
        _("Our tools are built by one person, for the community — and kept free. "
          "If {product} saves you time, a little support keeps the work going. "
          "Thank you for being here.").format(product="Gaming Tweak Tool")
    )
    box.append(intro)

    for name, url, note in _FUNDING:
        btn = Gtk.Button()
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        label = Gtk.Label(xalign=0)
        label.set_markup(f"<b>{name}</b>")
        sub = Gtk.Label(label=note, xalign=0)
        sub.add_css_class("info-label")
        content.append(label)
        content.append(sub)
        btn.set_child(content)
        btn.connect("clicked", lambda _w, u=url: _open_url(dlg, u))
        box.append(btn)

    close = Gtk.Button(label=_("Close"))
    close.set_halign(Gtk.Align.END)
    close.connect("clicked", lambda _w: dlg.close())
    box.append(close)

    dlg.set_child(box)
    dlg.present()


def _steam_version():
    out = subprocess.run(["pacman", "-Q", "steam"], capture_output=True, text=True, check=False).stdout.split()
    return f"Steam {out[1]}" if len(out) == 2 else _("Steam not installed")


def _follow_steam(label):
    """Keep the version right when Steam is installed, updated or removed, in this app or outside it."""
    monitor = Gio.File.new_for_path(_PACKAGES).monitor_directory(Gio.FileMonitorFlags.NONE, None)
    waiting = 0

    def look():
        nonlocal waiting
        waiting = 0
        threading.Thread(target=lambda: to_window(label.set_label, _steam_version()), daemon=True).start()
        return False

    def changed(_monitor, file, _other, _event):
        nonlocal waiting
        if file.get_basename().startswith("steam-"):
            if waiting:
                GLib.source_remove(waiting)
            # pacman makes the folder first and fills it after that
            waiting = GLib.timeout_add_seconds(2, look)

    monitor.connect("changed", changed)
    label.steam_monitor = monitor  # without a reference the monitor stops


def build_header(window):
    """The top row and the language note under it, as one box."""
    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    header.set_margin_start(12)
    header.set_margin_end(12)
    header.set_margin_top(10)
    header.set_margin_bottom(8)
    title = Gtk.Label(label="Gaming Tweak Tool", xalign=0)
    title.set_name("title")
    title.set_hexpand(True)
    lbl_version = Gtk.Label(label=_steam_version())
    _follow_steam(lbl_version)
    lbl_version.add_css_class("info-label")
    lbl_version.set_valign(Gtk.Align.CENTER)
    btn_support = Gtk.Button(label=_("♥ Support"))
    btn_support.set_tooltip_text(_("Support Kiro's development"))
    btn_support.add_css_class("support-button")
    btn_support.connect("clicked", lambda _w: _show_support_dialog(window))
    btn_quit = Gtk.Button(label=_("Quit"))
    btn_quit.connect("clicked", lambda _w: window.close())
    language_dropdown, language_note, btn_restart = _language_controls()
    for w in (title, lbl_version, language_dropdown, btn_restart, btn_support, btn_quit):
        header.append(w)
    outer.append(header)
    outer.append(language_note)
    outer.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
    return outer

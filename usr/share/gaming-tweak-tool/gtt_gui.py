"""Status page: what Steam needs on this system and what is already there."""

import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_status
from gtt_i18n import _


def _row(title, ok, detail):
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    box.add_css_class("gtt-row")
    # A text mark, not an icon: "ok" icons are missing from several icon themes
    icon = Gtk.Label(label="\u2713" if ok else "!")
    icon.add_css_class("gtt-mark")
    icon.add_css_class("gtt-ok" if ok else "gtt-missing")
    box.append(icon)
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    head = Gtk.Label(xalign=0)
    head.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
    text.append(head)
    sub = Gtk.Label(label=detail, xalign=0, wrap=True)
    sub.add_css_class("dim-label")
    text.append(sub)
    box.append(text)
    return box


def _rows(status):
    if status.multilib:
        yield _("32-bit repository (multilib)"), True, _("On")
    else:
        yield _("32-bit repository (multilib)"), False, _("Off. Steam needs it. Kiro keeps it off by default.")
    gpus = ", ".join(desc for _v, desc in status.gpus) or _("No graphics card found")
    yield _("Graphics"), bool(status.gpus), gpus
    drivers = ", ".join(status.drivers) or _("No driver packages found")
    if status.kiro_hwd:
        drivers += "  ·  " + _("kiro-hwd profile: {profile}").format(profile=status.kiro_hwd.get("profile", "?"))
    yield _("Drivers"), bool(status.drivers), drivers
    if status.lib32_missing:
        yield _("32-bit drivers"), False, _("Missing: {pkgs}").format(pkgs=", ".join(status.lib32_missing))
    else:
        yield _("32-bit drivers"), True, _("Match the installed drivers")
    yield _("Steam"), status.steam, _("Installed") if status.steam else _("Not installed")


class StatusPage(Gtk.Box):
    """Ready / not ready summary plus one row per check."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.set_margin_top(18)
        self.set_margin_bottom(18)
        self.set_margin_start(18)
        self.set_margin_end(18)
        self._summary = Gtk.Label(xalign=0)
        self._summary.add_css_class("gtt-summary")
        self.append(self._summary)
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.append(self._list)
        refresh = Gtk.Button(label=_("Check again"))
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda _widget: self.refresh())
        self.append(refresh)
        self.refresh()

    def refresh(self):
        """Run the checks off the GTK thread, then redraw."""
        self._summary.set_text(_("Checking…"))
        threading.Thread(target=lambda: GLib.idle_add(self._show, gtt_status.check()), daemon=True).start()

    def _show(self, status):
        while child := self._list.get_first_child():
            self._list.remove(child)
        for title, ok, detail in _rows(status):
            self._list.append(_row(title, ok, detail))
        self._summary.set_text(_("Ready for Steam") if status.ready else _("Not ready for Steam yet"))
        self._summary.remove_css_class("gtt-ok" if not status.ready else "gtt-missing")
        self._summary.add_css_class("gtt-ok" if status.ready else "gtt-missing")
        return False


def build(window):
    """Put the pages into the main window."""
    scroller = Gtk.ScrolledWindow()
    scroller.set_child(StatusPage())
    window.set_child(scroller)

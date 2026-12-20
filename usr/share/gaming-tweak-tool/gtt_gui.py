"""Status page: what Steam needs on this system and what is already there."""

import subprocess
import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_header
import gtt_status
import gtt_steam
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
    for pkg, ver, lib, lib_ver in status.version_mismatch:
        yield _("Driver versions"), False, _("{a} {va} and {b} {vb} differ: update the system").format(
            a=pkg, va=ver, b=lib, vb=lib_ver
        )
    if not status.locale_ok:
        yield _("Language"), False, _("en_US.UTF-8 is not generated. Steam needs it; your own language stays.")
    yield _("Steam"), status.steam, _("Installed") if status.steam else _("Not installed")
    for note in status.known_issues:
        yield _("Known issue"), False, note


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
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._install = Gtk.Button(label=_("Set up Steam"))
        self._install.add_css_class("suggested-action")
        self._install.connect("clicked", lambda _widget: self._show_plan(gtt_steam.install_plan(self._status)))
        self._remove = Gtk.Button(label=_("Remove Steam"))
        self._remove.connect("clicked", lambda _widget: self._show_plan(gtt_steam.remove_plan(self._status)))
        self._launch = Gtk.Button(label=_("Launch Steam"))
        self._launch.connect("clicked", self._on_launch)
        refresh = Gtk.Button(label=_("Check again"))
        refresh.connect("clicked", lambda _widget: self.refresh())
        for b in (self._launch, self._install, self._remove, refresh):
            buttons.append(b)
        self.append(buttons)
        self._plan_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.append(self._plan_box)
        self._output = Gtk.TextView(editable=False, monospace=True, cursor_visible=False)
        self._output.set_vexpand(True)
        out_scroll = Gtk.ScrolledWindow(min_content_height=160)
        out_scroll.set_child(self._output)
        out_scroll.set_visible(False)
        self._out_scroll = out_scroll
        self.append(out_scroll)
        self._status = None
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
        self._status = status
        self._install.set_sensitive(not status.ready)
        self._remove.set_sensitive(status.steam)
        self._launch.set_sensitive(status.steam)
        # The main action follows the state: set up first, launch once ready
        if status.ready:
            self._install.remove_css_class("suggested-action")
            self._launch.add_css_class("suggested-action")
        else:
            self._launch.remove_css_class("suggested-action")
            self._install.add_css_class("suggested-action")
        self._summary.set_text(_("Ready for Steam") if status.ready else _("Not ready for Steam yet"))
        self._summary.remove_css_class("gtt-ok" if not status.ready else "gtt-missing")
        self._summary.add_css_class("gtt-ok" if status.ready else "gtt-missing")
        return False

    def _on_launch(self, _widget):
        # Own session: Steam keeps running when GTT closes
        subprocess.Popen(
            ["steam"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
        )

    def _clear_plan(self):
        while child := self._plan_box.get_first_child():
            self._plan_box.remove(child)

    def _show_plan(self, plan):
        self._clear_plan()
        if plan.blocked == "580xx":
            msg = _(
                "Your NVIDIA card uses the 580xx driver, which is not in Arch's own repos. "
                "Add the chaotic-aur repository (or cachyos) first, then check again."
            )
            self._plan_box.append(Gtk.Label(label=msg, xalign=0, wrap=True))
            return
        head = Gtk.Label(xalign=0)
        head.set_markup("<b>" + GLib.markup_escape_text(_("This will run, in order:")) + "</b>")
        self._plan_box.append(head)
        for n, step in enumerate(plan.steps, 1):
            self._plan_box.append(Gtk.Label(label=f"{n}. {step.text}", xalign=0, wrap=True))
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        run = Gtk.Button(label=_("Run"))
        run.add_css_class("suggested-action")
        run.connect("clicked", lambda _widget: self._run(plan.steps))
        cancel = Gtk.Button(label=_("Cancel"))
        cancel.connect("clicked", lambda _widget: self._clear_plan())
        row.append(run)
        row.append(cancel)
        self._plan_box.append(row)

    def _append_output(self, text):
        buf = self._output.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        self._output.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
        return False

    def _run(self, steps):
        self._clear_plan()
        self._out_scroll.set_visible(True)
        self._install.set_sensitive(False)
        self._remove.set_sensitive(False)
        threading.Thread(target=self._run_steps, args=(steps,), daemon=True).start()

    def _run_steps(self, steps):
        for step in steps:
            GLib.idle_add(self._append_output, f"\n==> {step.text}\n")
            proc = subprocess.Popen(step.argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                GLib.idle_add(self._append_output, line)
            if proc.wait() != 0:
                GLib.idle_add(self._append_output, "\n" + _("Stopped: this step failed or was cancelled.") + "\n")
                break
        GLib.idle_add(self.refresh)


def build(window):
    """Put the top row and the pages into the main window."""
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    root.append(gtt_header.build_header(window))
    scroller = Gtk.ScrolledWindow(vexpand=True)
    scroller.set_child(StatusPage())
    root.append(scroller)
    window.set_child(root)

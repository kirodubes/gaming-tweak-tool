"""Status page: what Steam needs on this system and what is already there."""

import os
import re
import subprocess
import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_gamemode
import gtt_header
import gtt_status
import gtt_steam
from gtt_i18n import N_, _


_PACMAN_ACTION = re.compile(r"^\((\d+)/(\d+)\) (installing|upgrading|reinstalling|removing|downgrading) (\S+)")
_PACMAN_DOWNLOAD = re.compile(r"^\s*(\S+?)-[^-\s]+-[^-\s]+-(?:x86_64|any)\s+downloading")
_ACTIONS = {
    "installing": N_("Installing {pkg} ({n} of {total})"),
    "reinstalling": N_("Installing {pkg} ({n} of {total})"),
    "upgrading": N_("Updating {pkg} ({n} of {total})"),
    "downgrading": N_("Updating {pkg} ({n} of {total})"),
    "removing": N_("Removing {pkg} ({n} of {total})"),
}


def activity_for(line):
    """A short "what is happening now" text for one line of pacman or helper output, or None."""
    m = _PACMAN_ACTION.match(line)
    if m:
        n, total, action, pkg = m.groups()
        return _(_ACTIONS[action]).format(pkg=pkg, n=n, total=total)
    m = _PACMAN_DOWNLOAD.match(line)
    if m:
        return _("Downloading {pkg}…").format(pkg=m.group(1))
    if line.startswith(":: Synchronizing package databases"):
        return _("Refreshing the package lists…")
    if line.startswith(":: Starting full system upgrade"):
        return _("Checking for system updates…")
    if line.startswith(":: Running post-transaction hooks"):
        return _("Finishing up…")
    if line.startswith(("Generating locales", "  en_US.UTF-8")):
        return _("Generating the en_US.UTF-8 locale…")
    return None


def _running_commands():
    names = set()
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open(f"/proc/{pid}/comm", encoding="utf-8") as f:
                    names.add(f.read().strip())
            except OSError:
                continue
    return names


def _gamemode_detail(status):
    if not status.gamemode:
        # xgettext:no-python-format
        return _("Not installed. GameMode gives a game more CPU while it runs (gamemoderun %command% in Steam).")
    parts = [_("Installed"), _("service on") if status.gamemode_service else _("service off")]
    if status.ananicy_active:
        parts.append(_("ananicy-cpp is still running: set up GameMode again to turn it off"))
    elif "ananicy" in status.gtt_state:
        parts.append(_("ananicy-cpp turned off by GTT"))
    return ", ".join(parts)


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


PREMIUM_URL = "https://ko-fi.com/s/e7acaa7bfb"


def _premium_preview():
    """A greyed list of the pages in Gaming Tweak Tool Premium, with a button to Ko-fi; layout only."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.set_margin_top(12)
    box.set_sensitive(False)
    box.add_css_class("dim-label")
    box.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
    head = Gtk.Label(xalign=0)
    head.set_markup("<b>" + GLib.markup_escape_text(_("Premium")) + "</b>")
    head.set_margin_top(8)
    box.append(head)
    for title, text in (
        (_("Launchers & tools"), _("Lutris, Heroic, Bottles, Proton builds, MangoHud and game controller drivers.")),
        (_("Launch options"), _("Build the Launch options line for each Steam game.")),
        (_("MangoHud"), _("Three presets for the on-screen display, with Revert.")),
        (_("Controllers"), _("See which controllers your system finds and test their buttons and sticks live.")),
        (_("Tweaks & performance mode"), _("Split-lock, shader cache and the power profile.")),
        (_("Benchmarks"), _("Run a benchmark game and keep your scores.")),
    ):
        line = Gtk.Label(xalign=0, wrap=True)
        line.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>: {GLib.markup_escape_text(text)}")
        box.append(line)
    wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    wrapper.append(box)
    button = Gtk.Button(label=_("Get Premium on Ko-fi"), halign=Gtk.Align.START)
    button.connect("clicked", lambda widget: gtt_header._open_url(widget, PREMIUM_URL))
    wrapper.append(button)
    return wrapper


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
        update_note = Gtk.Label(
            label=_("Set up Steam also updates your whole system first, as Arch Linux requires."), xalign=0, wrap=True
        )
        update_note.add_css_class("dim-label")
        self.append(update_note)
        activity = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._spinner = Gtk.Spinner()
        self._activity = Gtk.Label(xalign=0, wrap=True)
        activity.append(self._spinner)
        activity.append(self._activity)
        activity.set_visible(False)
        self._activity_box = activity
        self.append(activity)
        self._gm_row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        gm_buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._gm_install = Gtk.Button(label=_("Set up GameMode"))
        self._gm_install.connect(
            "clicked", lambda _widget: self._show_plan(gtt_gamemode.install_plan(self._status))
        )
        self._gm_remove = Gtk.Button(label=_("Remove GameMode"))
        self._gm_remove.connect("clicked", lambda _widget: self._show_plan(gtt_gamemode.remove_plan(self._status)))
        gm_buttons.append(self._gm_install)
        gm_buttons.append(self._gm_remove)
        self._gm_section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self._gm_section.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))
        self._gm_section.append(self._gm_row)
        self._gm_section.append(gm_buttons)
        self.insert_child_after(self._gm_section, buttons)
        self._plan_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.append(self._plan_box)
        self._output = Gtk.TextView(editable=False, monospace=True, cursor_visible=False)
        self._output.set_vexpand(True)
        out_scroll = Gtk.ScrolledWindow(min_content_height=160)
        out_scroll.set_child(self._output)
        details_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        details_label = Gtk.Label(xalign=0, hexpand=True)
        details_label.set_markup("<b>" + GLib.markup_escape_text(_("Details")) + "</b>")
        self._toggle_details = Gtk.Button(label=_("Hide"))
        self._toggle_details.connect("clicked", self._on_toggle_details)
        details_bar.append(details_label)
        details_bar.append(self._toggle_details)
        self._log_scroll = out_scroll
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        details.append(details_bar)
        details.append(out_scroll)
        details.set_visible(False)
        self._out_scroll = details
        self.append(details)
        self.append(_premium_preview())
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
        while child := self._gm_row.get_first_child():
            self._gm_row.remove(child)
        gm_ok = status.gamemode and status.gamemode_service and not status.ananicy_active
        self._gm_row.append(_row(_("GameMode"), gm_ok, _gamemode_detail(status)))
        self._gm_install.set_sensitive(not gm_ok)
        self._gm_remove.set_sensitive(status.gamemode)
        self._summary.set_text(_("Ready for Steam") if status.ready else _("Not ready for Steam yet"))
        self._summary.remove_css_class("gtt-ok" if not status.ready else "gtt-missing")
        self._summary.add_css_class("gtt-ok" if status.ready else "gtt-missing")
        return False

    def _set_activity(self, text, busy=True):
        self._activity_box.set_visible(bool(text))
        self._activity.set_text(text or "")
        self._spinner.set_spinning(busy)
        return False

    def _on_launch(self, _widget):
        # Own session: Steam keeps running when GTT closes
        subprocess.Popen(
            ["steam"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
        )
        self._launch.set_sensitive(False)
        self._set_activity(
            _("Steam is starting. Please be patient: the first start downloads Steam's own update, "
              "which can take a few minutes.")
        )
        self._launch_ticks = 0
        GLib.timeout_add_seconds(2, self._watch_steam)

    def _watch_steam(self):
        # steam = the bootstrapper updating itself; steamwebhelper = the Steam window is up
        self._launch_ticks += 1
        running = _running_commands()
        if "steamwebhelper" in running:
            self._set_activity(_("Steam is running."), busy=False)
            self._launch.set_sensitive(True)
            return False
        if "steam" in running:
            self._set_activity(_("Steam is updating itself and getting ready. Please be patient…"))
        if self._launch_ticks >= 300:
            self._set_activity(
                _("Steam has not shown its window after 10 minutes. Check your internet connection, "
                  "or start Steam from a terminal to see what it says."),
                busy=False,
            )
            self._launch.set_sensitive(True)
            return False
        return True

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
        # The password prompt is the confirmation: start at once, the step list goes into Details
        self._run(plan.steps)

    def _show_log(self, shown):
        self._log_scroll.set_visible(shown)
        self._toggle_details.set_label(_("Hide") if shown else _("Show"))

    def _on_toggle_details(self, _widget):
        self._show_log(not self._log_scroll.get_visible())

    def _append_output(self, text):
        buf = self._output.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        self._output.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
        return False

    def _run(self, steps):
        self._clear_plan()
        listing = "\n".join(f"{n}. {step.text}" for n, step in enumerate(steps, 1))
        self._output.get_buffer().set_text(_("This runs, in order:") + "\n" + listing + "\n")
        self._out_scroll.set_visible(True)
        self._show_log(True)
        # One run at a time: refresh() sets the buttons right again when it is done
        for b in (self._install, self._remove, self._launch, self._gm_install, self._gm_remove):
            b.set_sensitive(False)
        threading.Thread(target=self._run_steps, args=(steps,), daemon=True).start()

    @staticmethod
    def _step_text(n, total, text):
        return _("Step {n} of {total}: {text}").format(n=n, total=total, text=text)

    def _run_steps(self, steps):
        failed = False
        for n, step in enumerate(steps, 1):
            GLib.idle_add(self._set_activity, self._step_text(n, len(steps), step.text))
            GLib.idle_add(self._append_output, f"\n==> {step.text}\n")
            proc = subprocess.Popen(step.argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                GLib.idle_add(self._append_output, line)
                text = activity_for(line)
                if text:
                    GLib.idle_add(self._set_activity, self._step_text(n, len(steps), text))
            if proc.wait() != 0:
                GLib.idle_add(self._append_output, "\n" + _("Stopped: this step failed or was cancelled.") + "\n")
                failed = True
                break
        GLib.idle_add(self._set_activity, _("Stopped: see the details below.") if failed else _("Done."), False)
        GLib.idle_add(self.refresh)


def build(window):
    """Put the top row and the pages into the main window."""
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    root.append(gtt_header.build_header(window))
    scroller = Gtk.ScrolledWindow(vexpand=True)
    scroller.set_child(StatusPage())
    root.append(scroller)
    window.set_child(root)

"""Shared card pieces of the Gaming Tweak Tool pages: icons, grids, headings, badges, the run panel, chaotic-aur.

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium; each app's own icons/ folder sits next to it.
"""

import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_gui
from gtt_i18n import _
from gtt_info import info_button
from gtt_spinner import Spinner


def muted(text):
    """A wrapping, dimmed label."""
    label = Gtk.Label(label=text, xalign=0, wrap=True)
    label.add_css_class("dim-label")
    return label


class RunPanel(Gtk.Box):
    """Live activity line plus a Details panel for root steps run through the helper."""

    def __init__(self, on_done):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._on_done = on_done
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._spinner = Spinner()
        self._activity = Gtk.Label(xalign=0, wrap=True)
        row.append(self._spinner)
        row.append(self._activity)
        self.append(row)
        self._output = Gtk.TextView(editable=False, monospace=True, cursor_visible=False)
        self._scroll = Gtk.ScrolledWindow(min_content_height=160)
        self._scroll.set_child(self._output)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        label = Gtk.Label(xalign=0, hexpand=True)
        label.set_markup("<b>" + GLib.markup_escape_text(_("Details")) + "</b>")
        self._toggle = Gtk.Button(label=_("Hide"))
        self._toggle.connect("clicked", self._on_toggle)
        bar.append(label)
        bar.append(self._toggle)
        self._details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._details.append(bar)
        self._details.append(self._scroll)
        self.append(self._details)
        self.set_visible(False)

    def _on_toggle(self, _widget):
        shown = not self._scroll.get_visible()
        self._scroll.set_visible(shown)
        self._toggle.set_label(_("Hide") if shown else _("Show"))

    def _set_activity(self, text, busy=True):
        self._activity.set_text(text)
        self._spinner.set_spinning(busy)
        return False

    def _append(self, text):
        buf = self._output.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        self._output.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
        return False

    def run(self, steps):
        """Run the plan's steps one after the other off the GTK thread."""
        listing = "\n".join(f"{n}. {step.text}" for n, step in enumerate(steps, 1))
        self._output.get_buffer().set_text(_("This runs, in order:") + "\n" + listing + "\n")
        self._scroll.set_visible(True)
        self._toggle.set_label(_("Hide"))
        self.set_visible(True)
        threading.Thread(target=self._run_steps, args=(steps,), daemon=True).start()

    def _run_steps(self, steps):
        failed = False
        for n, step in enumerate(steps, 1):
            head = _("Step {n} of {total}: {text}")
            GLib.idle_add(self._set_activity, head.format(n=n, total=len(steps), text=step.text))
            GLib.idle_add(self._append, f"\n==> {step.text}\n")
            proc = subprocess.Popen(step.argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                GLib.idle_add(self._append, line)
                text = gtt_gui.activity_for(line)
                if text:
                    GLib.idle_add(self._set_activity, head.format(n=n, total=len(steps), text=text))
            if proc.wait() != 0:
                GLib.idle_add(self._append, "\n" + _("Stopped: this step failed or was cancelled.") + "\n")
                failed = True
                break
        GLib.idle_add(self._set_activity, _("Stopped: see the details below.") if failed else _("Done."), False)
        GLib.idle_add(self._on_done)


ICONS = Path(__file__).resolve().parent / "icons"


def card_icon(key, size=48):
    """The colourful icon this app ships for one card (a gamepad when there is none), so any icon theme shows it."""
    path = ICONS / f"{key}.svg"
    if not path.is_file():
        path = ICONS / "gamepad.svg"
    image = Gtk.Image.new_from_file(str(path))
    image.set_pixel_size(size)
    image.set_valign(Gtk.Align.START)
    return image


def card_grid():
    """Two columns of cards that drop to one in a narrow window."""
    return Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=2, min_children_per_line=1,
                       column_spacing=10, row_spacing=10, homogeneous=True, valign=Gtk.Align.START)


def section_heading(text):
    """A bold heading above a group of cards."""
    label = Gtk.Label(xalign=0)
    label.set_markup("<b>" + GLib.markup_escape_text(text) + "</b>")
    label.add_css_class("gttp-section")
    return label


def ask_chaotic(widget, on_yes):
    """Explain chaotic-aur and ask before turning it on; on_yes runs only after the user says yes."""
    dialog = Gtk.AlertDialog(
        message=_("Turn on the chaotic-aur repository?"),
        detail=_("chaotic-aur is a community repository with ready-built packages from the AUR, used by many Arch "
                 "users. Kiro and Arch Linux do not check its packages. This adds it to /etc/pacman.conf; you can "
                 "turn it off again in archlinux-tweak-tool."),
        buttons=[_("Cancel"), _("Turn on")], cancel_button=0, default_button=1)

    def done(dlg, result):
        try:
            if dlg.choose_finish(result) == 1:
                on_yes()
        except GLib.Error:
            pass

    dialog.choose(widget.get_root(), None, done)


def badge(text, css, answers=None):
    """A small coloured line on a card, e.g. which repository has the package, with an i when it has answers."""
    label = Gtk.Label(label=text, xalign=0)
    label.add_css_class("gttp-badge")
    label.add_css_class(css)
    if not answers:
        return label
    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    row.append(label)
    row.append(info_button(text, answers))
    return row

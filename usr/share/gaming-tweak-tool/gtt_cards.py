"""Shared card pieces of the Gaming Tweak Tool pages: icons, grids, headings, badges, the run panel, chaotic-aur.

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium; each app's own icons/ folder sits next to it.
"""

import subprocess
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk, Pango

import gtt_gui
from gtt_i18n import _
from gtt_info import info_button
from gtt_spinner import Spinner, to_window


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
        self.busy = False
        # the card that was clicked, and its own copy of the activity line: the panel is far below it
        self._key = None
        self._card_line = None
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
        if self._card_line:
            spinner, label = self._card_line
            label.set_text(text)
            label.set_tooltip_text(text)
            spinner.set_spinning(busy)
        return False

    def line_for(self, key):
        """The activity line for the card with this key; None when nothing runs or went wrong there."""
        if self._key is None or key != self._key:
            return None
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, valign=Gtk.Align.CENTER, margin_start=4)
        row.add_css_class("gtt-activity")
        spinner = Spinner()
        # next to the button and two lines at most: all cards are as tall as the tallest, so a line below the
        # button made every card grow and pushed the clicked one out of sight
        label = Gtk.Label(label=self._activity.get_text(), xalign=0, wrap=True, lines=2,
                          ellipsize=Pango.EllipsizeMode.END, max_width_chars=26)
        label.set_tooltip_text(label.get_text())
        spinner.set_spinning(self.busy)
        row.append(spinner)
        row.append(label)
        self._card_line = spinner, label
        return row

    def _finish(self, failed):
        self.busy = False
        self._set_activity(_("Stopped: see the details below.") if failed else _("Done."), False)
        if not failed:
            self._key = self._card_line = None
            # the fresh page says it all; after a failure the log stays, it tells why (Erik, 2026-12-25)
            self.set_visible(False)
        self._on_done()
        return False

    def _append(self, text):
        buf = self._output.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        self._output.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
        return False

    def run(self, steps, key=None):
        """Run the plan's steps one after the other off the GTK thread; key is the card that shows it too."""
        self.busy = True
        self._key, self._card_line = key, None
        self._set_activity(self._head(1, steps))
        listing = "\n".join(f"{n}. {step.text}" for n, step in enumerate(steps, 1))
        self._output.get_buffer().set_text(_("This runs, in order:") + "\n" + listing + "\n")
        self._scroll.set_visible(True)
        self._toggle.set_label(_("Hide"))
        self.set_visible(True)
        threading.Thread(target=self._run_steps, args=(steps,), daemon=True).start()

    @staticmethod
    def _head(n, steps, text=""):
        return _("Step {n} of {total}: {text}").format(n=n, total=len(steps), text=text or steps[n - 1].text)

    def _run_steps(self, steps):
        failed = False
        for n, step in enumerate(steps, 1):
            to_window(self._set_activity, self._head(n, steps))
            to_window(self._append, f"\n==> {step.text}\n")
            proc = subprocess.Popen(step.argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in proc.stdout:
                to_window(self._append, line)
                text = gtt_gui.activity_for(line)
                if text:
                    to_window(self._set_activity, self._head(n, steps, text))
            if proc.wait() != 0:
                to_window(self._append, "\n" + _("Stopped: this step failed or was cancelled.") + "\n")
                failed = True
                break
        to_window(self._finish, failed)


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

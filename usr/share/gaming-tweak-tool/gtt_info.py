"""The faint i next to a technical name: a click opens a plain explanation. Byte-identical in both apps."""

import math

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from gtt_i18n import _


def _draw(area, cr, width, height):
    # drawn here, not taken from the icon theme: some themes have hardly visible symbols
    size = min(width, height)
    colour = area.get_color()
    cr.set_source_rgba(colour.red, colour.green, colour.blue, colour.alpha)
    cr.set_line_width(1)
    cr.arc(width / 2, height / 2, size / 2 - 0.5, 0, 2 * math.pi)
    cr.stroke()
    cr.arc(width / 2, height * 0.29, size * 0.07, 0, 2 * math.pi)
    cr.fill()
    cr.rectangle(width / 2 - size * 0.05, height * 0.43, size * 0.1, size * 0.33)
    cr.fill()


def info_button(title, answers, questions=None):
    """An i that opens a bubble: what it is, when you need it, what happens if you skip it (N_ texts)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    for side in ("top", "bottom", "start", "end"):
        getattr(box, f"set_margin_{side}")(10)
    head = Gtk.Label(xalign=0)
    head.set_markup(f"<b><big>{GLib.markup_escape_text(title)}</big></b>")
    box.append(head)
    questions = questions or (_("What is it?"), _("When do you need it?"), _("And if you skip it?"))
    for question, answer in zip(questions, (_(answer) for answer in answers)):
        label = Gtk.Label(xalign=0, wrap=True, max_width_chars=42, width_chars=42)
        label.set_markup(f"<b>{GLib.markup_escape_text(question)}</b>\n{GLib.markup_escape_text(answer)}")
        box.append(label)
    area = Gtk.DrawingArea(content_width=16, content_height=16, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
    area.set_draw_func(_draw)
    button = Gtk.MenuButton(child=area, popover=Gtk.Popover(child=box), valign=Gtk.Align.CENTER, has_frame=False,
                            tooltip_text=_("What is this?"))
    button.add_css_class("gtt-info")
    button.update_property([Gtk.AccessibleProperty.LABEL], [_("What is this?")])
    return button

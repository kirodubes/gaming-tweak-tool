"""A spinner that draws itself: some themes' own (Mint-Y on Cinnamon) can hardly be seen.

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium.
"""

import math

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

TURN = 1_000_000


def to_window(function, *args):
    """Call function in the GTK thread, soon; for results that come from a worker thread."""
    # Not idle_add's own priority: drawing goes before it, so with a spinner turning on a busy computer the Steam
    # page showed 3 of 100 lines in 12 seconds (picard, 2026-12-26)
    GLib.idle_add(function, *args, priority=GLib.PRIORITY_DEFAULT)


class Spinner(Gtk.DrawingArea):
    """A turning arc in the text colour; hidden when it rests, so the text beside it does not shift."""

    def __init__(self, size=18):
        super().__init__(content_width=size, content_height=size, valign=Gtk.Align.CENTER, visible=False)
        self._tick = 0
        self.set_draw_func(self._draw)

    def set_spinning(self, on):
        """Show and turn, or stop and hide."""
        self.set_visible(on)
        if on and not self._tick:
            self._tick = self.add_tick_callback(self._on_tick)
        elif not on and self._tick:
            self.remove_tick_callback(self._tick)
            self._tick = 0

    def _on_tick(self, _widget, _clock):
        self.queue_draw()
        return True

    def _draw(self, _area, cr, width, height):
        clock = self.get_frame_clock()
        start = 2 * math.pi * ((clock.get_frame_time() if clock else 0) % TURN) / TURN
        color = self.get_color()
        radius = min(width, height) / 2 - 1.5
        cr.set_line_width(2.5)
        cr.set_source_rgba(color.red, color.green, color.blue, 0.2)
        cr.arc(width / 2, height / 2, radius, 0, 2 * math.pi)
        cr.stroke()
        cr.set_source_rgba(color.red, color.green, color.blue, 1)
        cr.arc(width / 2, height / 2, radius, start, start + 0.6 * math.pi)
        cr.stroke()

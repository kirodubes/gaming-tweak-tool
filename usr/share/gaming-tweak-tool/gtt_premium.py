"""Greyed pages that show what Gaming Tweak Tool Premium adds: words and a picture, never Premium code."""

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

import gtt_header
from gtt_i18n import _

PREMIUM_NAME = "Gaming Tweak Tool Premium"
PREMIUM_URL = "https://ko-fi.com/s/e7acaa7bfb"
# A screenshot of each Premium page (Premium's page id), PNG at 1:1 so the text stays sharp; made by Premium's
# tests/premium-shots.sh. Pictures only, no Premium code.
PREMIUM_PICTURES = Path(__file__).resolve().parent / "previews" / "premium"


def premium_picture(name):
    """The screenshot of Premium's page name (a click opens Ko-fi), or None when there is none."""
    path = PREMIUM_PICTURES / f"{name}.png"
    if not path.is_file():
        return None
    texture = Gdk.Texture.new_from_filename(str(path))
    picture = Gtk.Picture.new_for_paintable(texture)
    # 1:1, never stretched: GTK scales a picture up to the room it gets, which blurs it
    picture.set_content_fit(Gtk.ContentFit.SCALE_DOWN)
    picture.set_can_shrink(False)
    picture.set_size_request(texture.get_width(), texture.get_height())
    # People click the buttons in the picture; a click that does nothing frustrates, so the picture links to Ko-fi
    badge = Gtk.Label(label=_("Premium"), halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=8, margin_end=8)
    badge.add_css_class("premium-badge")
    overlay = Gtk.Overlay(child=picture)
    overlay.add_overlay(badge)
    overlay.set_cursor_from_name("pointer")
    overlay.set_tooltip_text(_("A picture of {app}. Click to get it on Ko-fi.").format(app=PREMIUM_NAME))
    click = Gtk.GestureClick()
    click.connect("released", lambda *_args: gtt_header._open_url(overlay, PREMIUM_URL))
    overlay.add_controller(click)
    # a frame and a caption: without them the picture's own sidebar looks like part of this window
    frame = Gtk.Frame(child=overlay, halign=Gtk.Align.START, valign=Gtk.Align.START, hexpand=False, vexpand=False)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    caption = Gtk.Label(label=_("This page in {app}:").format(app=PREMIUM_NAME), xalign=0)
    caption.add_css_class("dim-label")
    box.append(caption)
    box.append(frame)
    return box


class PremiumFeaturePage(Gtk.Box):
    """A Premium page described in words, greyed out, with its picture and the Ko-fi button; reads nothing."""

    def __init__(self, page_id, points):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        items = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, sensitive=False)
        for point in points:
            items.append(Gtk.Label(label="•  " + point, xalign=0, wrap=True, max_width_chars=90))
        self.append(items)
        shot = premium_picture(page_id)
        if shot:
            self.append(shot)
        note = Gtk.Label(xalign=0, wrap=True, max_width_chars=90)
        note.set_markup("<b>" + GLib.markup_escape_text(_("This page works in {app}.").format(app=PREMIUM_NAME))
                        + "</b> " + GLib.markup_escape_text(_("This free tool only shows what it adds.")))
        self.append(note)
        get = Gtk.Button(label=_("Get Premium on Ko-fi"), halign=Gtk.Align.START)
        get.add_css_class("support-button")
        get.connect("clicked", lambda widget: gtt_header._open_url(widget, PREMIUM_URL))
        self.append(get)


def feature_points():
    """{Premium page id: the points that describe it}, in Premium's sidebar order."""
    return {
        "tools": [
            _("Lutris, Heroic, Bottles and ProtonPlus, each with its own Install button."),
            _("MangoHud, gamescope and GOverlay, plus the Proton-GE and Proton CachyOS builds."),
            _("Drivers for Xbox controllers and rules that let games see many more controllers."),
            _("Remove anything again with one click."),
        ],
        "launch": [
            _("Pick a Steam game and tick GameMode, MangoHud, gamescope or prime-run."),
            _("The app writes the Launch options line for you: copy it into Steam."),
            _("Your choices are kept for each game."),
        ],
        "mangohud": [
            _("Off, Minimal or Full: one click changes what MangoHud shows over your games."),
            _("Your own MangoHud file is saved first, and Revert brings it back."),
        ],
        "pads": [
            _("Every controller your system finds, with its buttons and sticks shown live."),
            _("Plug a controller in or pair it over Bluetooth: it shows up by itself."),
        ],
        "tweaks": [
            _("Turn off the split-lock slowdown that hurts some games, with Revert."),
            _("A bigger shader cache for fewer stutters."),
            _("Switch the power profile between Balanced and Performance."),
        ],
        "bench": [
            _("Start a benchmark game from your Steam library with one click."),
            _("Keep your scores with a date and a note, next to scores from our own test PCs."),
        ],
        "status": [
            _("The versions of the app and Steam, your graphics card and drivers at a glance."),
            _("Where every setting lives, with a button that opens its folder."),
        ],
    }

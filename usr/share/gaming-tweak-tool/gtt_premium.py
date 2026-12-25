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


SLIDE_SECONDS = 5


def picture_files(name):
    """Premium's pictures of one page: name.png, or a series name-1.png, name-2.png, ... in order."""
    single = PREMIUM_PICTURES / f"{name}.png"
    if single.is_file():
        return [single]
    series = [p for p in PREMIUM_PICTURES.glob(f"{name}-*.png") if p.stem.rsplit("-", 1)[1].isdigit()]
    return sorted(series, key=lambda p: int(p.stem.rsplit("-", 1)[1]))


def _picture(path):
    """One screenshot at 1:1 with the Premium badge; a click opens Ko-fi."""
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
    return overlay


class PictureSlider(Gtk.Box):
    """Several screenshots of one long Premium page: they slide on by themselves, with arrows and dots."""

    def __init__(self, paths):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=400)
        for n, path in enumerate(paths):
            self._stack.add_named(_picture(path), str(n))
        self._count, self._index = len(paths), 0
        self.append(self._stack)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.CENTER)
        back = Gtk.Button(label="\u2039", tooltip_text=_("Previous picture"))
        back.connect("clicked", lambda _w: self._go(self._index - 1))
        bar.append(back)
        self._dots = []
        for n in range(self._count):
            dot = Gtk.Button(label="\u25cf")
            dot.add_css_class("flat")
            dot.add_css_class("gtt-slider-dot")
            dot.connect("clicked", lambda _w, i=n: self._go(i))
            self._dots.append(dot)
            bar.append(dot)
        forward = Gtk.Button(label="\u203a", tooltip_text=_("Next picture"))
        forward.connect("clicked", lambda _w: self._go(self._index + 1))
        bar.append(forward)
        self.append(bar)
        self._go(0)
        # a click on an arrow or dot restarts the count, so the picture someone picked stays a while
        self._timer = None
        self.connect("map", lambda _w: self._start_timer())
        self.connect("unmap", lambda _w: self._stop_timer())

    def _go(self, index):
        self._index = index % self._count
        self._stack.set_visible_child_name(str(self._index))
        for n, dot in enumerate(self._dots):
            if n == self._index:
                dot.add_css_class("gtt-slider-dot-on")
            else:
                dot.remove_css_class("gtt-slider-dot-on")
        if getattr(self, "_timer", None):
            self._start_timer()

    def _start_timer(self):
        self._stop_timer()
        self._timer = GLib.timeout_add_seconds(SLIDE_SECONDS, self._next)

    def _stop_timer(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = None

    def _next(self):
        self._timer = None
        self._go(self._index + 1)
        self._start_timer()
        return False


def premium_picture(name):
    """The screenshot(s) of Premium's page name, framed with a caption (a slider for a series), or None."""
    paths = picture_files(name)
    if not paths:
        return None
    shown = _picture(paths[0]) if len(paths) == 1 else PictureSlider(paths)
    # a frame and a caption: without them the picture's own sidebar looks like part of this window
    frame = Gtk.Frame(child=shown, halign=Gtk.Align.START, valign=Gtk.Align.START, hexpand=False, vexpand=False)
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
        "keyboard": [
            _("One click switches your keyboard to QWERTY, and one click brings your own layout back. No password."),
            _("Or let it switch by itself: QWERTY when a game opens, your own layout when you close it."),
            _("Tick the games that should keep your own layout."),
            _("Works on X11 desktops, and with Wayland on Cinnamon, Hyprland, niri and Wayfire."),
        ],
        "monitor": [
            _("Ring gauges for the processor, graphics card, memory, video memory and both temperatures, live."),
            _("A bar per processor core and a chart of the last two minutes."),
            _("Full screen with one click, or by itself on your second screen when a game starts."),
            _("Eleven looks: rings, big numbers, a car dashboard, a terminal, a starship, neon and more."),
            _("Fifteen colour palettes, dark and light, or the colours of your own desktop theme."),
            _("A small window to keep beside your game or your work."),
            _("Give each ring its own colour and drag the tiles into the order you like."),
        ],
        "record": [
            _("Something great happened? Press a key, and the last 15, 30 or 60 seconds are saved as a clip."),
            _("Record a whole game with another key, or with a button in the full-screen Monitor."),
            _("Your graphics card does most of the work, so most games stay fast."),
            _("With the sound of the game, with your microphone too, or without sound."),
            _("Every clip gets the name of your game and goes to the folder you choose."),
        ],
        "modes": [
            _("Maximum performance, Balanced or Quiet: one click sets the whole computer."),
            _("Start a mode with every game: your own setting comes back when you close it."),
            _("See what each mode changes on your computer, and what your computer does not have."),
            _("Revert All puts back everything the app changed."),
        ],
        "saves": [
            _("Back up the saves of your games with one click: Steam, Proton, Heroic, Lutris and native games."),
            _("Keep the last five versions of each save and go back to any of them."),
            _("Your current save is copied before every restore, so you can go back to it."),
            _("Let it back up by itself every time you close a game."),
        ],
        "help": [
            _("Links for every game you installed: a walkthrough, videos, player guides and fixes."),
            _("Look up any other game by its name."),
            _("See how well a Steam game runs on Linux before you download it."),
        ],
        "tweaks": [
            _("Turn off the split-lock slowdown that hurts some games, with Revert."),
            _("A bigger shader cache for fewer stutters."),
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

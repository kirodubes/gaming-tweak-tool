"""Save a picture of the free app's own pages, with staged data; run by free-shots.sh.

Usage: free_shots.py <output folder>. Needs an X display (Xvfb). The pictures are public, so nothing of the
computer that takes them may show: packages, graphics card and Steam are staged.
"""

import subprocess
import sys
import threading
import time
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "usr/share/gaming-tweak-tool"
sys.path.insert(0, str(APP))

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import gtt_games  # noqa: E402
import gtt_header  # noqa: E402
import gtt_shell  # noqa: E402
import gtt_status  # noqa: E402

# wide enough for two cards next to each other in every category
WIDTH, HEIGHT = 1250, 600
TITLEBAR = 45
INSTALLED = {"steam", "gamemode", "lib32-gamemode", "supertuxkart", "0ad", "openttd", "xonotic", "supertux"}


def stage():
    """A gaming PC with everything ready and a few games installed."""
    gtt_status.installed_packages = lambda: dict.fromkeys(INSTALLED, "1.0-1")
    gtt_status.check = lambda: gtt_status.Status(
        multilib=True, steam=True, gpus=[("nvidia", "NVIDIA GeForce RTX 2060")],
        drivers=["nvidia-open", "nvidia-utils", "lib32-nvidia-utils", "vulkan-icd-loader"],
        lib32_vulkan_driver=True, gamemode=True, lib32_gamemode=True, gamemode_service=True)
    gtt_header._steam_version = lambda: "Steam 1.0.0.85"
    gtt_games.repo_packages = set
    gtt_games.chaotic_enabled = lambda _text: True
    gtt_games.steam_state = lambda: (True, set())
    gtt_games.pamac_available = lambda: True


def widgets(top):
    """Every widget under top, top included."""
    todo = [top]
    while todo:
        widget = todo.pop()
        yield widget
        child = widget.get_first_child()
        while child:
            todo.append(child)
            child = child.get_next_sibling()


def on_main(function):
    """Run a function in GTK's own thread and give back its answer."""
    done, answer = threading.Event(), []

    def call():
        try:
            answer.append(function())
        finally:
            done.set()

    GLib.idle_add(call)
    done.wait(30)
    return answer[0]


def page_scroller(window):
    """The scrolled window of the page that shows."""
    stack = next(w for w in widgets(window) if isinstance(w, Gtk.Stack) and w.get_hexpand())
    return stack.get_visible_child()


def fit(window):
    """Let the page ask for its whole height: GTK stops a plain resize at about 1000 pixels."""
    scroller = page_scroller(window)
    scroller.set_size_request(-1, int(scroller.get_vadjustment().get_upper()))


def unfit(window):
    """Back to the small window, to measure the next page."""
    page_scroller(window).set_size_request(-1, -1)
    window.set_default_size(WIDTH, HEIGHT)


def shoot(window, target):
    """Fit the window to its page and save it without the title bar."""
    time.sleep(1.5)
    on_main(lambda: unfit(window))
    time.sleep(1)
    on_main(lambda: fit(window))
    time.sleep(1.5)
    height = on_main(window.get_height) - TITLEBAR
    # no dates in the file: a picture that did not change stays the same file for git
    subprocess.run(["import", "-window", "root", "-crop", f"{WIDTH}x{height}+0+{TITLEBAR}", "+repage", "-strip",
                    "-define", "png:exclude-chunks=date,time", str(target)], check=True)
    colours = subprocess.run(["identify", "-format", "%k", str(target)], capture_output=True, text=True, check=True)
    adjustment = on_main(lambda: page_scroller(window).get_vadjustment())
    if adjustment.get_upper() > adjustment.get_page_size():
        raise RuntimeError(f"{target.name} is cut off")
    if int(colours.stdout) < 50:
        raise RuntimeError(f"nothing drawn for {target.name}")


def take_all(window, out):
    """The Steam page, then the Games page once per category."""
    subprocess.run(["xdotool", "mousemove", "1349", "1"], check=False)
    time.sleep(3)
    shoot(window, out / "steam.png")
    row = next(w for w in widgets(window) if getattr(w, "page_id", "") == "games")
    on_main(lambda: row.get_parent().select_row(row))
    time.sleep(3)
    for key, _heading in gtt_games.CATEGORIES:
        chip = next(w for w in widgets(window) if w.has_css_class(f"gtt-chip-{key}"))
        on_main(lambda chip=chip: chip.set_active(True))
        shoot(window, out / f"games-{key}.png")


def main():
    """Open the window on the virtual screen and take the pictures."""
    out = Path(sys.argv[1])
    stage()
    failed = []

    def run(window):
        try:
            take_all(window, out)
        except Exception as error:
            failed.append(error)
        GLib.idle_add(app.quit)

    def activate(application):
        css = Gtk.CssProvider()
        css.load_from_path(str(APP / "gtt.css"))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css,
                                                  Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        window = Gtk.ApplicationWindow(application=application, title="Gaming Tweak Tool",
                                       default_width=WIDTH, default_height=HEIGHT)
        window.set_titlebar(Gtk.HeaderBar())
        gtt_shell.build(window)
        window.present()
        threading.Thread(target=run, args=(window,), daemon=True).start()

    app = Gtk.Application(application_id="be.kiroproject.gtt.shots")
    app.connect("activate", activate)
    app.run([])
    if failed:
        sys.exit(f"no picture: {failed[0]}")


if __name__ == "__main__":
    main()

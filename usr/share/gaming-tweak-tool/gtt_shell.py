"""The window body: the shared top row, a search field above the page sidebar, and the pages.

Same layout as Gaming Tweak Tool Premium: the Steam page works, the Premium pages show what Premium adds.
"""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

import gtt_games
import gtt_games_page
import gtt_gui
import gtt_header
import gtt_premium
import gtt_repos
from gtt_i18n import _

SIDEBAR_WIDTH = 190
# Page id the window opens on (--page <id>, for screenshots); the first page when unset or unknown
START_PAGE = None


def _pages():
    """(id, title, subtitle, English search words, content) in Premium's sidebar order."""
    points = gtt_premium.feature_points()

    def premium(page_id):
        return lambda: gtt_premium.PremiumFeaturePage(page_id, points[page_id])

    return [
        ("steam", _("Steam"), _("Get Steam working: 32-bit repository, matching drivers, GameMode."),
         "steam multilib lib32 gamemode driver nvidia amd intel", lambda: gtt_gui.SteamPage()),
        ("games", _("Games"), _("Games for Linux, ready to install and play."),
         "games play install strategy racing shooter rpg puzzle emulator retro " + gtt_games.all_search_words(),
         lambda: gtt_games_page.GamesPage(
             get_premium=lambda widget: gtt_header._open_url(widget, gtt_premium.PREMIUM_URL))),
        ("tools", _("Launchers & tools"), _("Install or remove the launchers and tools gamers use."),
         "lutris heroic bottles minigalaxy itch prism launcher minecraft discord protonplus protonup proton "
         "mangohud gamescope goverlay lact retroarch ppsspp moonlight chiaki playstation controllers xbox install "
         "remove epic gog premium",
         premium("tools")),
        ("launch", _("Launch options"), _("Build the Launch options line for one of your Steam games."),
         "gamemoderun mangohud prime-run gamescope steam game command fps nvidia laptop premium", premium("launch")),
        ("mangohud", _("MangoHud"), _("Pick how much MangoHud shows over your games."),
         "mangohud overlay fps frametime temperature preset hud premium", premium("mangohud")),
        ("pads", _("Controllers"), _("See which controllers this system finds and test their buttons and sticks."),
         "controller gamepad joystick pad xbox playstation dualsense dualshock switch bluetooth test buttons premium",
         premium("pads")),
        ("keyboard", _("Keyboard"), _("Switch to QWERTY for your games, and back to your own keys after them."),
         "keyboard keys layout azerty qwerty qwertz bepo wasd zqsd language belgian french german switch premium",
         premium("keyboard")),
        ("monitor", _("Monitor"), _("Processor, graphics card, memory and temperatures, live while you play."),
         "monitor cpu gpu temperature load usage memory ram vram graph chart fps full screen second screen premium",
         premium("monitor")),
        ("record", _("Record"), _("Save the great moments of your games as a clip, or record a whole game."),
         "record recording clip clips replay video capture screen obs last seconds shadowplay key premium",
         premium("record")),
        ("modes", _("Game mode"), _("Set the whole computer for playing, by hand or with every game, and undo it all."),
         "game mode gamemode performance balanced quiet power profile governor energy epp revert all undo silent "
         "battery laptop premium", premium("modes")),
        ("saves", _("Save games"), _("Copy the saves of your games to a safe place, and put them back."),
         "save saves savegame backup restore ludusavi proton prefix wine cloud copy progress premium",
         premium("saves")),
        ("help", _("Walkthroughs"), _("Stuck in a game, or it does not run well? Open the right page on the web."),
         "help stuck walkthrough guide solution hint tips video youtube steam protondb pcgamingwiki fix crash premium",
         premium("help")),
        ("tweaks", _("Tweaks"), _("Optional tweaks for smoother games. Switch them on and off as you like."),
         "split lock sysctl shader cache mesa nvidia stutter premium",
         premium("tweaks")),
        ("bench", _("Benchmarks"), _("Run a benchmark game from your Steam library and keep your scores."),
         "benchmark score fps resident evil tomb raider results premium", premium("bench")),
        ("status", _("Status"), _("What is installed, and where this app keeps its settings."),
         "version settings files folders open paths premium", premium("status")),
    ]


def _margins(box, size=18):
    for side in ("top", "bottom", "start", "end"):
        getattr(box, f"set_margin_{side}")(size)


def page_frame(title, subtitle, content):
    """A page: title as a heading, one muted line, then the controls (scrolls when long)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    _margins(box)
    heading = Gtk.Label(label=title, xalign=0)
    heading.add_css_class("gtt-page-title")
    muted = Gtk.Label(label=subtitle, xalign=0, wrap=True)
    muted.add_css_class("dim-label")
    box.append(heading)
    box.append(muted)
    box.append(content)
    scroller = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    scroller.set_child(box)
    return scroller



def build(window):
    """Put the top row, the search field, the sidebar and the page stack into the main window."""
    gtt_repos.warm()
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    root.append(gtt_header.build_header(window))
    body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True)
    root.append(body)

    side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    side.set_size_request(SIDEBAR_WIDTH, -1)
    side.set_margin_top(8)
    side.set_margin_start(8)
    side.set_margin_end(8)
    side.set_margin_bottom(8)
    search = Gtk.SearchEntry(placeholder_text=_("Search"))
    side.append(search)
    listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
    listbox.add_css_class("navigation-sidebar")
    side.append(Gtk.ScrolledWindow(vexpand=True, child=listbox, hscrollbar_policy=Gtk.PolicyType.NEVER))
    body.append(side)
    body.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

    stack = Gtk.Stack(hexpand=True, vexpand=True)
    body.append(stack)
    haystack = {}
    built = {}

    def show(page_id):
        # Pages are built when first opened: the Launch and Status pages read the system
        if page_id not in built:
            content = makers[page_id]()
            built[page_id] = content
            stack.add_named(page_frame(titles[page_id], subtitles[page_id], content), page_id)
            # a page opened during a search starts filtered too
            if hasattr(content, "filter_cards"):
                content.filter_cards(search.get_text())
        stack.set_visible_child_name(page_id)

    titles, subtitles, makers, rows = {}, {}, {}, []
    for page_id, title, subtitle, words, maker in _pages():
        titles[page_id], subtitles[page_id], makers[page_id] = title, subtitle, maker
        row = Gtk.ListBoxRow()
        row.page_id = page_id
        label = Gtk.Label(label=title, xalign=0)
        label.set_margin_top(6)
        label.set_margin_bottom(6)
        label.set_margin_start(6)
        row.set_child(label)
        listbox.append(row)
        rows.append(row)
        haystack[row] = f"{title} {subtitle} {words}".lower()

    listbox.set_filter_func(lambda row: search.get_text().strip().lower() in haystack[row])
    def on_search_changed(_entry):
        _on_search(listbox, search, rows, haystack)
        # the search also filters the cards of the Games and Launchers & tools pages
        for content in built.values():
            if hasattr(content, "filter_cards"):
                content.filter_cards(search.get_text())

    search.connect("search-changed", on_search_changed)
    listbox.connect("row-selected", lambda _box, row: show(row.page_id) if row else None)

    controller = Gtk.ShortcutController()
    controller.set_scope(Gtk.ShortcutScope.GLOBAL)
    controller.add_shortcut(Gtk.Shortcut(
        trigger=Gtk.ShortcutTrigger.parse_string("<Control>f"),
        action=Gtk.CallbackAction.new(lambda *_args: search.grab_focus() or True),
    ))
    window.add_controller(controller)

    listbox.select_row(next((r for r in rows if r.page_id == START_PAGE), rows[0]))
    window.set_child(root)


def _on_search(listbox, search, rows, haystack):
    listbox.invalidate_filter()
    selected = listbox.get_selected_row()
    query = search.get_text().strip().lower()
    if selected is None or query not in haystack[selected]:
        first = next((r for r in rows if query in haystack[r]), None)
        if first is not None:
            listbox.select_row(first)


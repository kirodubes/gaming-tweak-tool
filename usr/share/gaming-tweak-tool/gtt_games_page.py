"""Games page: games for Linux as colourful cards by category, installed with one click.

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium (the Games page is free).
"""

import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_explain
import gtt_gamemode
import gtt_games
import gtt_gui
import gtt_shareware
import gtt_status
from gtt_cards import RunPanel, ask_chaotic, badge, card_grid, card_icon, muted, section_heading
from gtt_config import load_prefs, update_prefs
from gtt_i18n import _
from gtt_info import info_button
from gtt_spinner import to_window

# the saved answer: True, False, or missing as long as the user was never asked
GAMEMODE_PREF = "games_gamemode"
STEAM_SECONDS = 10
# the first start of Steam downloads its own update first
STEAM_FIRST_SECONDS = 600


class GamesPage(Gtk.Box):
    """Category chips on top, then the games of the chosen category as cards with Install, Play and Remove."""

    def __init__(self, gamemode_note="", get_premium=None):
        """get_premium (free app only) opens the Premium page of a widget; without it the Premium games just work."""
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self._gamemode_note = gamemode_note
        self._get_premium = get_premium
        self._steam_seen = None
        self._window = None
        self._gamemode = False
        self._filling = False
        # the game that waits for GameMode to be installed
        self._waiting = None
        self._choice = gtt_games.ALL
        self._query = ""
        self._states = []
        self._buttons = []
        # card key -> the box in which its activity line comes
        self._places = {}
        self.append(self._chips())
        self.append(self._pamac_row())
        self.append(self._gamemode_row())
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.append(self._list)
        self._panel = RunPanel(self.refresh)
        self.append(self._panel)
        self.connect("map", self._on_map)
        self.refresh()

    def _chips(self):
        box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=9, column_spacing=6,
                          row_spacing=6)
        first = None
        chips = ((gtt_games.ALL, _("All games")), (gtt_games.INSTALLED, _("Installed games")),
                 *((k, _(h)) for k, h in gtt_games.CATEGORIES))
        for key, label in chips:
            chip = Gtk.ToggleButton(label=label, active=key == gtt_games.ALL)
            chip.add_css_class("gtt-chip")
            chip.add_css_class(f"gtt-chip-{key}")
            if first is None:
                first = chip
            else:
                chip.set_group(first)
            chip.connect("toggled", self._on_chip, key)
            box.append(chip)
        return box

    def _pamac_row(self):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        text = muted(_("These are games we picked from Arch's repositories, chaotic-aur and Steam. Many more are "
                       "a search away."))
        text.set_hexpand(True)
        row.append(text)
        if gtt_games.pamac_available():
            more = Gtk.Button(label=_("More games in pamac"), valign=Gtk.Align.CENTER)
            more.connect("clicked", lambda _w: gtt_games.open_pamac(search="game"))
            row.append(more)
        return row

    def _gamemode_row(self):
        self._gamemode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self._gamemode_box.append(Gtk.Label(label=_("Start the games on this page with GameMode"), xalign=0, wrap=True))
        self._gamemode_box.append(info_button("GameMode", gtt_explain.GAMEMODE))
        self._gamemode_switch = Gtk.Switch(valign=Gtk.Align.CENTER, halign=Gtk.Align.END, hexpand=True)
        self._gamemode_switch.connect("notify::active", self._on_gamemode)
        self._gamemode_box.append(self._gamemode_switch)
        return self._gamemode_box

    def _on_gamemode(self, switch, _pspec):
        if self._filling:
            return
        if switch.get_active() and not self._gamemode:
            self._ask_gamemode(None)
        else:
            update_prefs({GAMEMODE_PREF: switch.get_active()})

    def _show_gamemode(self):
        self._filling = True
        self._gamemode_switch.set_active(self._gamemode and bool(load_prefs().get(GAMEMODE_PREF)))
        self._filling = False

    def _play(self, game):
        """Start a game; ask about GameMode the first time, and again when the user wants it but it is gone."""
        wanted = load_prefs().get(GAMEMODE_PREF)
        if game.steam_id or wanted is False or (wanted and self._gamemode):
            gtt_games.play(game, wanted)
        else:
            self._ask_gamemode(game)

    def _ask_gamemode(self, game):
        """Explain GameMode, remember yes or no, install it when it is missing, then start the game (if any)."""
        parts = [_("GameMode is a small free program that puts your computer at full speed while you play, and puts "
                   "everything back when you quit. You can change this later with the switch on this page."),
                 self._gamemode_note]
        if not self._gamemode:
            parts.append(_("GameMode is not installed yet. If you choose Yes, your system is updated and GameMode is "
                           "installed first."))
        dialog = Gtk.AlertDialog(message=_("Start games with GameMode?"), detail="\n\n".join(p for p in parts if p),
                                 buttons=[_("No"), _("Yes")], cancel_button=-1, default_button=1)

        def done(dlg, result):
            try:
                answer = dlg.choose_finish(result) == 1
            except GLib.Error:
                # closed without an answer: start nothing, ask again next time
                self._show_gamemode()
                return
            update_prefs({GAMEMODE_PREF: answer})
            self._show_gamemode()
            if answer and not self._gamemode:
                self._install_gamemode(game)
            elif game:
                gtt_games.play(game, answer)

        dialog.choose(self.get_root(), None, done)

    def _install_gamemode(self, game):
        self._waiting = game

        def plan():
            to_window(self._start, gtt_gamemode.install_plan(gtt_status.check()), game.key if game else None)

        threading.Thread(target=plan, daemon=True).start()

    def _on_chip(self, chip, key):
        if chip.get_active():
            self._choice = key
            self._show(self._states)

    def filter_cards(self, query):
        """Show only the cards whose text has the query (the sidebar search), across every category."""
        self._query = query.strip().lower()
        self._show(self._states)

    def _on_map(self, _widget):
        if self._window is None:
            self._window = self.get_root()
            self._window.connect("notify::is-active", self._on_active)
        # Steam can come or go on the Steam page of this app, while this page is hidden
        self._look_again()

    def _on_active(self, window, _pspec):
        """Steam installs and removes in its own window: look again when the user comes back from there."""
        if window.is_active() and self.get_mapped():
            self._look_again()

    def _look_again(self):
        if self._steam_seen is not None and not self._panel.busy:
            threading.Thread(target=self._look_at_steam, daemon=True).start()

    def _look_at_steam(self):
        # only when something changed: new cards put the page back at its top
        if gtt_games.steam_state() != self._steam_seen:
            to_window(self.refresh)

    def refresh(self):
        """Ask pacman off the GTK thread, then redraw the cards."""
        threading.Thread(target=self._collect, daemon=True).start()

    def _collect(self):
        installed = gtt_status.installed_packages()
        in_repo = gtt_games.repo_packages(gtt_games.all_packages())
        try:
            chaotic = gtt_games.chaotic_enabled(gtt_status.PACMAN_CONF.read_text())
        except OSError:
            chaotic = False
        self._steam_seen = gtt_games.steam_state()
        states = [gtt_games.game_state(g, installed, in_repo, chaotic, self._steam_seen[1]) for g in gtt_games.GAMES]
        to_window(self._collected, states, "gamemode" in installed)

    def _collected(self, states, gamemode):
        self._gamemode = gamemode
        self._show_gamemode()
        self._show(states)
        # not installed after all (password refused, no network): the panel tells why, and nothing starts
        game, self._waiting = self._waiting, None
        if game and gamemode:
            gtt_games.play(game, True)
        return False

    def _show(self, states):
        self._states = states
        while child := self._list.get_first_child():
            self._list.remove(child)
        self._buttons = []
        self._places = {}
        for key, heading in gtt_games.CATEGORIES:
            cards = [s for s in states if s.game.category == key and gtt_games.is_shown(s, self._choice, self._query)]
            if not cards:
                continue
            self._list.append(section_heading(_(heading)))
            grid = card_grid()
            for state in cards:
                grid.append(self._card(state))
            self._list.append(grid)
        # states is empty until pacman has answered
        if states and not self._query and self._choice == gtt_games.INSTALLED and not self._list.get_first_child():
            self._list.append(muted(_("You have not installed any of the games on this page yet.")))
        return False

    def _card(self, state):
        game = state.game
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        box.add_css_class("gttp-card")
        if state.installed:
            box.add_css_class("gttp-card-installed")
        box.append(card_icon(game.key))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
        head = Gtk.Label(xalign=0, wrap=True)
        head.set_markup(f"<b>{GLib.markup_escape_text(game.title)}</b>")
        text.append(head)
        description = muted(_(game.description))
        # a wrapping label asks for its whole line as width: capped, two cards fit side by side
        description.set_max_width_chars(34)
        text.append(description)
        if game.needs_files:
            text.append(self._files_row(game))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, margin_top=4)
        if game.premium and self._get_premium:
            for part in (box.get_first_child(), head, description):
                part.set_sensitive(False)
            text.append(badge(_("Premium"), "gttp-badge-premium"))
            get = Gtk.Button(label=_("Get Premium on Ko-fi"), halign=Gtk.Align.START)
            get.add_css_class("support-button")
            get.connect("clicked", self._get_premium)
            buttons.append(get)
        elif game.steam_id:
            self._steam_buttons(state, text, buttons)
        elif state.installed:
            free = gtt_games.free_games(game)
            if free:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, margin_top=4)
                for title, one in free:
                    # short: a wide row would put the cards of the whole page in one column
                    play = self._button(f"▶ {title}", lambda g=one: self._play(g), True)
                    play.set_tooltip_text(_("Play {title}").format(title=title))
                    row.append(play)
                text.append(row)
            else:
                buttons.append(self._button(_("Play"), lambda: self._play(game), True))
            buttons.append(self._button(_("Remove"), lambda: self._start(gtt_games.remove_plan(game), game.key)))
            if game.free_files and gtt_shareware.missing():
                # installed outside this app, or the download did not work
                text.append(self._button(_("Get the free games"),
                                         lambda: self._start(gtt_games.free_files_plan(), game.key)))
        elif state.in_repos:
            buttons.append(self._button(_("Install"), lambda: self._start(gtt_games.install_plan(game), game.key), True))
        elif state.needs == gtt_games.CHAOTIC:
            text.append(badge(_("In the chaotic-aur repository"), "gttp-badge-chaotic", gtt_explain.CHAOTIC))
            turn_on = self._button(_("Turn on chaotic-aur"), None, True)
            turn_on.connect("clicked", lambda w: ask_chaotic(w, lambda: self._start(gtt_games.chaotic_plan(), game.key)))
            buttons.append(turn_on)
        else:
            text.append(badge(_("In the AUR"), "gttp-badge-aur", gtt_explain.AUR))
            if gtt_games.pamac_available():
                buttons.append(self._button(_("Open in pamac"), lambda: gtt_games.open_pamac(package=game.package)))
            else:
                text.append(muted(_("Install pamac or another AUR helper to build it.")))
        text.append(buttons)
        self._places[game.key] = buttons
        line = self._panel.line_for(game.key)
        if line:
            buttons.append(line)
        box.append(text)
        return box

    def _steam_buttons(self, state, text, buttons):
        """The buttons of a game that Steam installs, starts and removes."""
        game = state.game
        text.append(badge(_("On Steam, free"), "gttp-badge-steam", gtt_explain.STEAM_GAME))
        if state.needs == gtt_games.STEAM:
            hint = muted(_("Set up Steam first, on the Steam page of this app."))
            hint.set_max_width_chars(34)
            text.append(hint)
        elif state.installed:
            buttons.append(self._steam_button(_("Play"), lambda: self._play(game), True))
            buttons.append(self._steam_button(_("Remove"), lambda: gtt_games.steam_ask("uninstall", game)))
        else:
            buttons.append(self._steam_button(_("Install with Steam"), lambda: gtt_games.steam_ask("install", game),
                                              True))

    def _steam_button(self, label, action, suggested=False):
        """A button that says that Steam is coming: its window can take a while."""
        button = self._button(label, None, suggested)

        waited = 0

        def back():
            nonlocal waited
            waited += STEAM_SECONDS
            running = gtt_gui._running_commands()
            if "steam" in running and "steamwebhelper" not in running and waited < STEAM_FIRST_SECONDS:
                return True
            button.set_label(label)
            button.set_sensitive(not self._panel.busy)
            return False

        def clicked(_widget):
            nonlocal waited
            waited = 0
            button.set_label(_("Steam is opening…"))
            button.set_sensitive(False)
            GLib.timeout_add_seconds(STEAM_SECONDS, back)
            action()

        button.connect("clicked", clicked)
        return button

    @staticmethod
    def _files_row(game):
        """The badge that a game needs files or brings free ones, with a button that tells where to get (more of) them."""
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        if game.free_files:
            row.append(badge(_("Comes with two free games"), "gttp-badge-steam"))
        else:
            row.append(badge(_("Needs files from the original game"), "gttp-badge-files"))
        hint = Gtk.Label(label=_(game.files_hint), wrap=True, max_width_chars=40, xalign=0)
        for side in ("top", "bottom", "start", "end"):
            getattr(hint, f"set_margin_{side}")(8)
        where = Gtk.MenuButton(label=_("How to add more?") if game.free_files else _("Where to get them?"),
                               popover=Gtk.Popover(child=hint))
        where.add_css_class("flat")
        where.add_css_class("gtt-where")
        row.append(where)
        return row

    def _button(self, label, action, suggested=False):
        button = Gtk.Button(label=label, halign=Gtk.Align.START)
        if suggested:
            button.add_css_class("suggested-action")
        if action:
            button.connect("clicked", lambda _w: action())
        # also when the cards are drawn again during a run, by a chip or the search
        button.set_sensitive(not self._panel.busy)
        self._buttons.append(button)
        return button

    def _start(self, plan, key=None):
        # One run at a time: refresh() draws the cards again when it is done
        for button in self._buttons:
            button.set_sensitive(False)
        self._panel.run(plan.steps, key)
        line = self._panel.line_for(key)
        if line and key in self._places:
            place = self._places[key]
            # what went wrong the last time makes room
            if place.get_last_child().has_css_class("gtt-activity"):
                place.remove(place.get_last_child())
            place.append(line)

"""Games page: native Linux games as colourful cards by category, installed with one click.

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium (the Games page is free).
"""

import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import gtt_games
import gtt_status
from gtt_cards import RunPanel, ask_chaotic, badge, card_grid, card_icon, muted, section_heading
from gtt_i18n import _

ALL = "all"


class GamesPage(Gtk.Box):
    """Category chips on top, then the games of the chosen category as cards with Install, Play and Remove."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self._category = ALL
        self._query = ""
        self._states = []
        self._buttons = []
        self.append(self._chips())
        self.append(self._pamac_row())
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.append(self._list)
        self._panel = RunPanel(self.refresh)
        self.append(self._panel)
        self.refresh()

    def _chips(self):
        box = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=9, column_spacing=6,
                          row_spacing=6)
        first = None
        for key, label in ((ALL, _("All games")), *((k, _(h)) for k, h in gtt_games.CATEGORIES)):
            chip = Gtk.ToggleButton(label=label, active=key == ALL)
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
        text = muted(_("These are games we picked from Arch's repositories and chaotic-aur. Many more are a search "
                       "away."))
        text.set_hexpand(True)
        row.append(text)
        if gtt_games.pamac_available():
            more = Gtk.Button(label=_("More games in pamac"), valign=Gtk.Align.CENTER)
            more.connect("clicked", lambda _w: gtt_games.open_pamac(search="game"))
            row.append(more)
        return row

    def _on_chip(self, chip, key):
        if chip.get_active():
            self._category = key
            self._show(self._states)

    def filter_cards(self, query):
        """Show only the cards whose text has the query (the sidebar search), across every category."""
        self._query = query.strip().lower()
        self._show(self._states)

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
        states = [gtt_games.game_state(g, installed, in_repo, chaotic) for g in gtt_games.GAMES]
        GLib.idle_add(self._show, states)

    def _show(self, states):
        self._states = states
        while child := self._list.get_first_child():
            self._list.remove(child)
        self._buttons = []
        for key, heading in gtt_games.CATEGORIES:
            # a search looks through every category; without one the chosen chip decides
            if not self._query and self._category not in (ALL, key):
                continue
            cards = [s for s in states if s.game.category == key
                     and (not self._query or self._query in gtt_games.search_text(s.game))]
            if not cards:
                continue
            self._list.append(section_heading(_(heading)))
            grid = card_grid()
            for state in cards:
                grid.append(self._card(state))
            self._list.append(grid)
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
        if state.installed:
            buttons.append(self._button(_("Play"), lambda: gtt_games.play(game), True))
            buttons.append(self._button(_("Remove"), lambda: self._start(gtt_games.remove_plan(game))))
        elif state.in_repos:
            buttons.append(self._button(_("Install"), lambda: self._start(gtt_games.install_plan(game)), True))
        elif state.needs == gtt_games.CHAOTIC:
            text.append(badge(_("In the chaotic-aur repository"), "gttp-badge-chaotic"))
            turn_on = self._button(_("Turn on chaotic-aur"), None, True)
            turn_on.connect("clicked", lambda w: ask_chaotic(w, lambda: self._start(gtt_games.chaotic_plan())))
            buttons.append(turn_on)
        else:
            text.append(badge(_("In the AUR"), "gttp-badge-aur"))
            if gtt_games.pamac_available():
                buttons.append(self._button(_("Open in pamac"), lambda: gtt_games.open_pamac(package=game.package)))
            else:
                text.append(muted(_("Install pamac or another AUR helper to build it.")))
        text.append(buttons)
        box.append(text)
        return box

    @staticmethod
    def _files_row(game):
        """The yellow badge, with a button that tells where to get the files."""
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.append(badge(_("Needs files from the original game"), "gttp-badge-files"))
        hint = Gtk.Label(label=_(game.files_hint), wrap=True, max_width_chars=40, xalign=0)
        for side in ("top", "bottom", "start", "end"):
            getattr(hint, f"set_margin_{side}")(8)
        where = Gtk.MenuButton(label=_("Where to get them?"), popover=Gtk.Popover(child=hint))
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
        self._buttons.append(button)
        return button

    def _start(self, plan):
        # One run at a time: refresh() draws the cards again when it is done
        for button in self._buttons:
            button.set_sensitive(False)
        self._panel.run(plan.steps)

"""Games page catalog: native Linux games from Arch's repos and chaotic-aur, by category."""

import os
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass

from gtt_i18n import N_, _
from gtt_steam import Plan, Step, _helper

CHAOTIC = "chaotic-aur"


@dataclass(frozen=True)
class Game:
    """One card: the package, its title, a one-line description and its category."""

    key: str
    title: str
    package: str
    category: str
    description: str
    # The game engine needs files from the original game (bought or free data), shown as a badge on the card
    needs_files: bool = False
    source: str = ""
    command: str = ""
    # Where to get those files, shown from the badge's "Where to get them?" button
    files_hint: str = ""
    # Extra English search words (the sidebar search finds cards by name, description, package and these)
    keywords: str = ""


# (category key, heading) in page order
CATEGORIES = (
    ("strategy", N_("Strategy")),
    ("racing", N_("Racing & sports")),
    ("shooters", N_("Shooters")),
    ("rpg", N_("Adventure & RPG")),
    ("puzzle", N_("Puzzle & casual")),
    ("building", N_("Building & simulation")),
    ("retro", N_("Retro & emulators")),
    ("engines", N_("Classic game engines")),
)

GAMES = (
    # ── Strategy ──
    Game("0ad", "0 A.D.", "0ad", "strategy", N_("Build an ancient civilization and lead it in real-time battles.")),
    Game(
        "wesnoth",
        "Battle for Wesnoth",
        "wesnoth",
        "strategy",
        N_("Command fantasy armies in turn-based tactical battles."),
    ),
    Game(
        "hedgewars", "Hedgewars", "hedgewars", "strategy", N_("Lead a team of hedgehogs in turn-based artillery duels.")
    ),
    Game(
        "megaglest",
        "MegaGlest",
        "megaglest",
        "strategy",
        N_("Gather resources and command armies in a 3D fantasy realm."),
    ),
    Game(
        "openra",
        "OpenRA",
        "openra",
        "strategy",
        N_("Play remade classic real-time strategy games."),
        command="openra-ra",
        keywords="command conquer red alert dune",
    ),
    Game(
        "vcmi",
        "VCMI",
        "vcmi",
        "strategy",
        N_("Play an open-source engine for Heroes of Might and Magic III."),
        needs_files=True,
        source=CHAOTIC,
        command="vcmilauncher",
        files_hint=N_(
            "Buy Heroes of Might and Magic III Complete on GOG; vcmibuilder copies the files from its installer."
        ),
        keywords="heroes might magic",
    ),
    Game(
        "warzone2100",
        "Warzone 2100",
        "warzone2100",
        "strategy",
        N_("Build a base and fight in a post-apocalyptic real-time war."),
    ),
    Game(
        "widelands",
        "Widelands",
        "widelands",
        "strategy",
        N_("Build up a settlement and its economy, in the style of Settlers."),
        keywords="settlers",
    ),
    # ── Racing & sports ──
    Game(
        "armagetronad",
        "Armagetron Advanced",
        "armagetronad",
        "racing",
        N_("Race light cycles and trap your rivals behind your trail."),
    ),
    Game(
        "supertuxkart",
        "SuperTuxKart",
        "supertuxkart",
        "racing",
        N_("Race karts and grab items on colorful tracks."),
        keywords="mario kart",
    ),
    # ── Shooters ──
    Game(
        "chromiumbsu",
        "Chromium B.S.U.",
        "chromium-bsu",
        "shooters",
        N_("Pilot a spaceship in a fast vertical shooter."),
    ),
    Game(
        "ddnet",
        "DDNet",
        "ddnet",
        "shooters",
        N_("Solve cooperative platform maps with hook and gun."),
        source=CHAOTIC,
        command="DDNet",
    ),
    Game(
        "teeworlds",
        "Teeworlds",
        "teeworlds",
        "shooters",
        N_("Fight in fast 2D multiplayer matches with a hook and guns."),
    ),
    Game(
        "xonotic",
        "Xonotic",
        "xonotic",
        "shooters",
        N_("Play a fast arena shooter with many game modes."),
        command="xonotic-glx",
        keywords="quake",
    ),
    # ── Adventure & RPG ──
    Game(
        "cataclysmdda",
        "Cataclysm: Dark Days Ahead",
        "cataclysm-dda",
        "rpg",
        N_("Survive in a post-apocalyptic world full of zombies."),
        command="cataclysm",
    ),
    Game(
        "crawl", "Dungeon Crawl Stone Soup", "crawl-tiles", "rpg", N_("Explore deep dungeons in a classic roguelike.")
    ),
    Game("endlesssky", "Endless Sky", "endless-sky", "rpg", N_("Fly a spaceship, trade and fight across a 2D galaxy.")),
    Game(
        "freedroidrpg",
        "FreedroidRPG",
        "freedroidrpg",
        "rpg",
        N_("Fight rogue robots in a sci-fi role-playing game."),
        command="freedroidRPG",
    ),
    Game("naev", "Naev", "naev", "rpg", N_("Explore space, trade and fight in a 2D space adventure.")),
    Game("nethack", "NetHack", "nethack", "rpg", N_("Descend through a dungeon in the classic text roguelike.")),
    Game("pioneer", "Pioneer", "pioneer", "rpg", N_("Fly and trade across a full galaxy in a space adventure.")),
    Game(
        "shatteredpixeldungeon",
        "Shattered Pixel Dungeon",
        "shattered-pixel-dungeon",
        "rpg",
        N_("Fight through a pixel-art roguelike dungeon."),
    ),
    # ── Puzzle & casual ──
    Game("cockatrice", "Cockatrice", "cockatrice", "puzzle", N_("Play trading card games online with friends.")),
    Game(
        "pingus",
        "Pingus",
        "pingus",
        "puzzle",
        N_("Guide penguins to safety in a Lemmings-like puzzle game."),
        keywords="lemmings",
    ),
    Game(
        "srb2",
        "Sonic Robo Blast 2",
        "srb2",
        "puzzle",
        N_("Run through 3D platform levels in a Sonic fan game."),
        source=CHAOTIC,
        keywords="sonic",
    ),
    Game(
        "supertux",
        "SuperTux",
        "supertux",
        "puzzle",
        N_("Jump and run through 2D levels in a classic platformer."),
        command="supertux2",
    ),
    # ── Building & simulation ──
    Game("dwarffortress", "Dwarf Fortress", "dwarffortress", "building", N_("Build and manage a dwarven fortress.")),
    Game(
        "lincityng", "Lincity-NG", "lincity-ng", "building", N_("Plan and grow a city while keeping its economy alive.")
    ),
    Game(
        "luanti",
        "Luanti",
        "luanti",
        "building",
        N_("Build and explore blocky worlds, with mods and servers."),
        keywords="minecraft voxel blocks minetest",
    ),
    Game(
        "openrct2",
        "OpenRCT2",
        "openrct2",
        "building",
        N_("Build and run a theme park, in an open RollerCoaster Tycoon 2."),
        needs_files=True,
        files_hint=N_("Buy RollerCoaster Tycoon 2 on GOG or Steam; OpenRCT2 asks for its folder the first time."),
        keywords="rollercoaster tycoon",
    ),
    Game(
        "openttd",
        "OpenTTD",
        "openttd",
        "building",
        N_("Run a transport company with trains, buses, ships and planes."),
        keywords="transport tycoon",
    ),
    # ── Retro & emulators ──
    Game(
        "desmume",
        "DeSmuME",
        "desmume",
        "retro",
        N_("Play Nintendo DS games from your own ROMs."),
        needs_files=True,
        files_hint=N_("Make copies of your own Nintendo DS cartridges."),
        keywords="nintendo ds",
    ),
    Game(
        "dolphin",
        "Dolphin",
        "dolphin-emu",
        "retro",
        N_("Play GameCube and Wii games from your own discs."),
        needs_files=True,
        files_hint=N_("Make copies of your own GameCube and Wii discs."),
        keywords="gamecube wii nintendo",
    ),
    Game(
        "dosbox",
        "DOSBox",
        "dosbox",
        "retro",
        N_("Run classic DOS games and programs."),
        needs_files=True,
        files_hint=N_("Use DOS games you own, for example from GOG; many old games are free as shareware."),
    ),
    Game(
        "dosboxstaging",
        "DOSBox Staging",
        "dosbox-staging",
        "retro",
        N_("Run classic DOS games with a modern DOSBox."),
        needs_files=True,
        source=CHAOTIC,
        command="dosbox",
        files_hint=N_("Use DOS games you own, for example from GOG; many old games are free as shareware."),
    ),
    Game(
        "flycast",
        "Flycast",
        "flycast",
        "retro",
        N_("Play Sega Dreamcast games from your own discs."),
        needs_files=True,
        source=CHAOTIC,
        files_hint=N_("Make copies of your own Dreamcast discs."),
        keywords="dreamcast sega",
    ),
    Game(
        "mupen64plus",
        "Mupen64Plus",
        "mupen64plus",
        "retro",
        N_("Play Nintendo 64 games from your own ROMs."),
        needs_files=True,
        files_hint=N_("Make copies of your own Nintendo 64 cartridges."),
        keywords="nintendo n64",
    ),
    Game(
        "ryujinx",
        "Ryujinx",
        "ryujinx",
        "retro",
        N_("Play Nintendo Switch games from your own files."),
        needs_files=True,
        source=CHAOTIC,
        files_hint=N_("Make copies of your own Switch games, with the keys and firmware from your own console."),
        keywords="switch nintendo",
    ),
    Game(
        "scummvm",
        "ScummVM",
        "scummvm",
        "retro",
        N_("Play classic point-and-click adventures with your game files."),
        needs_files=True,
        files_hint=N_(
            "Use adventure games you own, or the free ones, like Beneath a Steel Sky, from scummvm.org/games."
        ),
        keywords="monkey island lucasarts adventure",
    ),
    # ── Classic game engines ──
    Game(
        "gzdoom",
        "GZDoom",
        "gzdoom",
        "engines",
        N_("Play Doom and its mods with a modern engine."),
        needs_files=True,
        source=CHAOTIC,
        files_hint=N_("Use Doom from Steam or GOG, or the free Freedoom game files from freedoom.github.io."),
        keywords="doom",
    ),
    Game(
        "openmw",
        "OpenMW",
        "openmw",
        "engines",
        N_("Play The Elder Scrolls III: Morrowind on an open engine."),
        needs_files=True,
        command="openmw-launcher",
        files_hint=N_("Buy Morrowind on GOG or Steam and install it; OpenMW's launcher then finds the game folder."),
        keywords="morrowind elder scrolls",
    ),
)


def games_in(category):
    """The games of one category, in page order."""
    return [game for game in GAMES if game.category == category]


def all_packages():
    """Every package the page may ask the repos about."""
    return [game.package for game in GAMES]


AUR = "aur"
# chips that are no category
ALL = "all"
INSTALLED = "installed"


@dataclass
class GameState:
    """What the page needs to draw one card."""

    game: Game
    installed: bool
    in_repos: bool
    # Why Install is missing: CHAOTIC (chaotic-aur is off), AUR (open it in pamac) or "" (nothing to do)
    needs: str = ""


def chaotic_enabled(conf_text):
    """True when an uncommented [chaotic-aur] section exists."""
    return re.search(r"^\[chaotic-aur\]\s*$", conf_text, re.M) is not None


def repo_packages(names):
    """The names among `names` that an enabled repo has (one `pacman -Si` call, English field names)."""
    env = {**os.environ, "LC_ALL": "C"}
    out = subprocess.run(["pacman", "-Si", *names], capture_output=True, text=True, check=False, env=env)
    return set(re.findall(r"^Name\s*:\s*(\S+)", out.stdout, re.M))


def game_state(game, installed, in_repo, chaotic):
    """Card state for one game."""
    if game.package in installed:
        return GameState(game, True, game.package in in_repo)
    if game.package in in_repo:
        return GameState(game, False, True)
    return GameState(game, False, False, CHAOTIC if game.source == CHAOTIC and not chaotic else AUR)


def is_shown(state, choice, query=""):
    """True when this card belongs on the page: a search looks through every game, else the chosen chip decides."""
    if query:
        return query in search_text(state.game)
    return choice == ALL or (state.installed if choice == INSTALLED else state.game.category == choice)


def install_plan(game):
    """One helper call that installs the game (the helper updates the system first, as Arch requires)."""
    return Plan(
        [
            Step(
                _("Update the whole system, then install: {pkgs}").format(pkgs=game.package),
                _helper("install", game.package),
            )
        ]
    )


def remove_plan(game):
    """One helper call that removes the game."""
    return Plan([Step(_("Remove: {pkgs}").format(pkgs=game.package), _helper("remove", game.package))])


def chaotic_plan():
    """One helper call that turns the chaotic-aur repository on."""
    return Plan([Step(_("Turn on the chaotic-aur repository"), _helper("chaotic-on"))])


# when a game was last started from the Games page: its window opens on the screen of this app
played_at = None


def play_argv(game, gamemode):
    """The command that starts a game, through GameMode when the user wants that and it is installed."""
    argv = [game.command or game.package]
    return ["gamemoderun", *argv] if gamemode and shutil.which("gamemoderun") else argv


def play(game, gamemode=False):
    """Start an installed game in its own session, so closing this app does not close the game."""
    global played_at
    played_at = time.monotonic()
    process = subprocess.Popen(play_argv(game, gamemode), start_new_session=True)
    # a game that nobody waits for stays as a dead process, and GameMode would think it still runs
    threading.Thread(target=process.wait, daemon=True).start()


def pamac_available():
    """True when pamac's window is installed (it shows many more games and builds AUR packages)."""
    return shutil.which("pamac-manager") is not None


def open_pamac(search=None, package=None):
    """Open pamac on a search or on one package."""
    arg = f"--details={package}" if package else f"--search={search}"
    subprocess.Popen(["pamac-manager", arg], start_new_session=True)


def search_text(game):
    """Everything the search looks in for one game, lower case: English and translated."""
    parts = [
        game.title,
        game.package,
        game.key,
        game.description,
        _(game.description),
        game.keywords,
        game.category,
        *(_(h) for k, h in CATEGORIES if k == game.category),
    ]
    return " ".join(parts).lower()


def all_search_words():
    """Every game's search text, for the sidebar row of the Games page."""
    return " ".join(search_text(game) for game in GAMES)

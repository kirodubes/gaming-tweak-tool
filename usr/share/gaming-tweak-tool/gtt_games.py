"""Games page catalog: games from Arch's repos, chaotic-aur and Steam, by category."""

import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, replace
from pathlib import Path

import gtt_repos
import gtt_shareware
from gtt_i18n import N_, _
from gtt_steam import Plan, Step, _helper

CHAOTIC = "chaotic-aur"
STEAM = "steam"
STEAM_ROOTS = (Path.home() / ".local/share/Steam", Path.home() / ".steam/steam")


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
    arguments: tuple = ()
    # Where to get those files, shown from the badge's "Where to get them?" button
    files_hint: str = ""
    # Free games come with it: downloaded after the install (gtt_shareware.py)
    free_files: bool = False
    # Extra English search words (the sidebar search finds cards by name, description, package and these)
    keywords: str = ""
    # A free game on Steam: its number there. It has no package ("") and Steam itself installs, starts and removes it
    steam_id: str = ""
    # Works in Premium only; the free app shows the card greyed
    premium: bool = False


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
    Game(
        "mindustry",
        "Mindustry",
        "mindustry",
        "strategy",
        N_("Defend your base with towers, factories and conveyor belts."),
        source=CHAOTIC,
        keywords="tower defense factorio",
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
    Game(
        "srb2kart",
        "SRB2Kart",
        "srb2kart",
        "racing",
        N_("Race Sonic characters in karts, alone or online."),
        source=CHAOTIC,
        keywords="sonic mario kart",
    ),
    Game(
        "trackmania",
        "TrackMania Nations Forever",
        "",
        "racing",
        N_("Race against the clock on tracks full of loops and jumps."),
        steam_id="11020",
        keywords="tmnf stunt cars trackmania-forever",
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
        "kobodeluxe",
        "Kobo Deluxe",
        "kobodeluxe",
        "shooters",
        N_("Destroy enemy bases in space in a fast arcade shooter."),
        source=CHAOTIC,
        keywords="xkobo",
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
        "flare",
        "Flare",
        "flare-game",
        "rpg",
        N_("Fight monsters and collect loot in a fantasy action RPG."),
        source=CHAOTIC,
        command="flare",
        keywords="diablo",
    ),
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
    Game(
        "veloren",
        "Veloren",
        "airshipper",
        "rpg",
        N_("Explore a large open world of blocks with other players."),
        source=CHAOTIC,
        keywords="airshipper voxel cube world minecraft",
    ),
    # ── Puzzle & casual ──
    Game(
        "blockout2",
        "BlockOut II",
        "blockout2",
        "puzzle",
        N_("Fit falling blocks together in a 3D pit."),
        source=CHAOTIC,
        keywords="tetris 3d",
    ),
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
        "pokerth",
        "PokerTH",
        "pokerth",
        "puzzle",
        N_("Play Texas Hold'em poker against the computer or online."),
        source=CHAOTIC,
        command="pokerth_qml-client",
        keywords="poker cards texas holdem",
    ),
    Game(
        "snkrx",
        "SNKRX",
        "snkrx-drmfree-git",
        "puzzle",
        N_("Steer a snake of heroes that attack by themselves."),
        source=CHAOTIC,
        command="SNKRX",
        keywords="snake arcade",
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
    Game(
        "minecraft",
        "Minecraft",
        "minecraft-launcher",
        "building",
        N_("Build and survive in a world of blocks, with the official launcher and your own account."),
        source=CHAOTIC,
        premium=True,
        keywords="mojang microsoft java edition",
    ),
    Game(
        "spacestation14",
        "Space Station 14",
        "ss14.launcher",
        "building",
        N_("Keep a space station running with other players, each with a job."),
        source=CHAOTIC,
        keywords="ss13 ss14 multiplayer",
    ),
    Game(
        "terasology",
        "Terasology",
        "terasology",
        "building",
        N_("Dig, build and explore a world of blocks."),
        source=CHAOTIC,
        keywords="minecraft voxel",
    ),
    # ── Retro & emulators ──
    Game(
        "azahar",
        "Azahar",
        "azahar-git",
        "retro",
        N_("Play Nintendo 3DS games from your own copies."),
        needs_files=True,
        source=CHAOTIC,
        command="azahar",
        files_hint=N_("Make copies of your own Nintendo 3DS games from your own console."),
        keywords="nintendo 3ds citra",
    ),
    Game(
        "cemu",
        "Cemu",
        "cemu-git",
        "retro",
        N_("Play Wii U games from your own copies."),
        needs_files=True,
        source=CHAOTIC,
        command="cemu",
        files_hint=N_("Make copies of your own Wii U games, with the keys from your own console."),
        keywords="wii u wiiu nintendo",
    ),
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
        "duckstation",
        "DuckStation",
        "duckstation-gpl",
        "retro",
        N_("Play PlayStation 1 games from your own discs."),
        needs_files=True,
        source=CHAOTIC,
        command="duckstation",
        files_hint=N_("Make copies of your own PlayStation discs, with the BIOS from your own console."),
        keywords="playstation ps1 psx sony",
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
        "pcsx2",
        "PCSX2",
        "pcsx2-git",
        "retro",
        N_("Play PlayStation 2 games from your own discs."),
        needs_files=True,
        source=CHAOTIC,
        command="pcsx2-qt",
        files_hint=N_("Make copies of your own PlayStation 2 discs, with the BIOS from your own console."),
        keywords="playstation ps2 sony",
    ),
    Game(
        "rpcs3",
        "RPCS3",
        "rpcs3-git",
        "retro",
        N_("Play PlayStation 3 games from your own discs."),
        needs_files=True,
        source=CHAOTIC,
        command="rpcs3",
        files_hint=N_(
            "Make copies of your own PlayStation 3 discs. Sony offers the PlayStation 3 system software on its website."
        ),
        keywords="playstation ps3 sony",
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
    Game(
        "shadps4",
        "shadPS4",
        "shadps4-qtlauncher-git",
        "retro",
        N_("Play PlayStation 4 games from your own copies."),
        needs_files=True,
        source=CHAOTIC,
        command="shadps4-qt",
        files_hint=N_("Make copies of your own PlayStation 4 games from your own console."),
        keywords="playstation ps4 sony bloodborne",
    ),
    Game(
        "xemu",
        "xemu",
        "xemu-git",
        "retro",
        N_("Play games of the first Xbox from your own discs."),
        needs_files=True,
        source=CHAOTIC,
        command="xemu",
        files_hint=N_("Make copies of your own Xbox discs, with the system files from your own console."),
        keywords="xbox microsoft original",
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
    Game(
        "raze",
        "Raze",
        "raze",
        "engines",
        N_("Play Duke Nukem 3D, Blood and Shadow Warrior with a modern engine."),
        needs_files=True,
        source=CHAOTIC,
        premium=True,
        files_hint=N_(
            "Raze comes with the free first episodes of Duke Nukem 3D and Shadow Warrior. The full Shadow Warrior (1997) is "
            "free on GOG and Steam; Duke Nukem 3D and Blood are for sale there. Copy the game's files to a folder in "
            "~/.config/raze, and start Raze from your app menu."
        ),
        free_files=True,
        keywords="duke nukem blood shadow warrior build engine",
    ),
)


def games_in(category):
    """The games of one category, in page order."""
    return [game for game in GAMES if game.category == category]


def all_packages():
    """Every package the page may ask the repos about."""
    return [game.package for game in GAMES if game.package]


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
    # Why Install is missing: CHAOTIC (chaotic-aur is off), AUR (open it in pamac),
    # STEAM (Steam is not installed yet) or "" (nothing to do)
    needs: str = ""


def chaotic_enabled(conf_text):
    """True when an uncommented [chaotic-aur] section exists."""
    return re.search(r"^\[chaotic-aur\]\s*$", conf_text, re.M) is not None


def repo_packages(names):
    """The names among `names` that an enabled repo has."""
    return gtt_repos.names().intersection(names)


def steam_games(roots=STEAM_ROOTS):
    """The numbers of the games that Steam has installed completely, in all its library folders."""
    found = set()
    for root in roots:
        try:
            text = (root / "steamapps/libraryfolders.vdf").read_text("utf-8", errors="replace")
        except OSError:
            text = ""
        folders = [Path(p) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
        for folder in {root, *folders}:
            for manifest in folder.glob("steamapps/appmanifest_*.acf"):
                try:
                    flags = re.search(r'"StateFlags"\s+"(\d+)"', manifest.read_text("utf-8", errors="replace"))
                except OSError:
                    continue
                # 4 = fully installed; Steam writes the file as soon as a download starts
                if flags and int(flags.group(1)) & 4:
                    found.add(manifest.stem.removeprefix("appmanifest_"))
    return found


def steam_state():
    """What the Steam cards depend on: is Steam there, and which games does it have."""
    return shutil.which("steam") is not None, steam_games()


def steam_ask(action, game):
    """Let Steam install, start (rungameid) or uninstall a game; Steam asks its own questions."""
    process = subprocess.Popen(["steam", f"steam://{action}/{game.steam_id}"], start_new_session=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    threading.Thread(target=process.wait, daemon=True).start()


def game_state(game, installed, in_repo, chaotic, on_steam=()):
    """Card state for one game; on_steam has the numbers of the games that Steam has installed."""
    if game.steam_id:
        ready = "steam" in installed
        return GameState(game, ready and game.steam_id in on_steam, False, "" if ready else STEAM)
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
    """One helper call that installs the game (the helper updates the system first, as Arch requires), then its free files."""
    install = Step(
        _("Update the whole system, then install: {pkgs}").format(pkgs=game.package),
        _helper("install", game.package),
    )
    return Plan([install, *(free_files_plan().steps if game.free_files and gtt_shareware.missing() else [])])


def remove_plan(game):
    """One helper call that removes the game."""
    return Plan([Step(_("Remove: {pkgs}").format(pkgs=game.package), _helper("remove", game.package))])


def free_games(game):
    """(title, game) for each free game that is there; each starts by itself: Raze's own menu can stay empty."""
    if not game.free_files:
        return []
    missing = gtt_shareware.missing()
    return [(episode.title, replace(game, arguments=("-gamegrp", episode.files[-1])))
            for episode in gtt_shareware.EPISODES if episode not in missing]


def free_files_plan():
    """Download the free episodes for Raze as the user, without a password."""
    return Plan([Step(_("Download the free first episodes of Duke Nukem 3D and Shadow Warrior (19 MB) from the Internet "
                        "Archive"),
                      [sys.executable, gtt_shareware.__file__])])


def chaotic_plan():
    """One helper call that turns the chaotic-aur repository on."""
    return Plan([Step(_("Turn on the chaotic-aur repository"), _helper("chaotic-on"))])


# when a game was last started from the Games page: its window opens on the screen of this app
played_at = None


def play_argv(game, gamemode):
    """The command that starts a game, through GameMode when the user wants that and it is installed."""
    argv = [game.command or game.package, *game.arguments]
    return ["gamemoderun", *argv] if gamemode and shutil.which("gamemoderun") else argv


def play(game, gamemode=False):
    """Start an installed game in its own session, so closing this app does not close the game."""
    global played_at
    played_at = time.monotonic()
    if game.steam_id:
        # never through GameMode: that would put Steam itself in it, and the full speed would stay on after the game
        steam_ask("rungameid", game)
        return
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

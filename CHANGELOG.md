# Changelog

## 2026.12.29

### Two new emulators: Azahar and Cemu

- **What Changed:** the Games page has two more cards under Retro & emulators: **Azahar** for Nintendo 3DS games and **Cemu** for Wii U games. That makes
  59 free cards. They waited until chaotic-aur built both packages for the current boost library.
- **Technical Details:** `azahar-git` and `cemu-git` from chaotic-aur, on the helper allowlist; own icons in the Surfn style (Surfn has none for these two).
  Installed and started in a virtual machine; no game was tried. The translations follow the PlayStation 4 and Switch cards.
- **Files Modified:** `gtt_games.py`, `icons/azahar.svg`, `icons/cemu.svg`, `allowlist`, `po/`, `usr/share/locale/`, `README.md`, `CHANGELOG.md`

### Dolphin has the icon of the emulator

- **What Changed:** the Dolphin card (GameCube and Wii) showed the icon of KDE's file manager, which has the same name. It now shows the emulator's own
  dolphin. The wiki picture of Retro & emulators is new too: it also shows Azahar and Cemu.
- **Technical Details:** the drawing is Surfn's `dolphin-emu.svg` on the round Surfn disc, because Surfn's own is a square. The same file is in Premium.
- **Files Modified:** `icons/dolphin.svg`, `pictures/games-retro.png`, `CHANGELOG.md`

## 2026.12.28

### The Games page shows the new state after an install

- **What Changed:** the installation log closes by itself when all went well. After a failure it stays, it tells why.
- **Technical Details:** `RunPanel._finish` hides itself on success; same file as in the Premium app, where `tests/page_refresh.py` checks it.
- **Files Modified:** `gtt_cards.py`, `CHANGELOG.md`

## 2026.12.26

### Pages keep up on a busy computer

- **What Changed:** while something is installing, the page shows each step at once. On a computer with all its processor threads busy it could look
  stuck: the Steam page showed 3 of 100 lines in 12 seconds, now all 100, at most 0.1 s late (measured on picard).
- **Technical Details:** `GLib.idle_add` runs after drawing, and a turning spinner draws all the time. Results from worker threads now go through
  `gtt_spinner.to_window`, with normal priority. Found while testing virtual-machine-tweak-tool, which copied this code.
- **Files Modified:** `gtt_spinner.py`, `gtt_cards.py`, `gtt_gui.py`, `gtt_games_page.py`, `gtt_header.py`, `CHANGELOG.md`

## 2026.12.25

### Walkthroughs in the menu

- **What Changed:** the menu has the new Premium page **Walkthroughs**, greyed out like the other Premium pages: links per game to a walkthrough,
  videos, player guides and fixes. Its picture is new, and so are those of Keyboard and Monitor.
- **Technical Details:** `gtt_shell.py` and `gtt_premium.py`; the pictures come from Premium's `tests/premium-shots.sh`.
- **Files Modified:** `gtt_shell.py`, `gtt_premium.py`, `previews/premium/*`, `po/`, `usr/share/locale/`, `CHANGELOG.md`

### Loads faster

- **What Changed:** the Games page fills almost at once when it opens, instead of after half a second on a busy computer.
- **Technical Details:** the pages with cards ask pacman once, in the background while the window opens (`gtt_repos.py`, byte-identical in both apps:
  `pacman -Slq`, kept until the package lists or pacman.conf change).
- **Files Modified:** `gtt_repos.py` (new), `gtt_games.py`, `gtt_shell.py`, `CHANGELOG.md`

### All screens on the wiki

- **What Changed:** the wiki has a page with every screen of the app, free and Premium. It shows the pictures of this repository, so new pictures
  appear there after a push. The pictures of **Launchers & tools** (Open button) and **Status** are new.
- **Technical Details:** `tests/free-shots.sh` takes the Steam page and the Games page once per category on a virtual screen, with staged data, into
  `pictures/`; the package holds only `usr/`, so it does not grow. `tests/screens_page.py` prints the wiki page from the app's own menu: a new page
  or an extra picture cannot be forgotten. Keep the file names, the wiki links to them.
- **Files Modified:** `pictures/*`, `tests/{free-shots.sh,free_shots.py,screens_page.py}`,
  `usr/share/gaming-tweak-tool/previews/premium/{status,tools-1,tools-2}.png`, `CHANGELOG.md`

## 2026.12.24

### README: up to date with the app

- **What Changed:** the README now has the Games page, the explanations behind the small i, the languages and what the Premium pages add.
- **Technical Details:** 57 = the 59 cards in `gtt_games.py` minus the two that work only in Premium. No change in the app.
- **Files Modified:** `README.md`, `CHANGELOG.md`

### Games: Raze comes with two free games

- **What Changed:** the Raze card, greyed here because it works in Premium, says **Comes with two free games**. The code is shared, so it changes here too.
- **How to add more?** on the card says that the full Shadow Warrior (1997) is free on GOG and Steam, and where to copy files.
- **Technical Details:** `gtt_shareware.py` runs as the second step of the install, as the user, without a password. It gets only the episodes that
  Raze does not have yet, free or bought, and unpacks only an archive with the known SHA-256 into its own folder in `~/.config/raze`. No network:
  Raze is installed, the details tell why, and the button tries again. The files are never in a package: the licences allow giving them away, while
  selling them needs permission from 3D Realms. Raze does not look in Steam's folder by itself. With two games
  Raze first shows its own menu to choose one, and that window stayed empty on Plasma (Wayland) and in a virtual machine with XFCE; the buttons start
  Raze with `-gamegrp`, which skips it. 8 texts, 13 languages.
- **Tested:** one click on Install in Premium on a clean virtual machine (KiroTux XFCE) without Raze; on a virtual screen, both buttons, and Shadow
  Warrior in its first level. **Not tested:** the two buttons on a real desktop.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py,gtt_shareware.py}`, `tests/test_gtt.py`, `po/*`, `usr/share/locale/*`,
  `CLAUDE.md`, `CHANGELOG.md`

### Header: the Steam version stays right

- **What Changed:** the top of the window follows Steam when it is installed, updated or removed, in this app or outside it. It kept saying
  "Steam not installed" after **Set up Steam**, until the app was started again.
- **Technical Details:** `_follow_steam()` watches pacman's folder of installed packages for `steam-*` and asks pacman two seconds after the
  last change, because pacman makes the folder before it fills it.
- **Tested** in a virtual machine (KiroTux XFCE): Set up Steam in the free app, Steam removed with pacman while Premium was open.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_header.py`, `CHANGELOG.md`

### Games: the TrackMania card follows Steam

- **What Changed:** after **Set up Steam**, the card shows **Install with Steam** at once; it kept asking to set up Steam until the app
  was started again. And the button says "Steam is opening…" until Steam is there: the first start of Steam downloads its own update,
  which took two minutes in the test, and the button was back after ten seconds.
- **Technical Details:** the page compares `gtt_games.steam_state()` (is Steam installed, and its games) each time it is shown, not only when
  the window becomes active. The button waits while `steam` runs without `steamwebhelper`, ten minutes at most.
- **Tested** in a virtual machine (KiroTux XFCE) with the installed free app and these files: Steam set up from the app, the card, and its button up to
  Steam's sign-in window. **Not tested:** installing, playing and removing TrackMania, which needs a Steam account.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py}`, `tests/test_gtt.py`, `CHANGELOG.md`

### Games: TrackMania and seventeen more

- **What Changed:** new cards on the **Games** page: TrackMania Nations Forever, Mindustry, SRB2Kart, Kobo Deluxe, Flare, Veloren, PokerTH,
  BlockOut II, SNKRX, Terasology, Space Station 14, and the emulators DuckStation, PCSX2, RPCS3, shadPS4 and xemu. Minecraft and Raze are
  greyed: they come with Premium.
- **TrackMania goes through Steam**, where it is free: the card opens Steam to install, play and remove it, and says so when Steam is not set
  up yet. The AUR package does not build now (`bsdtar` finds only DirectX files in the installer), and its licence does not allow us to host it.
- **Technical Details:** a game with a `steam_id` has no package and never goes to pacman or the helper. It counts as installed when its
  `appmanifest` in one of Steam's libraries says so (flag 4, not while it downloads). The page looks again when its window becomes active. Such
  a game never starts through GameMode: that would keep Steam itself in it after the game. `premium=True` marks the greyed cards; the page gets
  the Ko-fi link as `get_premium`, so `gtt_games.py` and `gtt_games_page.py` stay the same in both apps. 33 texts, 13 languages.
- **Tested:** every new package installed on riker (KiroTux Hyprland, NVIDIA) and opened its window; Raze says that it needs game files. The
  cards on a virtual screen with and without Steam, in both apps. **Not tested:** TrackMania itself, which needs a Steam account, and
  games in the emulators.
- **Left out:** Cemu and Azahar: chaotic-aur built them for boost 1.92 and Arch has 1.93, so they do not install now.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py,gtt_explain.py,gtt_shell.py,gtt.css,icons/*}`,
  `usr/lib/gaming-tweak-tool/allowlist`, `tests/test_gtt.py`, `po/*`, `usr/share/locale/*`, `CLAUDE.md`, `CHANGELOG.md`

### Premium pages: a slideshow of the full-screen Monitor, and all pictures new

- **What Changed:** the greyed page **Monitor** now shows the full-screen Monitor in all eleven looks, each with other colours, dark and light,
  followed by the page itself and the small window. The page **Keyboard** says on which desktops it works. All other pictures of
  Premium pages are retaken: their texts now speak of games from the menu too.
- **Technical Details:** the slideshow grows from nine to fourteen pictures; one new text, 13 languages. The Status picture no longer shows a real
  home folder.
- **Tested:** the Monitor and Keyboard pages on a virtual screen, with the slideshow moving; unit tests.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`, `usr/share/gaming-tweak-tool/previews/premium/*`, `po/*`,
  `usr/share/locale/*`, `CLAUDE.md`, `CHANGELOG.md`

## 2026.12.23

### Monitor: the Premium page shows the small window

- **What Changed:** the greyed page **Monitor** tells about the small window and shows it; the pictures with buttons are retaken.
- **Technical Details:** a point in `gtt_premium.py`; the picture series grows from eight to nine; 13 languages.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`, `usr/share/gaming-tweak-tool/previews/premium/monitor-*.png`, `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

### Monitor: the Premium page shows the new looks

- **What Changed:** the greyed page **Monitor** tells about the eleven looks and shows four of them. The number of colour palettes is corrected
  from sixteen to fifteen.
- **Technical Details:** points in `gtt_premium.py`; the page's picture series grows from four to eight; 13 languages.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`, `usr/share/gaming-tweak-tool/previews/premium/monitor-*.png`, `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

### Keyboard: a new Premium page in the menu

- **What Changed:** the greyed page **Keyboard** shows what Premium adds: QWERTY for your games and your own layout back after them.
- **Technical Details:** entry in `gtt_shell.py`, points in `gtt_premium.py`; every picture with the menu is retaken; 13 languages.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt_premium.py}`, `usr/share/gaming-tweak-tool/previews/premium/*`, `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

## 2026.12.22

### Games page: the card shows that it is working

- **What changed:** Install, Remove and Turn on chaotic-aur show a spinner and what happens on the card itself. It only showed at the bottom of
  the page, below all cards (Erik: "there is no spinner next to the install"). A failed install says so on the card. Buttons also stay off
  when a chip or the search draws the cards again during a run: a second install could be started that way.
- **Next to the button:** the line first stood below the button. All cards in a group are as tall as the tallest, so they all grew and the
  clicked card could move out of sight in a small window. It is now beside the button, two lines at most, the whole text in the tooltip.
- **Technical details:** `RunPanel.run(steps, key)` and `RunPanel.line_for(key)`; the page keeps the box of every card in `_places`.
- **Tested:** both pages on a virtual screen with a stand-in for the helper: running, a search during the run, done, failed, German.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_cards.py,gtt_games_page.py}`, `CHANGELOG.md`

### Record: honest about speed

- **What changed:** the text said your game stays fast while recording; Cyberpunk 2077 loses 5 to 9%. It now says most games stay fast, in all
  13 languages.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`, `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Record: a new greyed Premium page

- **What changed:** Premium has a Record page (clips and recordings of games); this app shows it greyed, with a picture and what it
  does. The menu changed, so all Premium pictures are new.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt_premium.py}`, `usr/share/gaming-tweak-tool/previews/premium/*`,
  `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Games page: Installed games

- **What changed:** a new chip next to All games shows only the installed games of this page (Erik), with a line of text when there
  are none. A game that ended no longer stays behind as a dead process: after a crash GameMode could think it still ran.
- **Technical details:** `gtt_games.is_shown` decides per card (tested without GTK); a search still looks through every game.
  `play()` waits for the game in a daemon thread, and keeps `played_at`, which only Premium's Monitor uses.
- **Tested:** real page in both apps, with two games installed and with none.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py,gtt.css}`, `tests/test_gtt.py`, `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

### Pictures of seven Premium pages retaken

- **What changed:** MangoHud shows Premium's new choice of place on the screen; Controllers, Monitor, Save games, Benchmarks
  and Status show their new i; Tweaks shows its new switches; Monitor shows the new switch that opens it by itself when a
  game starts, and its text says so. Goes out with the next real update.
- **Files Modified:** `usr/share/gaming-tweak-tool/previews/premium/{mangohud,pads,monitor-1,monitor-2,monitor-3,monitor-4,
  modes-*,saves-2,tweaks,bench,status}.png`,
  `usr/share/gaming-tweak-tool/gtt_shell.py` (the Tweaks line), `usr/share/gaming-tweak-tool/gtt_premium.py`, `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Benchmarks, Controllers and Status pictures retaken

- **What changed:** these three still showed an older menu, without Monitor, Game mode and Save games.
- **Files Modified:** `usr/share/gaming-tweak-tool/previews/premium/{bench,pads,status}.png`, `CHANGELOG.md`

### An i that explains every technical name

- **What changed:** a faint i in a thin circle next to the technical names; a click opens a bubble with three plain
  answers: what it is, when you need it, what happens if you skip it (Erik: the app gets technical fast; the i should be
  almost invisible). On the Steam page, the GameMode switch of the Games page and the chaotic-aur and AUR labels. Empty tick boxes get a thin border: some dark themes hardly show them.
- **Technical details:** `gtt_info.info_button` draws the i itself in the theme's text colour (no icon theme involved), CSS
  opacity 0.45, full on hover and keyboard focus. Texts live in `gtt_explain.py`; the same
  words are reused where the answer is the same. 108 new texts in 13 languages.
  The greyed Premium pages have new pictures (Game mode now has three).
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_info.py,gtt_explain.py,gtt_cards.py,gtt_games_page.py,gtt_gui.py,gtt.css}`,
  `usr/share/gaming-tweak-tool/previews/premium/*`, `po/*`, `usr/share/locale/*`, `CLAUDE.md`, `CHANGELOG.md`

### Games page asks whether games start with GameMode

- **What changed:** the first **Play** explains GameMode and asks yes or no; the answer is kept, and a switch on the page
  changes it. When GameMode is missing, **Yes** installs it the way the Steam page does and then starts the game. Games
  from this page used to start without GameMode (found with SuperTuxKart on riker;
  Erik: ask the user, install it when it is missing, explain what it is).
- **Technical details:** pref `games_gamemode` (missing = never asked). Closing the question starts nothing and asks
  again next time; a refused install starts nothing either. `gtt_games.play_argv` puts `gamemoderun` in front.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py}`, `tests/test_gtt.py`, `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

### Own spinner, visible on every theme

- **What changed:** while something is installed the spinner next to the text can be seen again on Cinnamon. Linux
  Mint's Mint-Y icon theme has a spinner that is as good as invisible (seen on riker).
- **Technical details:** new `gtt_spinner.py` draws a turning arc in the text colour; same API as `Gtk.Spinner`, hidden
  when it rests. Byte-identical in Premium.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_spinner.py (new),gtt_cards.py,gtt_gui.py}`, `CHANGELOG.md`

### Save games picture retaken

- **What changed:** the second picture of the greyed Save games page shows Premium's clearer Steam Cloud note.
- **Files Modified:** `usr/share/gaming-tweak-tool/previews/premium/saves-2.png`, `CHANGELOG.md`

### Greyed Save games page with its pictures

- **What changed:** Premium's new Save games page (backup and restore of save games, also after each game) is in the
  sidebar as a greyed page with four bullet points and two pictures.
- **Technical details:** the Chinese catalog had no `Plural-Forms` line in its header; added.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt_premium.py}`,
  `usr/share/gaming-tweak-tool/previews/premium/saves-{1,2}.png` (new), `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Greyed Game mode page with its pictures

- **What changed:** Premium's new Game mode page (three modes, start with every game, Revert All) is in the sidebar as
  a greyed page with four bullet points and two pictures. The Tweaks page lost its power-profile bullet and its
  picture was retaken: that part moved to Game mode in Premium.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt_premium.py}`,
  `usr/share/gaming-tweak-tool/previews/premium/{modes-1,modes-2,tweaks}.png`, `po/*`, `usr/share/locale/*`,
  `CHANGELOG.md`

## 2026.12.21

### Monitor pictures: System, Black, own ring colours and tile order

- **What changed:** the greyed Monitor page shows four pictures (System with a pink ring and graphics temperature
  moved to the front, Black, Dracula, Catppuccin Latte) and two new bullets: sixteen looks or the desktop theme's
  own colours, and own ring colours plus tiles you can drag into place.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`,
  `usr/share/gaming-tweak-tool/previews/premium/monitor-{1,2,3,4}.png`, `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Monitor shown in three palettes, with a line about the colours

- **What changed:** the greyed Monitor page is a slider of three pictures (Kiro, Dracula, Catppuccin Latte) instead
  of one, and a fourth bullet names the fourteen palettes.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_premium.py`,
  `usr/share/gaming-tweak-tool/previews/premium/monitor-{1,2,3}.png` (new, `monitor.png` removed), `po/*`,
  `usr/share/locale/*`, `CHANGELOG.md`

### Monitor picture retaken after Premium's redesign

- **Files Modified:** `usr/share/gaming-tweak-tool/previews/premium/monitor.png`, `CHANGELOG.md`

### Greyed Monitor page with its picture

- **What changed:** Premium's new Monitor page (live ring gauges, core bars, chart, full screen) is in the sidebar
  as a greyed page with three bullet points and a picture.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt_premium.py}`,
  `usr/share/gaming-tweak-tool/previews/premium/monitor.png` (new), `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Search finds cards; where to get game files; a slider of Premium pictures

- **What changed:** Erik searched "hedge" and "minecraft" in the top search and got nothing: it only knew page names.
  Now the sidebar search also looks in every game's name, description (English and translated), package and a few
  keywords (Luanti: minecraft, OpenRA: command conquer, ...), and the Games page shows only matching cards, across
  all categories. The yellow "Needs files from the original game" badge gets a **Where to get them?** button with a
  one-line answer per game (buy it on GOG/Steam, copies of your own discs, or free files such as Freedoom). The
  greyed Launchers & tools page shows Premium's 22 cards as a slider of five pictures instead of one.
- **Technical details:** `gtt_games.Game` gains `files_hint` (N_) and `keywords`; `search_text()` /
  `all_search_words()`; `GamesPage.filter_cards()`; the shell keeps built pages and calls `filter_cards` on every
  search change (and on a page opened during a search). Slider: `gtt_premium.PictureSlider` (a `Gtk.Stack` with a
  slide transition, ‹ › and dots, 5 s, timer only while shown), `picture_files()` takes `name.png` or a series
  `name-1.png`...; Premium's `tests/premium_shots.py` scrolls long pages (`SLIDE_PAGES`) a screen at a time. Hints
  added with the AST (a regex hit the wrong bracket). 14 new strings, 13 languages. Tests: hint for every
  needs-files game, search by name and keyword.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py,gtt_premium.py,gtt_shell.py,gtt.css}`,
  `usr/share/gaming-tweak-tool/previews/premium/tools-{1..5}.png` (new, `tools.png` removed), `tests/test_gtt.py`,
  `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Window follows the desktop theme from the start, like ATT (26.12-17)

- **What changed:** on riker (Cinnamon, dark Arc-style theme) ATT was dark but the gaming app was light. The app now
  resolves the theme the way ATT does and sets `GTK_THEME` before GTK opens the display.
- **Technical details:** new `gtt_theme.py` (byte-identical in both apps), a user-side copy of ATT's
  `_resolve_effective_theme`: a forced `GTK_THEME` (environment or `/etc/environment`), else Plasma's light/dark
  scheme from kdeglobals (Breeze/Breeze-Dark or Adwaita), else gsettings `gtk-theme` + `color-scheme`. GTK 4.24
  fails to load a theme's gtk.gresource when the theme changes at runtime (ATT's own comment), so the theme must be
  in the environment before `import gi`. Tests for the `-dark` suffix and the Plasma luminance check.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_theme.py` (new), `usr/share/gaming-tweak-tool/gaming-tweak-tool.py`, `tests/test_gtt.py`, `CHANGELOG.md`

### Games page: 41 native Linux games as colourful cards (M2)

- **What changed:** a new **Games** page right after Steam, free (Erik, 2026-12-21): 41 native games from Arch's own
  repositories and chaotic-aur (0 A.D., SuperTuxKart, Xonotic, OpenTTD, Luanti, Wesnoth, OpenRCT2, Ryujinx, ...) as
  two-column cards with each game's icon, in eight categories behind coloured chips. Install, Play and Remove on each
  card; engines and emulators that need the original game's files say so. Every card shows: chaotic-aur games offer
  to turn that repository on (after asking), the rest open in pamac, and **More games in pamac** opens its search.
  The greyed Launchers & tools picture shows Premium's new card grid.
- **Technical details:** catalog + `game_state()`/plans in `gtt_games.py`, page in `gtt_games_page.py`, shared card
  pieces in `gtt_cards.py` (all three byte-identical in Premium). Helper `gtt-helper` gets `chaotic-on` (ATT's
  steps, keyring + mirrorlist packages shipped in `usr/share/gaming-tweak-tool/chaotic/`); the allowlist gets every
  game package. Icons: Surfn copies (`icons/`), NetHack drawn the same day in Surfn, Surfn Kiro and neo-candy,
  OpenRA a radar of our own. Catalog built from a `pacman -Si` check on 2026-12-21 (all 41 found). 56 new strings,
  13 languages. Tests: unique keys, known category, an icon and an allowlist entry per game, card states.
- **Files Modified:** `usr/share/gaming-tweak-tool/{gtt_games.py,gtt_games_page.py,gtt_cards.py}` (new),
  `usr/share/gaming-tweak-tool/{gtt_shell.py,gtt.css}`, `usr/share/gaming-tweak-tool/icons/` (new),
  `usr/share/gaming-tweak-tool/chaotic/` (new), `usr/share/gaming-tweak-tool/previews/premium/{tools,pads}.png`,
  `usr/lib/gaming-tweak-tool/{gtt-helper,allowlist}`, `tests/test_gtt.py`, `po/*`, `usr/share/locale/*`, `CLAUDE.md`,
  `CHANGELOG.md`

### Anti-cheat note on the Steam page, sharper Benchmarks picture

- **What changed:** the Steam page notes that games with anti-cheat (Easy Anti-Cheat, BattlEye) run on Linux only
  when their maker allows it, with a link to areweanticheatyet.com (asked by cyberagency on Discussions #154). The
  Benchmarks picture was retaken after Premium's page got narrower (its Run buttons were cut off).
- **Technical details:** a link label whose `activate-link` goes through `gtt_header._open_url`; `gtt_gui.py` stays
  byte-identical to Premium's copy. One new string, 13 languages.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_gui.py`, `usr/share/gaming-tweak-tool/previews/premium/bench.png`,
  `po/*`, `usr/share/locale/*`, `CHANGELOG.md`

### Same layout as Premium: sidebar, greyed Premium pages with pictures

- **What changed:** the free app now has Premium's layout: a search field and sidebar on the left, the Steam page
  first (the only working page), then every Premium page (Launchers & tools, Launch options, MangoHud, Controllers,
  Tweaks, Benchmarks, Status) greyed out with bullet points, a sharp screenshot of that Premium page and a "Get
  Premium on Ko-fi" button. Clicking the picture also opens Ko-fi. This replaces the small greyed Premium list at the
  bottom of the Steam page. Asked by Erik 2026-12-21, same pattern as the free X11 tool kiro-twm-tweak-tool.
- **Technical details:** new `gtt_shell.py` is a copy of Premium's window shell (search, 190 px sidebar, lazy page
  stack, Ctrl+F, `page_frame`); new `gtt_premium.py` holds `PremiumFeaturePage` and `premium_picture`, reused from
  kiro-twm-tweak-tool's `gui.py` (picture at 1:1 with `ContentFit.SCALE_DOWN` and a pinned size so it never blurs,
  frame, caption, badge, click to Ko-fi). `gtt_gui.py` is now identical to Premium's copy (`StatusPage` renamed
  `SteamPage`, old `_premium_preview` and `build()` removed), which keeps the hand-copy between the two apps simple.
  Pictures are 800x515 PNGs (1:1, PNG not JPEG, window title bar left out) in `usr/share/gaming-tweak-tool/previews/premium/<page id>.png`, made by Premium's private
  screenshot script on a virtual display with staged data; pictures only, no Premium code. Default window width
  840 -> 1100 so an 800 px picture fits next to the sidebar (at 1040 it was cut off at the right). `--page <id>` opens the window on a page. 22 new strings
  translated in 13 languages; page titles and subtitles taken from Premium's catalogs with `msgmerge --compendium`.
- **Files Modified:** `usr/share/gaming-tweak-tool/gtt_shell.py` (new), `usr/share/gaming-tweak-tool/gtt_premium.py`
  (new), `usr/share/gaming-tweak-tool/gtt_gui.py`, `usr/share/gaming-tweak-tool/gaming-tweak-tool.py`,
  `usr/share/gaming-tweak-tool/gtt.css`, `usr/share/gaming-tweak-tool/previews/premium/*.png` (new), `CLAUDE.md`,
  `po/*.po`, `po/gaming-tweak-tool.pot`, `usr/share/locale/*/LC_MESSAGES/gaming-tweak-tool.mo`, `CHANGELOG.md`

## 2026.12.20

### What Changed
- **Hands over to Gaming Tweak Tool Premium**: with Premium installed, the menu entry and the `gaming-tweak-tool` command open Premium; both apps install side by side. `gaming-tweak-tool --free` still opens the free app.
- In the **Kiro Apps** menu (category `X-Kiro-Apps`), and the README names the Super + Ctrl + Shift + G key.
- **Get Premium on Ko-fi** opens the Gaming Tweak Tool Premium page on Ko-fi, not the general Ko-fi page.
- **Panel icon**: the window now shows the gamepad icon from the menu in the panel and window list. It said "python3" to the desktop, so Cinnamon (and others that match windows to menu entries) showed a generic gear (seen on riker).
- **Premium preview**: at the bottom of the page a greyed Premium section lists the pages of Gaming Tweak Tool Premium (Launchers & tools, Launch options, MangoHud, Tweaks & performance mode, Benchmarks) in one line each, with a Get Premium on Ko-fi button. Layout only, no premium logic.
- **Translations**: GTT speaks the same 13 languages as fish-tweak-tool and ATT (nl, de, es, fr, pt_BR, it, ru, hu, tr, pl, ja, zh_CN, ro). Every visible text is translated, including the step list and the live activity line; the menu entry has its translated GenericName, Comment and Keywords. Pick a language in the top row.
- **Set up Steam / Remove Steam.** A click starts at once: the password prompt is the confirmation, the step list opens the Details log, and a fixed line under the buttons says Set up Steam also updates the whole system. The same for GameMode. All action buttons are greyed out while a run is going. Setup turns on multilib in place, updates the whole system and installs Steam, the matching 32-bit drivers, `ttf-liberation` and `ntsync-autoload` in one pacman run, and generates en_US.UTF-8 when it is missing. Remove takes away Steam and only what GTT added, and turns multilib off only when GTT turned it on and no 32-bit package is left.
- **GameMode**: Set up / Remove, with its own row. Setup turns ananicy-cpp off when it runs (both change process priorities and fight each other), installs `gamemode` (+ `lib32-gamemode` when multilib is on), adds you to the `gamemode` group and turns on your `gamemoded` service. Remove undoes it and turns ananicy-cpp back on only when GTT turned it off.
- Tested on plain Arch (the arch-pure VM, nemesis_repo added the README way, no chaotic-aur): Set up Steam and GameMode both pass.
- The window opens at 840×900 so every row, button and plan shows without scrolling. A smaller size saved from an earlier version is ignored: that saved 760×600 kept the window small on the test VM.
- The terminal-style **Details** panel has a Show / Hide button: it folds the log away or opens it again, and keeps its text. A new run starts with an empty, open log.
- **A live activity line** with a spinner under the buttons. During Set up / Remove it follows pacman ("Step 2 of 2: Installing lib32-mesa (12 of 41)", "Downloading steam…"). After Launch Steam it asks for patience, because the first start downloads Steam's own update, then says when Steam is updating and when its window is up (the `steamwebhelper` process), with a note after 10 minutes if nothing shows.
- The shared tweak-tool top row: title, Steam version, language dropdown, ♥ Support and Quit, the same as fish-tweak-tool.
- **Launch Steam** button: active once Steam is installed, and the highlighted button once everything is ready. Steam starts in its own session, so closing GTT leaves it running.
- More checks on the status page: NVIDIA 32-bit and 64-bit drivers at different versions, a missing en_US.UTF-8 locale, and known issues (NVIDIA driver 620 crashing the Steam window).
- Initial package. Gaming Tweak Tool gets Steam working on Arch Linux and on Kiro. The first version has the status page: multilib, graphics cards, driver packages, the matching 32-bit drivers, Steam, and one "ready / not ready" line.

### Technical Details
- `usr/bin/gaming-tweak-tool` execs `gaming-tweak-tool-premium` when it is on the PATH, unless the first argument is `--free` (shifted away). Same pattern as kiro-twm-tweak-tool; Premium no longer `conflicts` with this package.
- `gaming-tweak-tool.py`: `GLib.set_prgname("gaming-tweak-tool")` (WM_CLASS now matches `gaming-tweak-tool.desktop`) and `Gtk.Window.set_default_icon_name("applications-games")`, the menu's `Icon=`. Same pattern as kirotux-cinnamon-premium (2026-12-14).
- The preview is `_premium_preview()` in `gtt_gui.py`: an insensitive, dimmed box plus a normal button that opens https://ko-fi.com/erikdubois through `gtt_header._open_url`. 12 new strings in all 13 catalogs (98 entries, 0 fuzzy, 0 untranslated).
- Translations follow fish-tweak-tool: `po/make-mo.sh` extracts `_()`/`N_()` strings from `usr/share/gaming-tweak-tool/*.py` and the menu entry (`po/gaming-tweak-tool.desktop.in`) into `po/gaming-tweak-tool.pot`, merges each `po/<lang>.po` and compiles `usr/share/locale/<lang>/LC_MESSAGES/gaming-tweak-tool.mo`, which the package ships as is. 86 entries, 0 fuzzy, 0 untranslated in all 13 catalogs. Shared top-row texts and ATT's wording (32-bit repository, Remove, Launch) were reused through `msgmerge --compendium`.
- The step texts in `gtt_steam.py` / `gtt_gamemode.py` are now `_()` with a `{pkgs}` placeholder instead of string concatenation; the pacman activity texts in `gtt_gui.py` are marked `N_()` and translated where shown. The GameMode line carries `# xgettext:no-python-format`, otherwise `%command%` reads as a Python format and `msgfmt --check` demands `%c`/`% i` in every translation.
- Root steps go through `/usr/lib/gaming-tweak-tool/gtt-helper`, started by pkexec (polkit action `be.kiroproject.gaming-tweak-tool.helper`, `auth_admin_keep`). It has named subcommands only, and install/remove accept only the packages in `usr/lib/gaming-tweak-tool/allowlist`. What GTT added is kept in `/var/lib/gaming-tweak-tool/state`.
- Multilib is uncommented in place, never appended at the end: on Kiro it sits above [cachyos], and below it pacman would take cachyos's own `lib32-mesa`. With no commented block, it is added right after [extra].
- All providers are named in the one transaction, so pacman never asks and `--noconfirm` is safe. With no Vulkan driver at all, `vulkan-swrast` + `lib32-vulkan-swrast` are named, otherwise pacman picks `lib32-nvidia-utils` alphabetically.
- The 32-bit 580xx driver comes from the repo of the installed 64-bit one (chaotic-aur and cachyos have different pkgrels), installed as `<repo>/lib32-nvidia-580xx-utils`. With no repo carrying 580xx, GTT stops and explains instead.
- Removal goes one package at a time, so a package another app still needs (`lib32-mesa` for wine) stays.
- Known issues come from `known-issues.json` in the package, matched on package version and GPU vendor.
- Tested for real on a Kiro VM (virtio GPU), picard (Intel HD 630) and riker (RTX 2060, nvidia-open 620). Fixes from those runs:
  - A Vulkan driver that matches no GPU (Kiro ships `vulkan-nouveau`) no longer counts as the 32-bit provider: GTT names `lib32-vulkan-swrast` itself so pacman never picks `lib32-nvidia-utils` by alphabet. Next to the proprietary NVIDIA driver, `lib32-vulkan-nouveau` is no longer suggested.
  - `pacman -Qq | grep -q` under `pipefail` read "found" as "not found" (grep exits early, pacman gets SIGPIPE), so multilib was turned off with 32-bit packages still installed. Counting with `grep -c` fixes it.
  - Removal runs as one transaction, with pass-after-pass single removals only as a fallback: the old one-by-one order left dependencies behind.
  - `device-mapper` depends on a bare `libudev.so`, which `lib32-systemd` also provides, so `-Rns` never removed `lib32-systemd` and 8 lib32 deps. Before turning multilib off, GTT now removes the 32-bit packages left over as dependencies; pacman still refuses any that a real app needs.
- 19 unit tests in `tests/test_gtt.py` cover the driver rules and both plans.
- `gtt_status.py` has no GTK import, so it can be tested on its own. It reads `/etc/pacman.conf`, `pacman -Qq` and `lspci -nn`, and kiro-hwd's `/var/lib/kiro-hwd/state` when that file exists.
- A 32-bit driver is only suggested when its driver package is installed **and** a matching graphics card is present. A leftover `nvidia-utils` on an Intel-only machine no longer asks for `lib32-nvidia-utils`.
- The app runs as the normal user. Root steps will go through a pkexec helper, not a root GTK window.
- NVIDIA 580xx: `opencl-nvidia-580xx` now brings `lib32-opencl-nvidia-580xx`, taken from the same repo as the driver. The repo lookup matches the driver version even when the repo has rebuilt it since (chaotic-aur `-2` over an installed `-1`); before, that machine got "not in your repos" (found on msi, GTX 1050 Ti).
- The nouveau Vulkan driver is covered too: `vulkan-nouveau` asks for `lib32-vulkan-nouveau` (found by the Steam install study).
- The status marks are text (a check mark and "!"), not icons: several icon themes have no "ok" icon.

### Files Modified
- Premium preview: `usr/share/gaming-tweak-tool/gtt_gui.py`, `po/*`, `usr/share/locale/*`
- `usr/bin/gaming-tweak-tool`, `usr/share/applications/gaming-tweak-tool.desktop`
- `usr/share/gaming-tweak-tool/` (`gaming-tweak-tool.py`, `gtt_gui.py`, `gtt_status.py`, `gtt_config.py`, `gtt_i18n.py`, `log.py`, `gtt.css`)
- `usr/share/gaming-tweak-tool/gtt_header.py`, `usr/share/gaming-tweak-tool/gtt_gamemode.py`
- `usr/lib/gaming-tweak-tool/gtt-helper`, `usr/lib/gaming-tweak-tool/allowlist`, `usr/share/polkit-1/actions/be.kiroproject.gaming-tweak-tool.policy`, `usr/share/gaming-tweak-tool/gtt_steam.py`, `usr/share/gaming-tweak-tool/known-issues.json`, `tests/test_gtt.py`
- `po/` (`make-mo.sh`, `LINGUAS`, `gaming-tweak-tool.desktop.in`, `gaming-tweak-tool.pot`, 13 `.po` files), `usr/share/locale/*/LC_MESSAGES/gaming-tweak-tool.mo`
- `README.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `up.sh`, `setup.sh`, `ruff.toml`, `.codespellrc`, `.gitignore`, `kiro.jpg`

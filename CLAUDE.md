# CLAUDE.md

Gaming Tweak Tool (GTT) is a free GTK4 Python app that gets Steam working on Arch Linux and on Kiro. It ships in nemesis_repo.

- **Entry point:** `usr/share/gaming-tweak-tool/gaming-tweak-tool.py`, started by `usr/bin/gaming-tweak-tool`
- **Hands over to Premium:** when `gaming-tweak-tool-premium` is installed, `usr/bin/gaming-tweak-tool` (and so the menu entry) execs it; `--free` opens this app anyway. Both packages install side by side, no conflict.
- **Design and decisions:** the HQ study `STUDIES/GAMING-APP-STUDY.md`, plus `STUDIES/STEAM-INSTALL-STUDY.md` once it exists (both in Kiro-HQ, offline)

- **Getting in step with Premium** (shared code, greyed pages, pictures, slideshow): the `/kiro-gaming-free-sync` command has the steps.

## Rules that hold

- **Must work on plain Arch.** No hard dependency on kiro-hwd, nemesis_repo, chaotic-aur, cachyos or ananicy-cpp: detect them and use them when present. Never enable a third-party repo without asking.
- **Free = Steam working.** Status, multilib on/off, matching 32-bit drivers, Steam install/remove, GameMode, remove-all. Everything else (Lutris, Heroic, Proton tools, MangoHud, gamescope, launch options, focus mode, controller extras) belongs to the separate private premium app. Never put premium code in this public repo.
- **Runs as the normal user.** Root actions go through a pkexec helper with named subcommands and a package allowlist, never a root GTK window.
- `gtt_status.py` stays toolkit-free (no GTK import) so it is testable.
- A 32-bit driver is suggested only when its x86_64 driver is installed **and** a matching GPU vendor is present (`NEEDS_VENDOR`).
- GameMode and ananicy-cpp never run together: GTT turns ananicy-cpp off with GameMode (state `ananicy`) and back on only when it turned it off.
- Modules are prefixed `gtt_`.
- **Same layout as Premium, every Premium page greyed with a picture** (Erik, 2026-12-21, like kiro-twm-tweak-tool):
  `gtt_shell.py` is Premium's shell (sidebar in Premium's order); Steam is the only working page, every other Premium
  page is a `gtt_premium.PremiumFeaturePage` (bullet points, a 1:1 screenshot `previews/premium/<page id>.png` that
  links to Ko-fi, the Ko-fi button). A new Premium page adds its entry in `gtt_shell._pages`, its points in
  `gtt_premium.feature_points` and its picture (Premium's `tests/premium-shots.sh --only <id>`) in the same change.
  Pictures and words only, never Premium code. `gtt_gui.py` stays identical to Premium's copy.
- **Games page is free** (Erik, 2026-12-21): `gtt_games.py` (catalog of native games from Arch's repos and
  chaotic-aur, by category, plus the card states and plans) and `gtt_games_page.py`, both byte-identical in Premium.
  Cards with each game's own icon in `usr/share/gaming-tweak-tool/icons/<key>.svg` (Surfn copies; OpenRA has our own
  radar icon, Surfn's shows a hammer and sickle). Every card always shows: chaotic-aur games offer **Turn on
  chaotic-aur** (asks first; helper `chaotic-on`, ATT's mechanics, the keyring/mirrorlist packages in
  `usr/share/gaming-tweak-tool/chaotic/` copied from ATT), others open in pamac; **More games in pamac** opens pamac's
  search. Every game package goes on the helper allowlist (a test checks it, and that each game has an icon).
- **Raze comes with two free games** (`gtt_shareware.py`, byte-identical in both apps; Erik, 2026-12-24: users must not have to find files themselves):
  the shareware of Duke Nukem 3D and Shadow Warrior, downloaded as part of Install, never shipped in a package or hosted by us (selling it needs
  permission from 3D Realms). The SHA-256 is fixed; when the Internet Archive changes a file, look at the new one first.
  Each game has its own button (`-gamegrp`): Raze's own menu stayed empty on real desktops.
- **A game on Steam** (`steam_id`, Erik, 2026-12-24, TrackMania): no package (`""`), never on the allowlist; `steam://` links let Steam install,
  start and remove it, and never through GameMode. **A Premium game** (`premium=True`: Minecraft, Raze): greyed here with the Ko-fi button, only
  its title and description are public, and its package is on Premium's allowlist only (a test checks it).
- **Every technical name gets an i** (`gtt_info.info_button`, Erik, 2026-12-22): three plain answers in `gtt_explain.py`
  (what it is, when you need it, what if you skip it), no jargon. The i stays faint. `gtt_info.py` and `gtt_explain.py`
  are byte-identical in both apps.
- `gtt_cards.py` (card icon, grid, heading, badge, run panel, the chaotic-aur question) is byte-identical in both apps.
- The top row (title, Steam version, language, ♥ Support, Quit) in `gtt_header.py` is the shared tweak-tool pattern, copied from fish-tweak-tool: keep it in step with the other tools.

## Translations

- `gtt_i18n.py` (copy of fish-tweak-tool's `ftt_i18n.py`): domain `gaming-tweak-tool`, catalogs in `usr/share/locale`, the choice in the app's prefs, `GTT_LANGUAGE` beats it and the system language. 13 languages, as in ATT.
- Every visible string goes through `_()` as a whole sentence with named placeholders; texts in dicts are `N_()` and translated where shown. Never translated: package names, commands (`gamemoderun %command%`), Steam, GameMode, logs.
- After changing any visible text: `po/make-mo.sh`, then translate the new entries (0 fuzzy, 0 untranslated). Edit the menu entry in `po/gaming-tweak-tool.desktop.in`, never in `usr/share/applications/` (overwritten). Rules and tools: Kiro-HQ `TRANSLATIONS/`.

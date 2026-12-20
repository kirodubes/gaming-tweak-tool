# Changelog

## 2026.12.20

### What Changed
- Initial package. Gaming Tweak Tool gets Steam working on Arch Linux and on Kiro. The first version has the status page: multilib, graphics cards, driver packages, the matching 32-bit drivers, Steam, and one "ready / not ready" line.

### Technical Details
- `gtt_status.py` has no GTK import, so it can be tested on its own. It reads `/etc/pacman.conf`, `pacman -Qq` and `lspci -nn`, and kiro-hwd's `/var/lib/kiro-hwd/state` when that file exists.
- A 32-bit driver is only suggested when its driver package is installed **and** a matching graphics card is present. A leftover `nvidia-utils` on an Intel-only machine no longer asks for `lib32-nvidia-utils`.
- The app runs as the normal user. Root steps will go through a pkexec helper, not a root GTK window.
- The nouveau Vulkan driver is covered too: `vulkan-nouveau` asks for `lib32-vulkan-nouveau` (found by the Steam install study).
- The status marks are text (a check mark and "!"), not icons: several icon themes have no "ok" icon.

### Files Modified
- `usr/bin/gaming-tweak-tool`, `usr/share/applications/gaming-tweak-tool.desktop`
- `usr/share/gaming-tweak-tool/` (`gaming-tweak-tool.py`, `gtt_gui.py`, `gtt_status.py`, `gtt_config.py`, `gtt_i18n.py`, `log.py`, `gtt.css`)
- `README.md`, `CHANGELOG.md`, `CLAUDE.md`, `LICENSE`, `up.sh`, `setup.sh`, `ruff.toml`, `.codespellrc`, `.gitignore`, `kiro.jpg`

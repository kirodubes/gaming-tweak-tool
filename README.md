# Gaming Tweak Tool

Gaming Tweak Tool (GTT) gets Steam working on Arch Linux. It checks what Steam needs, explains what is missing, and sets it up. It also has a page full of Linux games to install and play.

It is built for Kiro, where the 32-bit repository (multilib) is off by default and the driver tool installs no 32-bit drivers. It also works on plain Arch Linux: it needs nothing from Kiro's own repositories and uses kiro-hwd only when it is installed.

## What it does

- **Status check:** one "Ready for Steam" or "Not ready for Steam yet" line, with a row for each check:
  - the 32-bit repository (multilib)
  - your graphics card(s)
  - the installed driver packages
  - the 32-bit drivers that match them
  - Steam itself
  - known problems, such as NVIDIA 32-bit and 64-bit drivers at different versions, a missing en_US.UTF-8 locale, or a driver version known to crash Steam
- **Set up Steam:** shows the plan first, then turns on multilib, updates the system and installs Steam with the 32-bit drivers that match your graphics card, a font and ntsync, in one go.
- **Launch Steam:** starts Steam once it is installed.
- **Remove Steam:** takes away Steam and only what GTT added. Multilib goes off again only when GTT turned it on and no other 32-bit package needs it.
- **GameMode:** installs GameMode for you and turns its service on. If ananicy-cpp runs (it does on Kiro), GTT turns it off while GameMode is installed, because the two fight over process priorities, and turns it back on when you remove GameMode.
- **Games:** 57 games, emulators and game engines as cards by category, from 0 A.D. and SuperTuxKart to OpenTTD, each with Install, Play and Remove. Some come from the chaotic-aur repository: GTT asks before it turns that on. More games are one click away in pamac.
- **Plain explanations:** a small i next to every technical name tells you what it is, when you need it and what happens if you skip it.
- **13 languages** besides English.

The other pages in the sidebar show what [Gaming Tweak Tool Premium](https://ko-fi.com/s/e7acaa7bfb) adds: launchers and tools, launch options, MangoHud, a controller test, QWERTY for your games, a live monitor, clips and recordings, game modes, save game backups, tweaks and benchmarks.

The app runs as your normal user. It asks for your password only for the steps that change the system.

## What it ships

| Path                                             | What                  |
|--------------------------------------------------|-----------------------|
| `/usr/bin/gaming-tweak-tool`                     | Launcher              |
| `/usr/share/gaming-tweak-tool/`                  | The app (Python, GTK4) |
| `/usr/share/applications/gaming-tweak-tool.desktop` | Menu entry         |
| `/usr/lib/gaming-tweak-tool/gtt-helper`          | Root helper (pkexec), fixed commands and package list |
| `/usr/share/polkit-1/actions/be.kiroproject.gaming-tweak-tool.policy` | Password prompt for the helper |

## Install

On Kiro:

```
sudo pacman -S gaming-tweak-tool
```

On another Arch system, add the nemesis_repo to `/etc/pacman.conf` first, then install it the same way.

Start it from your menu (Kiro Apps), with **Super + Ctrl + Shift + G** on every Kiro desktop, or run `gaming-tweak-tool`.

<!-- KIRO-FUNDING-FOOTER:START — managed by Kiro-HQ/cascade-readme-footer.sh -->
## Help fund Kiro

Everything I build here stays free and open — always. If Kiro or any of these
tools have ever saved you time or taught you something, a small monthly
contribution helps keep the work going. Donations target break-even, nothing
more — the core always stays free for everyone.

- GitHub Sponsors: https://github.com/sponsors/erikdubois
- Patreon: https://www.patreon.com/c/kiroproject
- YouTube memberships: https://www.youtube.com/@ErikDubois/join
- Ko-fi: https://ko-fi.com/erikdubois
- PayPal: https://www.paypal.me/erikdubois
<!-- KIRO-FUNDING-FOOTER:END -->

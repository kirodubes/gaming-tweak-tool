# Gaming Tweak Tool

Gaming Tweak Tool (GTT) gets Steam working on Arch Linux. It checks what Steam needs, explains what is missing, and sets it up.

It is built for Kiro, where the 32-bit repository (multilib) is off by default and the driver tool installs no 32-bit drivers. It also works on plain Arch Linux: it needs nothing from Kiro's own repositories and uses kiro-hwd only when it is installed.

## What it does

- **Status check:** one "Ready for Steam" or "Not ready for Steam yet" line, with a row for each check:
  - the 32-bit repository (multilib)
  - your graphics card(s)
  - the installed driver packages
  - the 32-bit drivers that match them
  - Steam itself

Coming next: turning multilib on and off, installing the matching 32-bit drivers, installing and removing Steam, GameMode, and removing everything again.

The app runs as your normal user. It asks for your password only for the steps that change the system.

## What it ships

| Path                                             | What                  |
|--------------------------------------------------|-----------------------|
| `/usr/bin/gaming-tweak-tool`                     | Launcher              |
| `/usr/share/gaming-tweak-tool/`                  | The app (Python, GTK4) |
| `/usr/share/applications/gaming-tweak-tool.desktop` | Menu entry         |

## Install

On Kiro:

```
sudo pacman -S gaming-tweak-tool
```

On another Arch system, add the nemesis_repo to `/etc/pacman.conf` first, then install it the same way.

Start it from your menu, or run `gaming-tweak-tool`.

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

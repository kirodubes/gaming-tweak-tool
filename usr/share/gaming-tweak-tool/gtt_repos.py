"""Which packages the enabled repos have: asked once, and again only after pacman's lists changed (no GTK).

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium.
"""

import subprocess
import threading
from pathlib import Path

LISTS = Path("/var/lib/pacman/sync")
CONF = Path("/etc/pacman.conf")
_lock = threading.Lock()
_known = {"stamp": None, "names": set()}


def _stamp():
    try:
        return tuple(sorted((path.name, path.stat().st_mtime_ns) for path in (CONF, *LISTS.glob("*.db"))))
    except OSError:
        # a list is being replaced right now
        return None


def names():
    """Every package name in the enabled repos; a second caller waits for the first one's answer."""
    with _lock:
        stamp = _stamp()
        if stamp is None or stamp != _known["stamp"]:
            out = subprocess.run(["pacman", "-Slq"], capture_output=True, text=True, check=False)
            found = set(out.stdout.split())
            # an answer that failed is not kept
            _known.update(stamp=stamp if out.returncode == 0 else None, names=found)
        return _known["names"]


def warm():
    """Ask in the background while the window opens, so the pages with cards are ready sooner."""
    threading.Thread(target=names, daemon=True).start()

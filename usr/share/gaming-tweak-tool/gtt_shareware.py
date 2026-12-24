"""The free first episode of Duke Nukem 3D for Raze, downloaded from the Internet Archive (run as a step of the Games page).

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium. The files never go in a package of ours: their licence
lets free websites offer them, while selling them needs written permission from 3D Realms.
"""

import hashlib
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

from gtt_i18n import _

URL = "https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip"
SHA256 = "c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e"
INNER = "DN3DSW13.SHR"
GAME_FILE = "DUKE3D.GRP"
# the game file last: it is what tells that everything is there
FILES = ("LICENSE.TXT", "DUKE.RTS", GAME_FILE)
RAZE = Path.home() / ".config/raze"


def present(root=RAZE):
    """True when Raze already has a Duke Nukem 3D, free or bought, in its own folder or one below it."""
    return any(path.name.upper() == GAME_FILE for pattern in ("*", "*/*") for path in root.glob(pattern))


def unpack(data, folder):
    """Check the downloaded archive and write the files that Raze needs; ValueError when it is not the known one."""
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError
    with zipfile.ZipFile(io.BytesIO(data)) as outer, zipfile.ZipFile(io.BytesIO(outer.read(INNER))) as inner:
        folder.mkdir(parents=True, exist_ok=True)
        for name in FILES:
            part = folder / f"{name}.part"
            part.write_bytes(inner.read(name))
            part.replace(folder / name)


def main():
    """Download, check and unpack; the exit code tells the page how it went."""
    folder = RAZE / "duke3d-shareware"
    print(URL, flush=True)
    try:
        with urllib.request.urlopen(URL, timeout=30) as answer:
            data = answer.read()
        unpack(data, folder)
    except ValueError:
        print(_("The downloaded file is not the one we know, so nothing was installed."))
        return 1
    except OSError as error:
        print(_("The download did not work: {reason}").format(reason=error))
        return 1
    print(_("Duke Nukem 3D is ready. Its files and their licence are in {folder}.").format(folder=folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())

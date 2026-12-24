"""The free first episodes of Duke Nukem 3D and Shadow Warrior for Raze, from the Internet Archive (a step of the Games page).

Byte-identical in Gaming Tweak Tool and Gaming Tweak Tool Premium. The files never go in a package of ours: their licences
allow giving them away, while selling them needs written permission from 3D Realms.
"""

import hashlib
import io
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from gtt_i18n import _

RAZE = Path.home() / ".config/raze"


@dataclass(frozen=True)
class Episode:
    """One free game: its original archive, and the archive in it that holds the game."""

    title: str
    folder: str
    url: str
    sha256: str
    inner: str
    # the game file last: it is what tells that everything is there
    files: tuple


EPISODES = (
    Episode("Duke Nukem 3D", "duke3d-shareware",
            "https://archive.org/download/3dduke13SW/Files/v1.3d%20%281998%20Repack%29/3dduke13SW.zip",
            "c67efd179022bc6d9bde54f404c707cbcbdc15423c20be72e277bc2bdddf3d0e",
            "DN3DSW13.SHR", ("LICENSE.TXT", "DUKE.RTS", "DUKE3D.GRP")),
    Episode("Shadow Warrior", "shadow-warrior-shareware",
            "https://archive.org/download/3dsw12/3dsw12.zip",
            "6e41b3769d0373fc160c2113469c6f8bc2932dc1a77b69c81c1bd9644a189a8f",
            "SWSW12.SHR", ("LICENSE.TXT", "SW.RTS", "SW.GRP")),
)


def missing(root=RAZE):
    """The episodes of which Raze has no game yet, free or bought, in its own folder or one below it."""
    there = {path.name.upper() for pattern in ("*", "*/*") for path in root.glob(pattern)}
    return [episode for episode in EPISODES if episode.files[-1] not in there]


def unpack(episode, data, root=RAZE):
    """Check the downloaded archive and write the files that Raze needs; ValueError when it is not the known one."""
    if hashlib.sha256(data).hexdigest() != episode.sha256:
        raise ValueError
    folder = root / episode.folder
    with zipfile.ZipFile(io.BytesIO(data)) as outer, zipfile.ZipFile(io.BytesIO(outer.read(episode.inner))) as inner:
        folder.mkdir(parents=True, exist_ok=True)
        for name in episode.files:
            part = folder / f"{name}.part"
            part.write_bytes(inner.read(name))
            part.replace(folder / name)


def main():
    """Get every missing episode; one that fails does not stop the other. The exit code tells the page how it went."""
    failed = 0
    for episode in missing():
        print(episode.url, flush=True)
        try:
            with urllib.request.urlopen(episode.url, timeout=30) as answer:
                data = answer.read()
            unpack(episode, data)
        except ValueError:
            print(_("The downloaded file is not the one we know, so it was not used."), flush=True)
            failed = 1
        except OSError as error:
            print(_("The download did not work: {reason}").format(reason=error), flush=True)
            failed = 1
        else:
            print(_("{title} is ready. Its files and their licence are in {folder}.").format(
                title=episode.title, folder=RAZE / episode.folder), flush=True)
    return failed


if __name__ == "__main__":
    sys.exit(main())

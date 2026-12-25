"""Print the wiki page with every screen of the app, from the app's own menu and picture folders.

The pictures are read from this repository, so a retaken picture shows on the wiki after a push. The page itself
only changes when a page or a picture is added, renamed or removed.
"""

import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
APP = REPO / "usr/share/gaming-tweak-tool"
RAW = "https://raw.githubusercontent.com/kirodubes/gaming-tweak-tool/main/"
KOFI = "https://ko-fi.com/s/e7acaa7bfb"
os.environ["GTT_LANGUAGE"] = "en"
sys.path.insert(0, str(APP))

import gtt_games  # noqa: E402
import gtt_shell  # noqa: E402

INTRO = f"""# Gaming Tweak Tool: all screens

Every page of [Gaming Tweak Tool](Gaming-Tweak-Tool), in the order of its menu. When a page of the app changes, we take
its picture again and it changes here too. The games, scores and readings in the pictures are examples.

**[Get Gaming Tweak Tool Premium on Ko-fi]({KOFI})**
"""


def number(path):
    """The place of a picture in its series: 2 for tools-2.png."""
    return int(path.stem.rsplit("-", 1)[1])


def link(path, words):
    """A picture, by its address in the repository."""
    return f"![{words}]({RAW}{path.relative_to(REPO)})"


def premium_pictures(page_id):
    """The picture, or the series of pictures, of one Premium page."""
    folder = APP / "previews/premium"
    single = folder / f"{page_id}.png"
    return [single] if single.is_file() else sorted(folder.glob(f"{page_id}-[0-9]*.png"), key=number)


def table(pictures, title):
    """A series, two pictures next to each other."""
    cells = [link(path, f"{title}, picture {n}") for n, path in enumerate(pictures, 1)]
    cells += [""] * (len(cells) % 2)
    rows = [f"| {left} | {right} |" for left, right in zip(cells[::2], cells[1::2])]
    return "\n".join(["| | |", "|---|---|", *rows])


def section(page_id, title, subtitle):
    """One page of the app: its name, what it is for and its pictures."""
    parts = [f"### {title}", subtitle]
    if page_id == "steam":
        parts.append(link(REPO / "pictures/steam.png", title))
    elif page_id == "games":
        for key, heading in gtt_games.CATEGORIES:
            parts += [f"**{heading}**", link(REPO / f"pictures/games-{key}.png", f"{title}: {heading}")]
    else:
        pictures = premium_pictures(page_id)
        if not pictures:
            sys.exit(f"no picture of the page {page_id}")
        parts.append(link(pictures[0], title) if len(pictures) == 1 else table(pictures, title))
    return "\n\n".join(parts)


def main():
    """Print the whole page."""
    pages = [(page_id, title, subtitle) for page_id, title, subtitle, _words, _maker in gtt_shell._pages()]
    free = [p for p in pages if p[0] in ("steam", "games")]
    premium = [p for p in pages if p not in free]
    jump = " · ".join(f"[{title}](#{title.lower().replace('&', '').replace(' ', '-')})" for _id, title, _sub in pages)
    print("\n\n".join([INTRO + "\n**Jump to:** " + jump, "## The free app", *(section(*p) for p in free),
                       "## Gaming Tweak Tool Premium", *(section(*p) for p in premium)]))


if __name__ == "__main__":
    main()

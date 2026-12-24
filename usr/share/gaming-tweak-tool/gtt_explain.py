"""Plain answers behind the i icons of the shared pages. Byte-identical in both apps.

Each entry: (what it is, when you need it, what happens if you skip it).
"""

from gtt_i18n import N_

GAMEMODE = (N_("A small free program that puts your computer at full speed while you play, and puts everything back "
               "when you quit."),
            N_("Your computer saves power when it can, like most laptops."),
            N_("Your games work the same, perhaps a little less smooth."))

STEAM = {
    "multilib": (N_("A part of Arch Linux's program collection with 32-bit programs, an older kind. Steam is one of "
                    "them."),
                 N_("You want Steam."),
                 N_("Steam cannot be installed. Nothing else on your computer needs it.")),
    "drivers": (N_("The software that lets Linux work with your graphics card."),
                N_("Always. With a green tick here there is nothing to do."),
                N_("Games are very slow or do not start.")),
    "drivers32": (N_("The same graphics driver once more, for Steam itself and for older games."),
                  N_("You want Steam. The Set up Steam button installs the right ones."),
                  N_("Steam or older games do not start.")),
    "language": (N_("Steam expects American English on every computer, as a reserve language."),
                 N_("You want Steam. Your own language does not change."),
                 N_("Steam can show warnings or strange characters.")),
}

CHAOTIC = (N_("An extra program collection for Arch Linux, run by volunteers. It has ready-made programs that Arch "
              "itself does not offer."),
           N_("You want a program with this label. The app asks before it turns the collection on."),
           N_("You cannot install the programs with this label. Everything else works."))
STEAM_GAME = (N_("Steam is a shop and a player for games. This game costs nothing there."),
              N_("You want to play this game. Steam asks you to make a free account."),
              N_("You cannot play this game. Everything else works."))
AUR = (N_("A collection of recipes by Arch users. Your computer builds the program itself from such a recipe."),
       N_("You want a program with this label. Building can take a while, and nobody checks every recipe."),
       N_("You cannot install the programs with this label. Everything else works."))

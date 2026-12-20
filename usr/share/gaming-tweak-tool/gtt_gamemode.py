"""GameMode plans: install with the ananicy-cpp clash handled, and remove again."""

from gtt_i18n import _
from gtt_steam import Plan, Step, _helper


def install_plan(status):
    """ananicy-cpp off when it runs, gamemode (+ lib32 with multilib), the group, the user service."""
    steps = []
    if status.ananicy_active:
        steps.append(
            Step(
                _("Turn ananicy-cpp off: it and GameMode both change process priorities and fight each other"),
                _helper("ananicy-off"),
            )
        )
    packages = [] if status.gamemode else ["gamemode"]
    if status.multilib and not status.lib32_gamemode:
        packages.append("lib32-gamemode")
    if packages:
        steps.append(
            Step(
                _("Update the whole system, then install: {pkgs}").format(pkgs=", ".join(packages)),
                _helper("install", *packages),
            )
        )
    steps.append(Step(_("Add you to the gamemode group"), _helper("gamemode-group")))
    if not status.gamemode_service:
        steps.append(
            Step(_("Turn on the GameMode service for you"), ["systemctl", "--user", "enable", "--now", "gamemoded"])
        )
    return Plan(steps)


def remove_plan(status):
    """Service off, gamemode removed, ananicy-cpp back on when GTT turned it off."""
    steps = []
    if status.gamemode_service:
        steps.append(
            Step(_("Turn off the GameMode service"), ["systemctl", "--user", "disable", "--now", "gamemoded"])
        )
    packages = ["gamemode"] + (["lib32-gamemode"] if status.lib32_gamemode else [])
    steps.append(Step(_("Remove: {pkgs}").format(pkgs=", ".join(packages)), _helper("remove", *packages)))
    if "ananicy" in status.gtt_state:
        steps.append(Step(_("Turn ananicy-cpp back on"), _helper("ananicy-on")))
    return Plan(steps)

"""Install and remove plans for Steam, built from a Status so the GUI can show them before running."""

from dataclasses import dataclass

from gtt_i18n import _
from gtt_status import LIB32_VULKAN

HELPER = "/usr/lib/gaming-tweak-tool/gtt-helper"

# Packages GTT names itself so pacman never has to ask which provider to use
BASE_PACKAGES = ["steam", "ttf-liberation", "ntsync-autoload"]


@dataclass
class Step:
    """One root step: what the user reads, and the helper command that does it."""

    text: str
    argv: list


@dataclass
class Plan:
    """Steps to run, or the reason the plan cannot run yet."""

    steps: list
    blocked: str | None = None


def _helper(*args):
    return ["pkexec", HELPER, *args]


def _lib32_set(status):
    pkgs = []
    for pkg in status.lib32_missing:
        if pkg in ("lib32-nvidia-580xx-utils", "lib32-opencl-nvidia-580xx"):
            # The 32-bit 580xx build must come from the repo of the installed 64-bit one (pkgrels differ)
            pkg = f"{status.nvidia_580xx_repo}/{pkg}"
        pkgs.append(pkg)
    # Steam needs a (lib32-)vulkan-driver provider; left open, pacman picks the NVIDIA one alphabetically
    if not status.vulkan_driver:
        pkgs.append("vulkan-swrast")
    if not status.lib32_vulkan_driver and not any(p.split("/")[-1] in LIB32_VULKAN for p in pkgs):
        pkgs.append("lib32-vulkan-swrast")
    return pkgs


def install_plan(status):
    """Everything Steam needs, in order: multilib, one -Syu transaction, the locale."""
    if any("580xx" in p for p in status.lib32_missing) and not status.nvidia_580xx_repo:
        return Plan([], blocked="580xx")
    steps = []
    if not status.multilib:
        steps.append(Step(_("Turn on the 32-bit repository (multilib)"), _helper("enable-multilib")))
    packages = [p for p in BASE_PACKAGES if not (p == "steam" and status.steam)] + _lib32_set(status)
    steps.append(
        Step(
            _("Update the whole system, then install: {pkgs}").format(pkgs=", ".join(packages)),
            _helper("install", *packages),
        )
    )
    if not status.locale_ok:
        steps.append(Step(_("Generate the en_US.UTF-8 locale (Steam needs it)"), _helper("gen-locale")))
    return Plan(steps)


def remove_plan(status):
    """Remove Steam and what GTT added; multilib goes off only when no 32-bit package is left."""
    added = sorted(item[4:] for item in status.gtt_state if item.startswith("pkg:"))
    packages = ["steam"] + [p for p in added if p != "steam"]
    steps = [Step(_("Remove: {pkgs}").format(pkgs=", ".join(packages)), _helper("remove", *packages))]
    if "multilib" in status.gtt_state:
        steps.append(
            Step(_("Turn the 32-bit repository off again if no 32-bit package is left"), _helper("disable-multilib"))
        )
    return Plan(steps)

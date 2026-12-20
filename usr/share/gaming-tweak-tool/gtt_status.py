"""Gaming readiness checks: multilib, Steam, GPUs, drivers and their 32-bit packages."""

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

PACMAN_CONF = Path("/etc/pacman.conf")
KIRO_HWD_STATE = Path("/var/lib/kiro-hwd/state")

VENDORS = {"8086": "intel", "1002": "amd", "10de": "nvidia"}

# x86_64 driver package -> the 32-bit package Steam needs next to it
LIB32_FOR = {
    "mesa": "lib32-mesa",
    "vulkan-radeon": "lib32-vulkan-radeon",
    "vulkan-intel": "lib32-vulkan-intel",
    "vulkan-nouveau": "lib32-vulkan-nouveau",
    "nvidia-utils": "lib32-nvidia-utils",
    "nvidia-580xx-utils": "lib32-nvidia-580xx-utils",
    "opencl-nvidia": "lib32-opencl-nvidia",
    "vulkan-icd-loader": "lib32-vulkan-icd-loader",
}

# A driver package left over from older hardware is no reason to pull its 32-bit twin
NEEDS_VENDOR = {
    "vulkan-radeon": "amd",
    "vulkan-intel": "intel",
    "vulkan-nouveau": "nvidia",
    "nvidia-utils": "nvidia",
    "nvidia-580xx-utils": "nvidia",
    "opencl-nvidia": "nvidia",
}


@dataclass
class Status:
    """One snapshot of what gaming needs and what is there."""

    multilib: bool = False
    steam: bool = False
    gpus: list = field(default_factory=list)
    drivers: list = field(default_factory=list)
    lib32_missing: list = field(default_factory=list)
    kiro_hwd: dict | None = None

    @property
    def ready(self):
        return self.multilib and self.steam and not self.lib32_missing


def multilib_enabled(conf_text):
    """True when an uncommented [multilib] section exists."""
    return re.search(r"^\[multilib\]\s*$", conf_text, re.M) is not None


def installed_packages():
    """Names of all installed packages."""
    out = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, check=False)
    return set(out.stdout.split())


def parse_gpus(lspci_text):
    """(vendor, description) for every display controller in `lspci -nn` output."""
    gpus = []
    for line in lspci_text.splitlines():
        if not re.search(r"VGA compatible|3D controller|Display controller", line):
            continue
        ids = re.findall(r"\[([0-9a-f]{4}):[0-9a-f]{4}\]", line)
        vendor = VENDORS.get(ids[-1], "other") if ids else "other"
        gpus.append((vendor, line.split(": ", 1)[-1]))
    return gpus


def _wanted(pkg, vendors):
    if pkg in NEEDS_VENDOR:
        return NEEDS_VENDOR[pkg] in vendors
    return bool(vendors)


def lib32_missing(installed, vendors):
    """32-bit packages that match the installed drivers and present GPUs but are not installed yet."""
    return sorted(
        lib
        for pkg, lib in LIB32_FOR.items()
        if pkg in installed and lib not in installed and _wanted(pkg, vendors)
    )


def read_kiro_hwd_state(path=KIRO_HWD_STATE):
    """kiro-hwd's record of the driver it installed, or None when kiro-hwd is not used."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def check():
    """Build a Status from this system."""
    pkgs = installed_packages()
    try:
        conf = PACMAN_CONF.read_text()
    except OSError:
        conf = ""
    try:
        lspci = subprocess.run(["lspci", "-nn"], capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        lspci = ""
    gpus = parse_gpus(lspci)
    vendors = {v for v, _desc in gpus}
    return Status(
        multilib=multilib_enabled(conf),
        steam="steam" in pkgs,
        gpus=gpus,
        drivers=sorted(p for p in LIB32_FOR if p in pkgs),
        lib32_missing=lib32_missing(pkgs, vendors),
        kiro_hwd=read_kiro_hwd_state(),
    )

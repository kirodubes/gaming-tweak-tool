"""Gaming readiness checks: multilib, Steam, GPUs, drivers and their 32-bit packages."""

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

PACMAN_CONF = Path("/etc/pacman.conf")
KIRO_HWD_STATE = Path("/var/lib/kiro-hwd/state")
GTT_STATE = Path("/var/lib/gaming-tweak-tool/state")
KNOWN_ISSUES = Path(__file__).with_name("known-issues.json")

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
    "opencl-nvidia-580xx": "lib32-opencl-nvidia-580xx",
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
    "opencl-nvidia-580xx": "nvidia",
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
    locale_ok: bool = True
    version_mismatch: list = field(default_factory=list)
    known_issues: list = field(default_factory=list)
    nvidia_580xx_repo: str | None = None
    vulkan_driver: bool = True
    lib32_vulkan_driver: bool = False
    gtt_state: set = field(default_factory=set)
    gamemode: bool = False
    lib32_gamemode: bool = False
    gamemode_service: bool = False
    ananicy_active: bool = False

    @property
    def ready(self):
        return (
            self.multilib and self.steam and not self.lib32_missing and self.locale_ok and not self.version_mismatch
        )


def multilib_enabled(conf_text):
    """True when an uncommented [multilib] section exists."""
    return re.search(r"^\[multilib\]\s*$", conf_text, re.M) is not None


def installed_packages():
    """Installed packages as {name: version}."""
    out = subprocess.run(["pacman", "-Q"], capture_output=True, text=True, check=False)
    return dict(line.split(" ", 1) for line in out.stdout.splitlines() if " " in line)


def _run(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        return ""


VULKAN_DRIVERS = (
    "vulkan-intel",
    "vulkan-radeon",
    "vulkan-nouveau",
    "vulkan-swrast",
    "nvidia-utils",
    "nvidia-580xx-utils",
)

LIB32_VULKAN = (
    "lib32-vulkan-intel",
    "lib32-vulkan-radeon",
    "lib32-vulkan-nouveau",
    "lib32-vulkan-swrast",
    "lib32-nvidia-utils",
    "lib32-nvidia-580xx-utils",
)

# 32-bit and 64-bit NVIDIA userspace must be the same version, or Steam fails with GLXBadContext
VERSION_PAIRS = (("nvidia-utils", "lib32-nvidia-utils"), ("nvidia-580xx-utils", "lib32-nvidia-580xx-utils"))


def version_mismatch(installed):
    """(package, version, lib32 package, version) for every NVIDIA pair at different versions."""
    return [
        (a, installed[a], b, installed[b])
        for a, b in VERSION_PAIRS
        if a in installed and b in installed and installed[a].split("-")[0] != installed[b].split("-")[0]
    ]


def locale_ok(locale_a_text):
    """True when en_US.UTF-8 is generated; Steam needs it."""
    return any(line.strip().lower() in ("en_us.utf8", "en_us.utf-8") for line in locale_a_text.splitlines())


def repo_of(pkg, version, sl_text):
    """The sync repo that has pkg at this version, from `pacman -Sl` output; an exact match wins over a pkgrel one."""
    # A repo may have rebuilt it since (chaotic-aur -2 over an installed -1): the -Syu brings both halves along
    same_driver = None
    for line in sl_text.splitlines():
        parts = line.split()
        if len(parts) < 3 or parts[1] != pkg:
            continue
        if parts[2] == version:
            return parts[0]
        if same_driver is None and parts[2].rsplit("-", 1)[0] == version.rsplit("-", 1)[0]:
            same_driver = parts[0]
    return same_driver


def known_issues(installed, vendors, path=KNOWN_ISSUES):
    """Notes from the shipped known-issues file that match an installed package version and a present GPU."""
    try:
        issues = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    return [
        i["note"]
        for i in issues
        if i.get("package") in installed
        and installed[i["package"]].startswith(i.get("version_prefix", ""))
        and ("vendor" not in i or i["vendor"] in vendors)
    ]


def read_gtt_state(path=GTT_STATE):
    """What GTT itself changed: "multilib", "locale" and "pkg:<name>" lines."""
    try:
        return set(path.read_text().split())
    except OSError:
        return set()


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


def _wanted(pkg, vendors, installed=()):
    # Kiro ships vulkan-nouveau by default; next to the proprietary driver nouveau is never used
    if pkg == "vulkan-nouveau" and ("nvidia-utils" in installed or "nvidia-580xx-utils" in installed):
        return False
    if pkg in NEEDS_VENDOR:
        return NEEDS_VENDOR[pkg] in vendors
    return bool(vendors)


def lib32_missing(installed, vendors):
    """32-bit packages that match the installed drivers and present GPUs but are not installed yet."""
    return sorted(
        lib
        for pkg, lib in LIB32_FOR.items()
        if pkg in installed and lib not in installed and _wanted(pkg, vendors, installed)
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
    gpus = parse_gpus(_run(["lspci", "-nn"]))
    repo_580xx = None
    if "nvidia-580xx-utils" in pkgs:
        repo_580xx = repo_of("nvidia-580xx-utils", pkgs["nvidia-580xx-utils"], _run(["pacman", "-Sl"]))
    vendors = {v for v, _desc in gpus}
    return Status(
        multilib=multilib_enabled(conf),
        steam="steam" in pkgs,
        gpus=gpus,
        drivers=sorted(p for p in LIB32_FOR if p in pkgs),
        lib32_missing=lib32_missing(pkgs, vendors),
        kiro_hwd=read_kiro_hwd_state(),
        locale_ok=locale_ok(_run(["locale", "-a"])),
        version_mismatch=version_mismatch(pkgs),
        known_issues=known_issues(pkgs, vendors),
        nvidia_580xx_repo=repo_580xx,
        vulkan_driver=any(p in pkgs for p in VULKAN_DRIVERS),
        lib32_vulkan_driver=any(p in pkgs for p in LIB32_VULKAN),
        gtt_state=read_gtt_state(),
        gamemode="gamemode" in pkgs,
        lib32_gamemode="lib32-gamemode" in pkgs,
        gamemode_service=_run(["systemctl", "--user", "is-enabled", "gamemoded"]).strip() == "enabled",
        ananicy_active=_run(["systemctl", "is-active", "ananicy-cpp"]).strip() == "active",
    )

#!/bin/bash
set -euo pipefail
#####################################################################
# Author    : Erik Dubois
# Website   : https://kiroproject.be
#####################################################################
#
#   DO NOT JUST RUN THIS. EXAMINE AND JUDGE. RUN AT YOUR OWN RISK.
#
#   Purpose:
#   - Take a screenshot of the free app's own pages (Steam, and Games
#     once per category) into pictures/, for the wiki page with all
#     screens. The package does not hold this folder.
#   - Drawn on a virtual X display (Xvfb), never on this machine's own
#     screen, in English, with staged data from free_shots.py.
#
#   Why: Erik, 2026-12-25: one page with every screen that stays current.
#   The wiki shows the files of this repository, so keep their names.
#
#####################################################################

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

#####################################################################
# Colors
#####################################################################
if command -v tput >/dev/null 2>&1 && [[ -t 1 ]]; then
    RED="$(tput setaf 1)"
    GREEN="$(tput setaf 2)"
    YELLOW="$(tput setaf 3)"
    BLUE="$(tput setaf 4)"
    CYAN="$(tput setaf 6)"
    RESET="$(tput sgr0)"
else
    RED="" GREEN="" YELLOW="" BLUE="" CYAN="" RESET=""
fi

#####################################################################
# Logging
#####################################################################
log_section() {
    echo
    echo "${GREEN}############################################################################${RESET}"
    echo "$1"
    echo "${GREEN}############################################################################${RESET}"
    echo
}

log_info() {
    echo
    echo "${BLUE}############################################################################${RESET}"
    echo "$1"
    echo "${BLUE}############################################################################${RESET}"
    echo
}

log_warn() {
    echo
    echo "${YELLOW}############################################################################${RESET}"
    echo "$1"
    echo "${YELLOW}############################################################################${RESET}"
    echo
}

log_error() {
    echo
    echo "${RED}############################################################################${RESET}"
    echo "$1"
    echo "${RED}############################################################################${RESET}"
    echo
}

log_success() {
    echo
    echo "${GREEN}############################################################################${RESET}"
    echo "$1"
    echo "${GREEN}############################################################################${RESET}"
    echo
}

on_error() {
    echo "${RED}ERROR on line $1: $2${RESET}"
    sleep 10
}
trap 'on_error "$LINENO" "$BASH_COMMAND"' ERR

#####################################################################
# Functions
#####################################################################
OUT="${SCRIPT_DIR}/../pictures"

take_pictures() {
    # $1 = the folder for the new pictures. A home folder of its own: this computer's settings stay out,
    # only the look of the desktop comes along
    local home dir
    home="$(mktemp -d)"
    mkdir -p "${home}/.config"
    for dir in gtk-3.0 gtk-4.0; do
        [[ ! -d "${HOME}/.config/${dir}" ]] || cp -rL "${HOME}/.config/${dir}" "${home}/.config/"
    done
    for dir in .themes .icons; do
        [[ ! -e "${HOME}/${dir}" ]] || ln -s "${HOME}/${dir}" "${home}/${dir}"
    done
    HOME="${home}" GSETTINGS_BACKEND=keyfile GTT_LANGUAGE=en LANG=en_US.UTF-8 LANGUAGE=en GDK_BACKEND=x11 \
        PYTHONDONTWRITEBYTECODE=1 timeout 150 xvfb-run -n 330 -s "-screen 0 1350x3000x24" dbus-run-session \
        python "${SCRIPT_DIR}/free_shots.py" "$1"
    rm -rf "${home:?}"
}

#####################################################################
# Main
#####################################################################
main() {
    local new
    log_section "Pictures of the free app -> ${OUT}"
    # the old pictures stay until the new ones are all there
    new="$(mktemp -d)"
    take_pictures "${new}"
    mkdir -p "${OUT}"
    rm -f "${OUT:?}"/*.png
    mv "${new}"/*.png "${OUT}/"
    rmdir "${new}"
    log_success "$(basename "$0") done"
}

main "$@"

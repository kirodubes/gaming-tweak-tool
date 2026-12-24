"""Tests for the status rules and the Steam plans; no system access."""

import dataclasses
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "usr/share/gaming-tweak-tool"))

import gtt_games as gg  # noqa: E402
import gtt_shareware as sw  # noqa: E402
import gtt_status as st  # noqa: E402
import gtt_theme as th  # noqa: E402
import gtt_gamemode as gm  # noqa: E402
import gtt_steam as sp  # noqa: E402


def _status(installed, vendors, **kw):
    s = st.Status(
        multilib=kw.get("multilib", False),
        steam="steam" in installed,
        gpus=[(v, v) for v in vendors],
        lib32_missing=st.lib32_missing(installed, set(vendors)),
        locale_ok=kw.get("locale_ok", True),
        nvidia_580xx_repo=kw.get("repo"),
        vulkan_driver=any(p in installed for p in st.VULKAN_DRIVERS),
        lib32_vulkan_driver=any(p in installed for p in st.LIB32_VULKAN),
        gtt_state=kw.get("state", set()),
    )
    return s


def _install_args(plan):
    return [a for step in plan.steps if "install" in step.argv for a in step.argv[step.argv.index("install") + 1:]]


class GamesShown(unittest.TestCase):
    """Which cards the chips and the search leave on the Games page."""

    def test_chips_and_search(self):
        first, other = gg.GAMES[0], next(g for g in gg.GAMES if g.category != gg.GAMES[0].category)
        here, missing = gg.GameState(first, True, True), gg.GameState(other, False, True)
        self.assertTrue(gg.is_shown(here, gg.ALL) and gg.is_shown(missing, gg.ALL))
        self.assertTrue(gg.is_shown(here, gg.INSTALLED))
        self.assertFalse(gg.is_shown(missing, gg.INSTALLED))
        self.assertTrue(gg.is_shown(missing, other.category))
        self.assertFalse(gg.is_shown(here, other.category))
        self.assertTrue(gg.is_shown(missing, gg.INSTALLED, other.title.lower()))


class Lib32Rules(unittest.TestCase):
    def test_intel(self):
        self.assertEqual(st.lib32_missing({"mesa", "vulkan-intel"}, {"intel"}), ["lib32-mesa", "lib32-vulkan-intel"])

    def test_amd(self):
        self.assertEqual(st.lib32_missing({"mesa", "vulkan-radeon"}, {"amd"}), ["lib32-mesa", "lib32-vulkan-radeon"])

    def test_nvidia_current(self):
        got = st.lib32_missing({"nvidia-utils", "opencl-nvidia"}, {"nvidia"})
        self.assertEqual(got, ["lib32-nvidia-utils", "lib32-opencl-nvidia"])

    def test_hybrid(self):
        got = st.lib32_missing({"mesa", "vulkan-intel", "nvidia-utils"}, {"intel", "nvidia"})
        self.assertEqual(got, ["lib32-mesa", "lib32-nvidia-utils", "lib32-vulkan-intel"])

    def test_leftover_nvidia_on_intel(self):
        self.assertNotIn("lib32-nvidia-utils", st.lib32_missing({"mesa", "nvidia-utils"}, {"intel"}))

    def test_nouveau(self):
        self.assertIn("lib32-vulkan-nouveau", st.lib32_missing({"mesa", "vulkan-nouveau"}, {"nvidia"}))

    def test_nouveau_skipped_next_to_proprietary(self):
        got = st.lib32_missing({"mesa", "vulkan-nouveau", "nvidia-utils"}, {"nvidia"})
        self.assertNotIn("lib32-vulkan-nouveau", got)
        self.assertIn("lib32-nvidia-utils", got)

    def test_version_mismatch(self):
        got = st.version_mismatch({"nvidia-utils": "620.1-1", "lib32-nvidia-utils": "615.2-1"})
        self.assertEqual(len(got), 1)
        self.assertEqual(st.version_mismatch({"nvidia-utils": "620.1-1", "lib32-nvidia-utils": "620.1-2"}), [])

    def test_repo_of(self):
        sl = "chaotic-aur nvidia-580xx-utils 580.1-2\ncachyos nvidia-580xx-utils 580.1-1 [installed]\n"
        self.assertEqual(st.repo_of("nvidia-580xx-utils", "580.1-1", sl), "cachyos")

    def test_repo_of_same_driver_other_pkgrel(self):
        sl = "chaotic-aur nvidia-580xx-utils 580.196.11-2\n"
        self.assertEqual(st.repo_of("nvidia-580xx-utils", "580.196.11-1", sl), "chaotic-aur")
        self.assertIsNone(st.repo_of("nvidia-580xx-utils", "570.1-1", sl))

    def test_580xx_hybrid_laptop(self):
        got = st.lib32_missing({"mesa", "vulkan-intel", "nvidia-580xx-utils", "opencl-nvidia-580xx"}, {"intel", "nvidia"})
        self.assertEqual(
            got, ["lib32-mesa", "lib32-nvidia-580xx-utils", "lib32-opencl-nvidia-580xx", "lib32-vulkan-intel"]
        )

    def test_locale(self):
        self.assertTrue(st.locale_ok("C\nen_US.utf8\n"))
        self.assertFalse(st.locale_ok("C\nnl_BE.utf8\n"))


class InstallPlan(unittest.TestCase):
    def test_fresh_intel(self):
        plan = sp.install_plan(_status({"mesa", "vulkan-intel"}, ["intel"]))
        self.assertEqual(plan.steps[0].argv[-1], "enable-multilib")
        args = _install_args(plan)
        self.assertIn("steam", args)
        self.assertIn("lib32-vulkan-intel", args)
        self.assertIn("ttf-liberation", args)

    def test_multilib_on_and_steam_present(self):
        plan = sp.install_plan(_status({"mesa", "vulkan-intel", "steam"}, ["intel"], multilib=True))
        self.assertNotIn("enable-multilib", [a for s in plan.steps for a in s.argv])
        self.assertNotIn("steam", _install_args(plan))

    def test_580xx_follows_repo(self):
        plan = sp.install_plan(_status({"nvidia-580xx-utils"}, ["nvidia"], repo="chaotic-aur"))
        self.assertIn("chaotic-aur/lib32-nvidia-580xx-utils", _install_args(plan))

    def test_580xx_without_repo_is_blocked(self):
        self.assertEqual(sp.install_plan(_status({"nvidia-580xx-utils"}, ["nvidia"])).blocked, "580xx")

    def test_no_vulkan_driver_names_swrast(self):
        self.assertIn("lib32-vulkan-swrast", _install_args(sp.install_plan(_status({"mesa"}, ["other"]))))

    def test_unmatched_vulkan_driver_still_names_lib32_provider(self):
        # Virtio GPU with vulkan-nouveau installed: nothing matches, so a lib32 provider must still be named
        args = _install_args(sp.install_plan(_status({"mesa", "vulkan-nouveau"}, ["other"])))
        self.assertIn("lib32-vulkan-swrast", args)
        self.assertNotIn("vulkan-swrast", args)

    def test_locale_step(self):
        plan = sp.install_plan(_status({"mesa", "vulkan-intel"}, ["intel"], locale_ok=False))
        self.assertEqual(plan.steps[-1].argv[-1], "gen-locale")


class RemovePlan(unittest.TestCase):
    def test_removes_what_gtt_added(self):
        state = {"multilib", "pkg:steam", "pkg:lib32-mesa", "pkg:ttf-liberation"}
        plan = sp.remove_plan(_status({"steam"}, ["intel"], multilib=True, state=state))
        self.assertEqual(plan.steps[0].argv[3:], ["steam", "lib32-mesa", "ttf-liberation"])
        self.assertEqual(plan.steps[-1].argv[-1], "disable-multilib")

    def test_multilib_untouched_when_gtt_did_not_enable_it(self):
        plan = sp.remove_plan(_status({"steam"}, ["intel"], multilib=True, state={"pkg:steam"}))
        self.assertNotIn("disable-multilib", [a for s in plan.steps for a in s.argv])


class GameModePlans(unittest.TestCase):
    def _cmds(self, plan):
        return [" ".join(step.argv[1:]) if step.argv[0] == "pkexec" else " ".join(step.argv) for step in plan.steps]

    def test_kiro_with_ananicy_and_multilib(self):
        s = st.Status(multilib=True, ananicy_active=True)
        cmds = self._cmds(gm.install_plan(s))
        self.assertTrue(cmds[0].endswith("ananicy-off"))
        self.assertIn("install gamemode lib32-gamemode", cmds[1])
        self.assertTrue(cmds[-1].startswith("systemctl --user enable"))

    def test_plain_arch_without_multilib(self):
        cmds = self._cmds(gm.install_plan(st.Status()))
        self.assertFalse(any("ananicy" in c for c in cmds))
        self.assertTrue(cmds[0].endswith("install gamemode"))

    def test_remove_turns_ananicy_back_on_only_when_gtt_stopped_it(self):
        on = self._cmds(gm.remove_plan(st.Status(gamemode=True, gtt_state={"ananicy"})))
        self.assertTrue(on[-1].endswith("ananicy-on"))
        off = self._cmds(gm.remove_plan(st.Status(gamemode=True)))
        self.assertFalse(any("ananicy" in c for c in off))


class Games(unittest.TestCase):
    APP = Path(__file__).resolve().parents[1] / "usr/share" / 'gaming-tweak-tool'

    def test_keys_unique_and_categories_known(self):
        keys = [g.key for g in gg.GAMES]
        self.assertEqual(len(keys), len(set(keys)))
        known = {key for key, _heading in gg.CATEGORIES}
        for game in gg.GAMES:
            self.assertIn(game.category, known, game.key)

    def test_every_game_has_an_icon(self):
        for game in gg.GAMES:
            self.assertTrue((self.APP / "icons" / f"{game.key}.svg").is_file(), game.key)

    @staticmethod
    def _steam_game():
        return next(g for g in gg.GAMES if g.steam_id)

    def test_a_steam_game_is_no_package(self):
        game = self._steam_game()
        self.assertEqual((game.package, game.source), ("", ""))
        self.assertNotIn("", gg.all_packages())

    def test_steam_card_states(self):
        game = self._steam_game()
        self.assertEqual(gg.game_state(game, {}, set(), True).needs, gg.STEAM)
        ready = gg.game_state(game, {"steam": "1"}, set(), True)
        self.assertEqual((ready.installed, ready.needs), (False, ""))
        self.assertTrue(gg.game_state(game, {"steam": "1"}, set(), True, {game.steam_id}).installed)
        self.assertFalse(gg.game_state(game, {}, set(), True, {game.steam_id}).installed)

    def test_steam_games_in_every_library_once_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, extra = Path(tmp, "Steam"), Path(tmp, "disk")
            for folder in (root, extra):
                (folder / "steamapps").mkdir(parents=True)
            (root / "steamapps/libraryfolders.vdf").write_text(f'"0" {{ "path"\t\t"{extra}" }}')
            (root / "steamapps/appmanifest_1.acf").write_text('"StateFlags"\t\t"4"')
            (root / "steamapps/appmanifest_2.acf").write_text('"StateFlags"\t\t"1026"')
            (extra / "steamapps/appmanifest_11020.acf").write_text('"StateFlags"\t\t"6"')
            self.assertEqual(gg.steam_games([root]), {"1", "11020"})
            self.assertEqual(gg.steam_games([Path(tmp, "nowhere")]), set())

    def test_steam_itself_counts_as_a_change(self):
        with mock.patch.object(gg, "steam_games", return_value=set()):
            with mock.patch.object(gg.shutil, "which", return_value=None):
                before = gg.steam_state()
            with mock.patch.object(gg.shutil, "which", return_value="/usr/bin/steam"):
                self.assertNotEqual(gg.steam_state(), before)

    def test_a_steam_game_starts_without_gamemode(self):
        with mock.patch.object(gg.subprocess, "Popen") as popen:
            gg.play(self._steam_game(), True)
        self.assertEqual(popen.call_args.args[0], ["steam", "steam://rungameid/11020"])

    def test_every_game_is_on_the_allowlist(self):
        allowlist = Path(__file__).resolve().parents[1] / "usr/lib" / 'gaming-tweak-tool' / "allowlist"
        allowed = set(allowlist.read_text().split())
        self.assertFalse({g.package for g in gg.GAMES if g.package and not g.premium} - allowed)
        self.assertFalse({g.package for g in gg.GAMES if g.premium} & allowed)

    def test_free_episodes_only_from_the_known_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "raze")
            self.assertEqual(sw.missing(root), list(sw.EPISODES))
            for n, episode in enumerate(sw.EPISODES, 1):
                with self.assertRaises(ValueError):
                    sw.unpack(episode, b"something else", root)
                self.assertFalse((root / episode.folder).exists())
                inner, outer = io.BytesIO(), io.BytesIO()
                with zipfile.ZipFile(inner, "w") as z:
                    for name in episode.files:
                        z.writestr(name, name)
                with zipfile.ZipFile(outer, "w") as z:
                    z.writestr(episode.inner, inner.getvalue())
                known = dataclasses.replace(episode, sha256=hashlib.sha256(outer.getvalue()).hexdigest())
                sw.unpack(known, outer.getvalue(), root)
                self.assertEqual({p.name for p in (root / episode.folder).iterdir()}, set(episode.files))
                self.assertEqual(sw.missing(root), list(sw.EPISODES[n:]))

    def test_a_bought_game_counts_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "bought").mkdir()
            Path(tmp, "bought/sw.grp").touch()
            self.assertEqual([e.title for e in sw.missing(Path(tmp))], ["Duke Nukem 3D"])

    def test_each_free_game_has_its_own_start(self):
        raze = next(g for g in gg.GAMES if g.free_files)
        with mock.patch.object(gg.gtt_shareware, "missing", return_value=[]):
            games = gg.free_games(raze)
        self.assertEqual([gg.play_argv(g, False) for _title, g in games],
                         [["raze", "-gamegrp", "DUKE3D.GRP"], ["raze", "-gamegrp", "SW.GRP"]])
        with mock.patch.object(gg.gtt_shareware, "missing", return_value=list(sw.EPISODES)):
            self.assertEqual(gg.free_games(raze), [])
        self.assertEqual(gg.free_games(gg.GAMES[0]), [])

    def test_raze_is_installed_with_its_free_games(self):
        raze = next(g for g in gg.GAMES if g.free_files)
        self.assertEqual(raze.key, "raze")
        with mock.patch.object(gg.gtt_shareware, "missing", return_value=list(sw.EPISODES)):
            install, download = gg.install_plan(raze).steps
        self.assertIn("pkexec", install.argv)
        self.assertNotIn("pkexec", download.argv)
        with mock.patch.object(gg.gtt_shareware, "missing", return_value=[]):
            self.assertEqual(len(gg.install_plan(raze).steps), 1)

    def test_needs_files_always_says_where(self):
        for game in gg.GAMES:
            self.assertEqual(game.needs_files, bool(game.files_hint), game.key)

    def test_search_finds_by_name_and_keyword(self):
        self.assertEqual([g.key for g in gg.GAMES if "hedge" in gg.search_text(g)], ["hedgewars"])
        self.assertIn("luanti", [g.key for g in gg.GAMES if "minecraft" in gg.search_text(g)])

    def test_card_states(self):
        game = next(g for g in gg.GAMES if g.source == gg.CHAOTIC)
        self.assertEqual(gg.game_state(game, set(), set(), False).needs, gg.CHAOTIC)
        self.assertEqual(gg.game_state(game, set(), set(), True).needs, gg.AUR)
        self.assertTrue(gg.game_state(game, {game.package}, set(), False).installed)
        self.assertEqual(gg.game_state(game, set(), {game.package}, False).needs, "")

    def test_chaotic_detection(self):
        self.assertTrue(gg.chaotic_enabled("[chaotic-aur]\nInclude = x\n"))
        self.assertFalse(gg.chaotic_enabled("#[chaotic-aur]\n"))


class Theme(unittest.TestCase):
    def test_dark_suffix(self):
        self.assertEqual(th.parse_gtk_theme("Arc-Dark"), ("Arc", True))
        self.assertEqual(th.parse_gtk_theme("Arc"), ("Arc", False))
        self.assertEqual(th.parse_gtk_theme(None), (None, False))

    def test_plasma_dark_by_window_background(self):
        self.assertTrue(th.plasma_dark("[Colors:Window]\nBackgroundNormal=32,35,38\n"))
        self.assertFalse(th.plasma_dark("[Colors:Window]\nBackgroundNormal=239,240,241\n"))
        self.assertTrue(th.plasma_dark("[General]\nColorScheme=BreezeDark\n"))


class PlayWithGameMode(unittest.TestCase):
    def test_only_when_wanted_and_installed(self):
        game = next(g for g in gg.GAMES if g.key == "supertuxkart")
        with mock.patch.object(gg.shutil, "which", lambda _name: "/usr/bin/gamemoderun"):
            self.assertEqual(gg.play_argv(game, True), ["gamemoderun", "supertuxkart"])
            self.assertEqual(gg.play_argv(game, False), ["supertuxkart"])
        with mock.patch.object(gg.shutil, "which", lambda _name: None):
            self.assertEqual(gg.play_argv(game, True), ["supertuxkart"])


if __name__ == "__main__":
    unittest.main()

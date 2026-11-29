"""Unit tests for VIctory Engine Deck (NVIDIA RTX, AMD RDNA2+, AMD RX 580 No-Mesh-Shaders)."""

import os
import tempfile
import unittest
from pathlib import Path

from core import (
    DEFAULT_CACHE_DIR,
    DEFAULT_RX580_EXE,
    DEFAULT_RX580_FFX_DIR,
    LauncherConfig,
    PreloadProgress,
    build_command,
    build_victory_env,
    classify_gpu_engine,
    inspect_cache_status,
    query_system_ram,
    trim_working_set,
)
from deps import inspect_dependencies
from updater import LocalVersion, PRESERVE_NAMES, UpdateCheckResult


class EngineDeckTests(unittest.TestCase):
    def test_gpu_classification_covers_nvidia_rdna_and_rx580(self) -> None:
        self.assertEqual(classify_gpu_engine("NVIDIA GeForce RTX 3060"), ("nvidia", True))
        self.assertEqual(classify_gpu_engine("AMD Radeon RX 7600"), ("amd_rdna", True))
        self.assertEqual(classify_gpu_engine("AMD Radeon RX 9060 XT"), ("amd_rdna", True))
        self.assertEqual(classify_gpu_engine("AMD Radeon RX 580 2048SP"), ("amd_rx580", False))
        self.assertEqual(classify_gpu_engine("Radeon RX 570 Series"), ("amd_rx580", False))
        self.assertEqual(classify_gpu_engine("AMD Radeon RX 5700 XT"), ("amd_rx580", False))
        self.assertEqual(classify_gpu_engine("NVIDIA GeForce GTX 1070"), ("amd_rx580", False))

    def test_defaults_engine_switching_and_roundtrip(self) -> None:
        cfg = LauncherConfig()
        self.assertEqual(cfg.engine, "nvidia")
        self.assertEqual(cfg.mem_clean_interval_s, 40)
        self.assertEqual(cfg.dlss_preset, "k")

        cfg.set_engine("amd_rx580")
        self.assertEqual(cfg.preset, "rx580_ultra")
        self.assertEqual(cfg.active_exe(), str(DEFAULT_RX580_EXE))
        self.assertNotEqual(cfg.active_cache_dir(), str(DEFAULT_CACHE_DIR))

        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "deck.json"
            cfg.save(p)
            loaded = LauncherConfig.load(p)
            self.assertEqual(loaded.engine, "amd_rx580")
            self.assertEqual(loaded.mem_clean_interval_s, 40)

    def test_env_and_commands_for_all_three_engines(self) -> None:
        # 1. NVIDIA RTX v19 PGO
        nv = LauncherConfig(engine="nvidia")
        nv_env = build_victory_env(nv, base_env={"PATH": "C:\\Windows", "VICTORY_OLD": "x"})
        self.assertNotIn("VICTORY_OLD", nv_env)
        self.assertEqual(nv_env["VICTORY_DLSS"], "1")
        self.assertEqual(nv_env["VICTORY_DLSS_PRESET"], "k")
        self.assertEqual(nv_env["VICTORY_PORT_CONSTANTS"], "0")
        self.assertEqual(nv_env["VICTORY_WS_TRIM_COOLDOWN_S"], "40")
        self.assertEqual(build_command(nv, "shaders")[1], "shaders")
        self.assertEqual(build_command(nv, "warm")[1], "warm")
        self.assertEqual(build_command(nv, "preload")[1], "preload")

        # 2. AMD RDNA2+
        rdna = LauncherConfig()
        rdna.set_engine("amd_rdna")
        rdna_env = build_victory_env(rdna, base_env={})
        self.assertEqual(rdna_env["VICTORY_DLSS"], "0")
        self.assertEqual(rdna_env["VICTORY_PORT_CONSTANTS"], "1")
        self.assertEqual(rdna_env["VICTORY_WS_TRIM_COOLDOWN_S"], "40")

        # 3. AMD RX 580 (No Mesh Shaders)
        rx = LauncherConfig()
        rx.set_engine("amd_rx580")
        rx_env = build_victory_env(rx, base_env={})
        self.assertEqual(rx_env["VICTORY_MESH_FALLBACK"], "1")
        self.assertEqual(rx_env["VICTORY_WAVE32_HALVES"], "1")
        self.assertEqual(rx_env["VICTORY_GI_STANDIN"], "1")
        self.assertEqual(rx_env["VICTORY_FSR"], "ultra-performance")
        self.assertEqual(build_command(rx, "shaders")[1:3], ["translate", "--cache"])
        self.assertEqual(build_command(rx, "warm")[1:4], ["translate", "--cache", "--pipelines"])

    def test_rx580_binary_and_amd_signed_fidelityfx_are_staged(self) -> None:
        if not DEFAULT_RX580_EXE.exists():
            self.skipTest("Runtimes locais ainda não compilados neste checkout limpo")
        self.assertTrue((DEFAULT_RX580_EXE.parent / "D3D12" / "D3D12Core.dll").exists())
        self.assertTrue((DEFAULT_RX580_FFX_DIR / "amd_fidelityfx_upscaler_dx12.dll").exists())
        self.assertTrue((DEFAULT_RX580_FFX_DIR / "amd_fidelityfx_loader_dx12.dll").exists())

    def test_preload_parser_and_ram_trim(self) -> None:
        p = PreloadProgress(action="preload")
        p.feed("120 / 500 shaders")
        self.assertEqual((p.count, p.total), (120, 500))
        p.feed("Shaders preloaded in 1.5 min")
        self.assertTrue(p.finished)

        _, total, _, _ = query_system_ram()
        self.assertGreater(total, 1.0)
        res = trim_working_set([os.getpid()])
        self.assertTrue(res.ok)
        if DEFAULT_CACHE_DIR.exists():
            st = inspect_cache_status(str(DEFAULT_CACHE_DIR))
            self.assertTrue(st.is_warm)

    def test_dependencies_and_updater_metadata(self) -> None:
        cfg = LauncherConfig()
        # NVIDIA FSR 3 FrameGen must also export VICTORY_FIDELITYFX_DIR
        cfg.framegen = "fsr"
        nv_fg_env = build_victory_env(cfg, base_env={})
        self.assertEqual(nv_fg_env["VICTORY_FRAMEGEN_BACKEND"], "fsr")
        self.assertIn("VICTORY_FIDELITYFX_DIR", nv_fg_env)

        deps = inspect_dependencies(cfg)
        self.assertEqual(len(deps), 6)
        by_key = {d.key: d for d in deps}
        self.assertTrue(by_key["python_pkgs"].installed)
        if Path(cfg.victory_exe).exists():
            self.assertTrue(by_key["d3d12_sdk"].installed)
            self.assertTrue(by_key["runtime_v19"].installed)
        if DEFAULT_RX580_EXE.exists():
            self.assertTrue(by_key["amd_fsr"].installed)
            self.assertTrue(by_key["runtime_rx580"].installed)

        self.assertIn("launcher-v2-config.json", PRESERVE_NAMES)
        with tempfile.TemporaryDirectory() as td:
            vp = Path(td) / "version.json"
            LocalVersion(version="2.1.0", commit="12345678abcdef").save(vp)
            loaded = LocalVersion.load(vp)
            self.assertEqual(loaded.commit, "12345678abcdef")
        uc = UpdateCheckResult(ok=True, update_available=True, local_commit="aaaa1111", remote_commit="bbbb2222")
        self.assertEqual((uc.short_local, uc.short_remote), ("aaaa1111", "bbbb2222"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

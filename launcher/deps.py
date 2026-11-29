"""Dependency inspector and 1-click downloader for VIctory Engine Deck.
Fetches official runtime binaries & SDKs directly from GitHub Releases (luiksksk/public-changes-dedsec,
trustno1-coder/VIctory-NVIDIA, bymsec/victory-rx580), Microsoft NuGet, NVIDIA GitHub, and AMD GPUOpen
(never re-hosting proprietary DLLs or game assets inside the user's git repository)."""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from core import LauncherConfig, resolve_fidelityfx_dir, resolve_streamline_dir

GPUOPEN_FFX_MIRRORS = (
    "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/v2.4.0/Kits/FidelityFX/signedbin",
    "https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/raw/refs/tags/v2.4.0/Kits/FidelityFX/signedbin",
    "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/main/Kits/FidelityFX/signedbin",
)
AGILITY_NUGET_URL = "https://www.nuget.org/api/v2/package/Microsoft.Direct3D.D3D12/1.616.1"
UPSTREAM_NVIDIA_REPO = "trustno1-coder/VIctory-NVIDIA"
UPSTREAM_RX580_REPO = "bymsec/victory-rx580"


@dataclass
class DependencyItem:
    key: str
    name: str
    description: str
    installed: bool
    detail: str
    optional: bool = False


def _download_bytes(url: str, timeout: int = 120, headers: Optional[Dict[str, str]] = None) -> bytes:
    hdrs = {"User-Agent": "VIctory-Engine-Deck/2.1"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _fetch_latest_release_assets(repo: str, token: str = "") -> Tuple[str, List[Dict]]:
    """Returns `(tag_name, assets)` for the latest GitHub Release (including prereleases) with assets."""
    hdrs = {"Accept": "application/vnd.github+json"}
    if token.strip():
        hdrs["Authorization"] = f"Bearer {token.strip()}"
    try:
        raw = _download_bytes(f"https://api.github.com/repos/{repo}/releases?per_page=5", timeout=20, headers=hdrs)
        rels = json.loads(raw.decode("utf-8", errors="replace"))
        if isinstance(rels, list):
            for rel in rels:
                if not rel.get("draft") and rel.get("assets"):
                    return (str(rel.get("tag_name", "")), list(rel.get("assets", [])))
    except Exception:
        pass
    return ("", [])


def _is_valid_pe(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 10_000:
        return False
    try:
        with path.open("rb") as fh:
            return fh.read(2) == b"MZ"
    except OSError:
        return False


def inspect_dependencies(cfg: LauncherConfig) -> List[DependencyItem]:
    """Checks installation state of all required & optional dependencies."""
    items: List[DependencyItem] = []

    # 1. Python GUI package (Pillow)
    py_missing = []
    try:
        __import__("PIL")
    except Exception:
        py_missing.append("Pillow")
    items.append(
        DependencyItem(
            key="python_pkgs",
            name="Pacote Python (Pillow)",
            description="Necessário para renderizar a interface gráfica do launcher.",
            installed=not py_missing,
            detail="Instalado e ativo" if not py_missing else "Faltando: Pillow",
        )
    )

    # 2. Direct3D 12 Agility SDK (D3D12Core.dll)
    active_d3d = Path(cfg.active_exe()).parent / "D3D12" / "D3D12Core.dll"
    nv_d3d = Path(cfg.victory_exe).parent / "D3D12" / "D3D12Core.dll"
    rx_d3d = Path(cfg.rx580_exe).parent / "D3D12" / "D3D12Core.dll"
    d3d_ok = _is_valid_pe(active_d3d) and (_is_valid_pe(nv_d3d) or _is_valid_pe(rx_d3d))
    ref_d3d = active_d3d if active_d3d.exists() else (nv_d3d if nv_d3d.exists() else rx_d3d)
    d3d_mb = (ref_d3d.stat().st_size / (1024 * 1024)) if ref_d3d.exists() else 0.0
    items.append(
        DependencyItem(
            key="d3d12_sdk",
            name="Direct3D 12 Agility SDK (D3D12Core.dll)",
            description="Runtime DX12 moderno (Microsoft NuGet) obrigatório para SM 6.6.",
            installed=d3d_ok,
            detail=f"Instalado ({d3d_mb:.1f} MiB)" if d3d_ok else "Ausente — clique em BAIXAR",
        )
    )

    # 3. NVIDIA Streamline + DLSS 4
    sl_dir = resolve_streamline_dir(cfg)
    dlss_ok = _is_valid_pe(sl_dir / "nvngx_dlss.dll") and _is_valid_pe(sl_dir / "sl.interposer.dll")
    items.append(
        DependencyItem(
            key="nvidia_dlss",
            name="NVIDIA Streamline + DLSS 4 (RTX)",
            description="Upscaling DLSS Preset K oficial da NVIDIA (apenas placas RTX).",
            installed=dlss_ok,
            detail=f"Instalado em {sl_dir.name}" if dlss_ok else "Ausente (necessário p/ DLSS em RTX)",
            optional=(cfg.engine != "nvidia"),
        )
    )

    # 4. AMD FidelityFX SDK v2.4.0 (FSR Upscaler + FSR 3 FrameGen)
    ffx_dir = resolve_fidelityfx_dir(cfg)
    has_up = _is_valid_pe(ffx_dir / "amd_fidelityfx_upscaler_dx12.dll")
    has_fg = _is_valid_pe(ffx_dir / "amd_fidelityfx_framegeneration_dx12.dll")
    has_ld = _is_valid_pe(ffx_dir / "amd_fidelityfx_loader_dx12.dll")
    ffx_ok = has_up and has_fg and has_ld
    items.append(
        DependencyItem(
            key="amd_fsr",
            name="AMD FidelityFX SDK v2.4.0 (FSR + FG 2x)",
            description="DLLs oficiais AMD para FSR (RX 580 / RDNA2+) e FSR 3 Frame Gen (RTX/AMD).",
            installed=ffx_ok,
            detail="3/3 DLLs assinadas pela AMD prontas" if ffx_ok else "Ausente ou incompleto — clique em BAIXAR",
        )
    )

    # 5. Runtime VIctory (NVIDIA RTX & AMD RDNA2+)
    nv_exe = Path(cfg.victory_exe)
    nv_ok = _is_valid_pe(nv_exe)
    items.append(
        DependencyItem(
            key="runtime_v19",
            name="Runtime VIctory RTX / RDNA2+ (victory.exe)",
            description="Baixa pré-compilado oficial (VIctory-NVIDIA Release) em 1 clique.",
            installed=nv_ok,
            detail=f"Pronto ({nv_exe.stat().st_size / (1024 * 1024):.1f} MiB)" if nv_ok else "Ausente — clique em BAIXAR",
            optional=(cfg.engine == "amd_rx580"),
        )
    )

    # 6. Runtime AMD RX 580 (No Mesh Shaders)
    rx_exe = Path(cfg.rx580_exe)
    rx_ok = _is_valid_pe(rx_exe)
    items.append(
        DependencyItem(
            key="runtime_rx580",
            name="Runtime AMD RX 580 Sem Mesh (victory-rx580.exe)",
            description="Baixa pré-compilado oficial (bymsec/victory-rx580 Release) sem Mesh Shaders.",
            installed=rx_ok,
            detail=f"Pronto ({rx_exe.stat().st_size / (1024 * 1024):.1f} MiB)" if rx_ok else "Ausente — clique em BAIXAR",
            optional=(cfg.engine != "amd_rx580"),
        )
    )
    return items


def _install_d3d12(cfg: LauncherConfig, log: Callable[[str], None], cf: int) -> Tuple[bool, str]:
    nv_exe = Path(cfg.victory_exe)
    targets = {
        nv_exe.parent / "D3D12",
        Path(cfg.rx580_exe).parent / "D3D12",
        Path(cfg.amd_rdna_exe).parent / "D3D12",
    }
    if _is_valid_pe(nv_exe):
        log("Baixando Microsoft Direct3D 12 Agility SDK via victory.exe get-d3d12...")
        proc = subprocess.run(
            [str(nv_exe), "get-d3d12"],
            cwd=str(nv_exe.parent),
            creationflags=cf,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        src_dll = nv_exe.parent / "D3D12" / "D3D12Core.dll"
        if proc.returncode == 0 and _is_valid_pe(src_dll):
            for tdir in targets:
                tdir.mkdir(parents=True, exist_ok=True)
                dst_dll = tdir / "D3D12Core.dll"
                if dst_dll.resolve() != src_dll.resolve():
                    shutil.copy2(src_dll, dst_dll)
            return (True, "D3D12Core.dll instalado em todos os motores!")

    log("Baixando Agility SDK direto do NuGet oficial da Microsoft...")
    raw = _download_bytes(AGILITY_NUGET_URL, timeout=180)
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        core = next((n for n in zf.namelist() if n.lower().endswith("x64/d3d12core.dll")), None)
        if not core:
            return (False, "D3D12Core.dll não encontrado no pacote NuGet.")
        data = zf.read(core)
    if len(data) < 10_000 or data[:2] != b"MZ":
        return (False, "D3D12Core.dll baixado do NuGet está corrompido.")
    for tdir in targets:
        tdir.mkdir(parents=True, exist_ok=True)
        (tdir / "D3D12Core.dll").write_bytes(data)
    return (True, f"D3D12Core.dll ({len(data) / (1024 * 1024):.1f} MiB) instalado com sucesso!")


def _install_runtime_v19(cfg: LauncherConfig, log: Callable[[str], None], cf: int) -> Tuple[bool, str]:
    dst = Path(cfg.victory_exe)
    dst.parent.mkdir(parents=True, exist_ok=True)

    # 1. Try user's repo Release first, then official trustno1-coder/VIctory-NVIDIA Release
    for repo, tok in ((cfg.github_repo, cfg.github_token), (UPSTREAM_NVIDIA_REPO, "")):
        tag, assets = _fetch_latest_release_assets(repo, tok)
        match = next((a for a in assets if str(a.get("name", "")).lower() == "victory.exe"), None)
        if match and match.get("browser_download_url"):
            url = str(match["browser_download_url"])
            size_mb = int(match.get("size", 0)) / (1024 * 1024)
            log(f"Baixando victory.exe ({tag}, {size_mb:.1f} MiB) de {repo}...")
            data = _download_bytes(url, timeout=240)
            if len(data) > 500_000 and data[:2] == b"MZ":
                dst.write_bytes(data)
                log(f"Salvo em {dst} ({len(data) / (1024 * 1024):.1f} MiB)")
                if not _is_valid_pe(dst.parent / "D3D12" / "D3D12Core.dll"):
                    _install_d3d12(cfg, log, cf)
                return (True, f"victory.exe ({tag}) baixado e pronto!")

    return _compile_runtime_fallback("v19", log, cf)


def _install_runtime_rx580(cfg: LauncherConfig, log: Callable[[str], None], cf: int) -> Tuple[bool, str]:
    dst = Path(cfg.rx580_exe)
    dst.parent.mkdir(parents=True, exist_ok=True)

    # 1. Check direct victory-rx580.exe asset on user's own GitHub Release
    tag_u, assets_u = _fetch_latest_release_assets(cfg.github_repo, cfg.github_token)
    direct = next((a for a in assets_u if str(a.get("name", "")).lower() in ("victory-rx580.exe", "victory_rx580.exe")), None)
    if direct and direct.get("browser_download_url"):
        log(f"Baixando victory-rx580.exe ({tag_u}) de {cfg.github_repo}...")
        data = _download_bytes(str(direct["browser_download_url"]), timeout=240)
        if len(data) > 500_000 and data[:2] == b"MZ":
            dst.write_bytes(data)
            if not _is_valid_pe(dst.parent / "D3D12" / "D3D12Core.dll"):
                _install_d3d12(cfg, log, cf)
            return (True, f"victory-rx580.exe ({tag_u}) baixado e pronto!")

    # 2. Download official prebuilt RX 580 release ZIP from bymsec/victory-rx580 (zero Rust/VS needed!)
    tag, assets = _fetch_latest_release_assets(UPSTREAM_RX580_REPO)
    zip_asset = next((a for a in assets if str(a.get("name", "")).lower().endswith(".zip") and "rx580" in str(a.get("name", "")).lower()), None)
    if zip_asset and zip_asset.get("browser_download_url"):
        url = str(zip_asset["browser_download_url"])
        size_mb = int(zip_asset.get("size", 0)) / (1024 * 1024)
        log(f"Baixando pacote oficial RX 580 ({tag}, {size_mb:.1f} MiB) de {UPSTREAM_RX580_REPO}...")
        raw = _download_bytes(url, timeout=300)
        log("Extraindo victory-rx580.exe, D3D12Core.dll e DLLs FidelityFX...")
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            names = zf.namelist()
            exe_entry = next((n for n in names if n.lower().endswith("/victory.exe") or n.lower() == "victory.exe"), None)
            if not exe_entry:
                return (False, f"victory.exe não encontrado dentro de {zip_asset['name']}.")
            exe_bytes = zf.read(exe_entry)
            if len(exe_bytes) < 500_000 or exe_bytes[:2] != b"MZ":
                return (False, "Executável RX 580 extraído está inválido.")
            dst.write_bytes(exe_bytes)

            # Also stage bundled D3D12Core.dll right beside victory-rx580.exe
            d3d_entry = next((n for n in names if n.lower().endswith("d3d12core.dll")), None)
            if d3d_entry:
                d3d_dir = dst.parent / "D3D12"
                d3d_dir.mkdir(parents=True, exist_ok=True)
                (d3d_dir / "D3D12Core.dll").write_bytes(zf.read(d3d_entry))

            # Also stage bundled AMD FidelityFX upscaler & framegen DLLs if present
            ffx_dir = dst.parent / "fidelityfx"
            ffx_dir.mkdir(parents=True, exist_ok=True)
            for n in names:
                base = Path(n).name.lower()
                if base.startswith("amd_fidelityfx_") and base.endswith("_dx12.dll"):
                    out_dll = ffx_dir / base
                    if not _is_valid_pe(out_dll):
                        out_dll.write_bytes(zf.read(n))

        # Reset cached CLI detection for this path so build_command re-detects subcommands cleanly
        from core import _RX580_CLI_CACHE
        _RX580_CLI_CACHE.pop(str(dst), None)

        log(f"Salvo victory-rx580.exe ({len(exe_bytes) / (1024 * 1024):.1f} MiB) + D3D12Core.dll!")
        return (True, f"Runtime AMD RX 580 ({tag}) baixado e pronto!")

    return _compile_runtime_fallback("rx580", log, cf)


def _compile_runtime_fallback(mode: str, log: Callable[[str], None], cf: int) -> Tuple[bool, str]:
    app_root = Path(__file__).resolve().parent.parent
    builder = app_root / "ferramentas" / "compilar-v19-e-rx580.ps1"
    if not builder.exists():
        return (False, "Sem conexão com GitHub Releases e script ferramentas\\compilar-v19-e-rx580.ps1 não encontrado.")
    if not shutil.which("git") or not shutil.which("cargo"):
        return (False, "Release indisponível e Git/Rust (cargo) não encontrados para compilar localmente.")
    log(f"Release indisponível — iniciando compilação local via {builder.name} -Alvo {mode}...")
    proc = subprocess.Popen(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(builder), "-Alvo", mode],
        cwd=str(app_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=cf,
    )
    last_line = ""
    assert proc.stdout is not None
    for ln in proc.stdout:
        clean = ln.strip()
        if clean:
            last_line = clean
            log(clean[:110])
    rc = proc.wait()
    if rc == 0:
        return (True, f"Runtime {mode} compilado e instalado com sucesso!")
    return (False, f"Compilação {mode} falhou: {last_line or rc}")


def install_dependency(
    key: str,
    cfg: LauncherConfig,
    on_log: Optional[Callable[[str], None]] = None,
) -> Tuple[bool, str]:
    """Downloads or installs the requested dependency from its official upstream source."""
    log = on_log or (lambda _m: None)
    cf = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        if key == "python_pkgs":
            req_file = Path(__file__).resolve().parent / "requirements.txt"
            log("Instalando Pillow via pip...")
            args = [sys.executable, "-m", "pip", "install", "--upgrade", "--prefer-binary"]
            args += ["-r", str(req_file)] if req_file.exists() else ["Pillow"]
            proc = subprocess.run(args, creationflags=cf, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            if proc.returncode != 0:
                proc = subprocess.run(args[:5] + ["--user"] + args[5:], creationflags=cf, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
            if proc.returncode != 0:
                return (False, f"pip falhou: {(proc.stdout or '').strip()[-140:]}")
            return (True, "Pillow instalado com sucesso!")

        if key == "d3d12_sdk":
            return _install_d3d12(cfg, log, cf)

        if key == "nvidia_dlss":
            nv_exe = Path(cfg.victory_exe)
            if not _is_valid_pe(nv_exe):
                return (False, "Baixe o Runtime VIctory (victory.exe) primeiro para instalar o DLSS.")
            sl_dir = resolve_streamline_dir(cfg)
            sl_dir.mkdir(parents=True, exist_ok=True)
            log("Baixando NVIDIA Streamline + DLSS oficial (~70 MB) via victory.exe get-dlss...")
            env = dict(os.environ, VICTORY_STREAMLINE_DIR=str(sl_dir))
            proc = subprocess.run(
                [str(nv_exe), "get-dlss"],
                cwd=str(nv_exe.parent),
                env=env,
                creationflags=cf,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if proc.returncode != 0:
                return (False, f"victory get-dlss falhou: {(proc.stderr or proc.stdout).strip()[:160]}")
            return (True, "NVIDIA Streamline + DLSS baixados com sucesso!")

        if key == "amd_fsr":
            # Always stage into rx580's fidelityfx/ so all 3 engines resolve the exact same folder
            ffx_dir = Path(cfg.rx580_exe).parent / "fidelityfx"
            ffx_dir.mkdir(parents=True, exist_ok=True)
            dlls = [
                "amd_fidelityfx_loader_dx12.dll",
                "amd_fidelityfx_upscaler_dx12.dll",
                "amd_fidelityfx_framegeneration_dx12.dll",
            ]
            for name in dlls:
                dst = ffx_dir / name
                if _is_valid_pe(dst):
                    log(f"Já presente e válida: {name}")
                    continue
                log(f"Baixando {name} do GPUOpen FidelityFX SDK v2.4.0...")
                data = b""
                last_err: Optional[Exception] = None
                for base_url in GPUOPEN_FFX_MIRRORS:
                    try:
                        cand = _download_bytes(f"{base_url}/{name}", timeout=240)
                        if len(cand) > 10_000 and cand[:2] == b"MZ":
                            data = cand
                            break
                    except Exception as exc:
                        last_err = exc
                if not data:
                    detail = f" ({last_err})" if last_err else ""
                    return (False, f"Falha ao baixar {name} do GPUOpen{detail}.")
                dst.write_bytes(data)
                log(f"Salvo {name} ({len(data) / (1024 * 1024):.1f} MiB)")
            return (True, "AMD FidelityFX SDK v2.4.0 (3 DLLs oficiais) instalado!")

        if key == "runtime_v19":
            return _install_runtime_v19(cfg, log, cf)

        if key == "runtime_rx580":
            return _install_runtime_rx580(cfg, log, cf)

        return (False, f"Dependência desconhecida: {key}")
    except Exception as exc:
        return (False, f"Erro ao baixar {key}: {exc}")

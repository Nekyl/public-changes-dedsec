"""Dependency inspector and 1-click downloader for VIctory Engine Deck.
Fetches official runtime SDKs from Microsoft NuGet, NVIDIA GitHub, and AMD GPUOpen
(never re-hosting proprietary DLLs or game assets inside the user's git repository)."""

from __future__ import annotations

import io
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from core import LauncherConfig

GPUOPEN_FFX_MIRRORS = (
    "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/v2.4.0/Kits/FidelityFX/signedbin",
    "https://github.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/raw/refs/tags/v2.4.0/Kits/FidelityFX/signedbin",
    "https://raw.githubusercontent.com/GPUOpen-LibrariesAndSDKs/FidelityFX-SDK/main/Kits/FidelityFX/signedbin",
)
AGILITY_NUGET_URL = "https://www.nuget.org/api/v2/package/Microsoft.Direct3D.D3D12/1.616.1"


@dataclass
class DependencyItem:
    key: str
    name: str
    description: str
    installed: bool
    detail: str
    optional: bool = False


def _download_bytes(url: str, timeout: int = 90) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VIctory-Engine-Deck/2.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def resolve_fidelityfx_dir(cfg: LauncherConfig) -> Path:
    rx_dir = Path(cfg.rx580_exe).parent / "fidelityfx"
    if rx_dir.exists():
        return rx_dir
    nv_dir = Path(cfg.victory_exe).parent / "fidelityfx"
    return nv_dir


def resolve_streamline_dir(cfg: LauncherConfig) -> Path:
    from core import DEFAULT_STREAMLINE_DIR

    if DEFAULT_STREAMLINE_DIR.exists():
        return DEFAULT_STREAMLINE_DIR
    return Path(cfg.victory_exe).parent / "streamline"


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
    nv_d3d = Path(cfg.victory_exe).parent / "D3D12" / "D3D12Core.dll"
    rx_d3d = Path(cfg.rx580_exe).parent / "D3D12" / "D3D12Core.dll"
    d3d_ok = nv_d3d.exists() or rx_d3d.exists()
    d3d_mb = (nv_d3d.stat().st_size if nv_d3d.exists() else (rx_d3d.stat().st_size if rx_d3d.exists() else 0)) / (1024 * 1024)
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
    dlss_ok = (sl_dir / "nvngx_dlss.dll").exists() and (sl_dir / "sl.interposer.dll").exists()
    items.append(
        DependencyItem(
            key="nvidia_dlss",
            name="NVIDIA Streamline + DLSS 4 (RTX)",
            description="Upscaling DLSS Preset K oficial da NVIDIA (para placas RTX).",
            installed=dlss_ok,
            detail=f"Instalado em {sl_dir.name}" if dlss_ok else "Ausente (necessário p/ DLSS em RTX)",
            optional=True,
        )
    )

    # 4. AMD FidelityFX SDK v2.4.0 (FSR Upscaler + FSR 3 FrameGen)
    ffx_dir = resolve_fidelityfx_dir(cfg)
    has_up = (ffx_dir / "amd_fidelityfx_upscaler_dx12.dll").exists()
    has_fg = (ffx_dir / "amd_fidelityfx_framegeneration_dx12.dll").exists()
    has_ld = (ffx_dir / "amd_fidelityfx_loader_dx12.dll").exists()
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

    # 5. Runtime v19 PGO (NVIDIA RTX & AMD RDNA2+)
    nv_exe = Path(cfg.victory_exe)
    items.append(
        DependencyItem(
            key="runtime_v19",
            name="Runtime VIctory v19 PGO (victory.exe)",
            description="Binário principal com HUD F3, CardCpu::Lazy e cache NVMe (RTX / RDNA2+).",
            installed=nv_exe.exists(),
            detail=f"Pronto ({nv_exe.stat().st_size / (1024*1024):.1f} MiB)" if nv_exe.exists() else "Ausente — compile via script ou baixe da Release",
        )
    )

    # 6. Runtime AMD RX 580 (No Mesh Shaders)
    rx_exe = Path(cfg.rx580_exe)
    items.append(
        DependencyItem(
            key="runtime_rx580",
            name="Runtime AMD RX 580 Sem Mesh (victory-rx580.exe)",
            description="Emulação Compute+VS de Mesh Shaders + Wave64 (RX 580 / RDNA1 / GTX 10).",
            installed=rx_exe.exists(),
            detail=f"Pronto ({rx_exe.stat().st_size / (1024*1024):.1f} MiB)" if rx_exe.exists() else "Ausente — compile via script ou baixe da Release",
            optional=True,
        )
    )
    return items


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
            nv_exe = Path(cfg.victory_exe)
            nv_d3d_dir = nv_exe.parent / "D3D12"
            rx_d3d_dir = Path(cfg.rx580_exe).parent / "D3D12"
            if nv_exe.exists():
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
                if proc.returncode == 0 and (nv_d3d_dir / "D3D12Core.dll").exists():
                    rx_d3d_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(nv_d3d_dir / "D3D12Core.dll", rx_d3d_dir / "D3D12Core.dll")
                    return (True, "D3D12Core.dll instalado em v19 e RX 580!")
            log("Baixando Agility SDK direto do NuGet oficial da Microsoft...")
            raw = _download_bytes(AGILITY_NUGET_URL, timeout=120)
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                core = next((n for n in zf.namelist() if n.lower().endswith("x64/d3d12core.dll")), None)
                if not core:
                    return (False, "D3D12Core.dll não encontrado no pacote NuGet.")
                data = zf.read(core)
            for target_dir in (nv_d3d_dir, rx_d3d_dir):
                target_dir.mkdir(parents=True, exist_ok=True)
                (target_dir / "D3D12Core.dll").write_bytes(data)
            return (True, f"D3D12Core.dll ({len(data) / (1024*1024):.1f} MiB) instalado com sucesso!")

        if key == "nvidia_dlss":
            nv_exe = Path(cfg.victory_exe)
            if not nv_exe.exists():
                return (False, "Instale ou compile victory.exe (v19) primeiro para usar `victory get-dlss`.")
            sl_dir = resolve_streamline_dir(cfg)
            sl_dir.mkdir(parents=True, exist_ok=True)
            log("Baixando NVIDIA Streamline + DLSS oficial (~70 MB) via victory.exe get-dlss...")
            env = dict(**__import__("os").environ, VICTORY_STREAMLINE_DIR=str(sl_dir))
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
            ffx_dir = resolve_fidelityfx_dir(cfg)
            ffx_dir.mkdir(parents=True, exist_ok=True)
            dlls = [
                "amd_fidelityfx_loader_dx12.dll",
                "amd_fidelityfx_upscaler_dx12.dll",
                "amd_fidelityfx_framegeneration_dx12.dll",
            ]
            for name in dlls:
                dst = ffx_dir / name
                if dst.exists() and dst.stat().st_size > 10_000:
                    try:
                        with dst.open("rb") as fh:
                            if fh.read(2) == b"MZ":
                                log(f"Já presente e válida: {name}")
                                continue
                    except OSError:
                        pass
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

        if key in ("runtime_v19", "runtime_rx580"):
            app_root = Path(__file__).resolve().parent.parent
            builder = app_root / "ferramentas" / "compilar-v19-e-rx580.ps1"
            mode = "v19" if key == "runtime_v19" else "rx580"
            if builder.exists():
                log(f"Iniciando compilação local via {builder.name} -Alvo {mode}...")
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(builder), "-Alvo", mode],
                    cwd=str(app_root),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if proc.returncode == 0:
                    return (True, f"Runtime {mode} compilado e instalado com sucesso!")
                tail = (proc.stderr or proc.stdout or "").strip().splitlines()
                return (False, f"Compilação {mode} falhou: {tail[-1] if tail else proc.returncode}")
            return (False, f"Script ferramentas\\compilar-v19-e-rx580.ps1 não encontrado.")

        return (False, f"Dependência desconhecida: {key}")
    except Exception as exc:
        return (False, f"Erro ao baixar {key}: {exc}")

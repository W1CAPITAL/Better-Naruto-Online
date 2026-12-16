"""Build the Windows-only postprocessor using VS C++ and Windows SDK."""
from pathlib import Path
import hashlib
import os
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REVISION = "a21ffb8f6c13233ba336352bdff293894c706575"
BASE = f"https://raw.githubusercontent.com/GPUOpen-Effects/FidelityFX-FSR/{REVISION}/ffx-fsr/"
HEADERS = {
    "ffx_a.h": "f60e2722fcd13989523b9164d776ab382b3692791767f3bf8bb19967f763f3fb",
    "ffx_fsr1.h": "93c3922362ea7fc99cbcc698ca30c98de4f8c246d1fbb0b09e015ddef38ce3a5",
}


def main():
    build = ROOT / "build" / "gpu"
    out = ROOT / "assets" / "video"
    for folder in (build, out):
        folder.mkdir(parents=True, exist_ok=True)
    # Raw RGBA atlas for the optional D3D toolbar, 4 columns by 12 rows.
    from PIL import Image
    with (out / "emblems.rgba").open("wb") as stream:
        for stem in ("hud", "sistemas", "eventos"):
            with Image.open(ROOT / "art" / "sprites" / (stem+".webp")) as sheet:
                if sheet.size != (768, 768):
                    raise ValueError(stem)
                stream.write(sheet.convert("RGBA").tobytes())
    for name, digest in HEADERS.items():
        header = build / name
        if not header.exists():
            with urllib.request.urlopen(BASE + name, timeout=45) as reply:
                data = reply.read(500000)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(name)
            header.write_bytes(data)
        if hashlib.sha256(header.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
    (out / "AMD-FSR.txt").write_text((ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8"), encoding="utf-8")
    finder = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft Visual Studio/Installer/vswhere.exe"
    base = subprocess.check_output([finder, "-latest", "-products", "*", "-requires",
                                   "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                                   "-property", "installationPath"], text=True).strip()
    env = Path(base) / "Common7/Tools/VsDevCmd.bat"
    if not env.exists():
        raise SystemExit("Visual Studio com C++ x64 e Windows SDK é necessário.")
    cmds = [f'@call "{env}" -arch=x64 -host_arch=x64 >nul || exit /b 1']
    for entry in ("fullscreenVS", "picture", "enlarge", "sharpen", "vectors", "midpoint", "changed"):
        profile = "vs_5_0" if entry == "fullscreenVS" else "ps_5_0"
        flag = "/DAMD_PASS=1" if entry in ("enlarge", "sharpen") else ""
        cmds.append(f'fxc /nologo /O3 /T {profile} /E {entry} {flag} /I "{build}" '
                    f'/Fo "{out / entry}.cso" "{ROOT / "video/passes.hlsl"}" || exit /b 1')
    for entry,profile in (('locateUI','cs_5_0'),('buttonVS','vs_5_0'),('buttonPS','ps_5_0')):
        flag='/DSEARCH_UI=1' if entry=='locateUI' else ''
        cmds.append(f'fxc /nologo /O3 /T {profile} /E {entry} {flag} '
                    f'/Fo "{out / entry}.cso" "{ROOT / "video/buttons.hlsl"}" || exit /b 1')
    cmds.append('cl /nologo /std:c++20 /permissive- /O2 /EHsc /MT /utf-8 '
                f'"{ROOT / "video/display.cpp"}" /Fe:"{out / "BnoDisplay.exe"}" '
                '/link d3d11.lib dxgi.lib user32.lib gdi32.lib ole32.lib windowsapp.lib winmm.lib || exit /b 1')
    (build / "make.cmd").write_text("\n".join(cmds) + "\n", encoding="mbcs")
    subprocess.run(["cmd.exe","/d","/c","make.cmd"], cwd=build, check=True)
    subprocess.run([out / "BnoDisplay.exe", "--test"], check=True, timeout=45)


if __name__ == "__main__":
    main()

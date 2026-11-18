"""Produce a clean Windows runnable bundle only; never run Inno Setup.

Release config is used as the source of identity and trusted verification key.
The requested build version temporarily overrides update_config.py only while
PyInstaller collects modules; the original source is restored in all cases.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging"))
from build_windows import dependency

def parsed_version(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError("Geçersiz sürüm: 1.0.0 veya 1.0.0.0 biçimini kullanın.")
    numbers = tuple(map(int, value.split(".")))
    if any(number > 65535 for number in numbers):
        raise ValueError("Windows sürüm bileşenleri 65535 değerini aşamaz.")
    return numbers + (0,) * (4 - len(numbers))

def version_resource(value):
    numbers = parsed_version(value)
    return (
        "VSVersionInfo(\n"
        "  ffi=FixedFileInfo(filevers=%r, prodvers=%r, mask=0x3f,\n"
        "    flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)),\n"
        "  kids=[StringFileInfo([StringTable('040904B0', [\n"
        "    StringStruct('FileDescription','Playlist Studio'),\n"
        "    StringStruct('FileVersion',%r),\n"
        "    StringStruct('InternalName','PlaylistStudio'),\n"
        "    StringStruct('OriginalFilename','PlaylistStudio.exe'),\n"
        "    StringStruct('ProductName','Playlist Studio'),\n"
        "    StringStruct('ProductVersion',%r)\n"
        "  ])]), VarFileInfo([VarStruct('Translation',[1033,1200])])])\n"
    ) % (numbers, numbers, value, value)

def validate_output(directory):
    exe = directory / "PlaylistStudio.exe"
    if not exe.is_file():
        raise RuntimeError("Ana uygulama EXE dosyası oluşturulmadı.")
    banned = {"credentials.json", "token.json", "token_preview.json",
              "settings.json", "session.dpapi"}
    for file in directory.rglob("*"):
        if file.is_file() and (file.name.lower() in banned or
            file.suffix.lower() in {".db", ".sqlite3", ".wal", ".shm"} or
            file.name.lower().endswith(("-wal", "-shm"))):
            raise RuntimeError("Derleme içinde kişisel veri olabilir: " + file.name)
    return exe

def smoke_frozen(bundle, expected_version, scratch):
    """Verify the staged EXE starts with disposable local data before replacing dist."""
    exe = bundle / "PlaylistStudio.exe"
    result_file = scratch / "startup-result.json"
    data_dir = scratch / "smoke-data"
    env = dict(os.environ, LOCALAPPDATA=str(scratch / "smoke-profile"),
               PYTHONUTF8="1")
    result = subprocess.run(
        [str(exe), "--data-dir", str(data_dir), "--smoke-test", str(result_file)],
        cwd=scratch, env=env, capture_output=True, timeout=120)
    if result.returncode or not result_file.is_file():
        raise RuntimeError("Derlenen uygulama izole açılış testini geçemedi.")
    report = json.loads(result_file.read_text(encoding="utf-8"))
    if report.get("status") != "ok" or report.get("version") != expected_version:
        raise RuntimeError("EXE açılış sürümü istenen -Version ile eşleşmiyor.")

def build(value):
    parsed_version(value)
    config = json.loads((ROOT / "release-config.json").read_text(encoding="utf-8"))
    if config.get("asset_prefix") != "PlaylistStudio":
        raise RuntimeError("Derleme yalnız Playlist Studio için kullanılabilir.")
    source = ROOT / "update_config.py"
    original = source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="playlist-studio-freeze-") as temp:
        scratch = Path(temp)
        resource = scratch / "version-info.txt"
        resource.write_text(version_resource(value), encoding="utf-8")
        staged = scratch / "dist"
        config = dict(config, version=value)
        # dependency() is the existing optional dependency-bundle preparation.
        # It neither builds an installer nor writes a signing key.
        dependency()
        try:
            source.write_text("CONFIG = " + repr(config) + "\n", encoding="utf-8")
            cmd = [
                sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                "--onedir", "--windowed", "--name", "PlaylistStudio",
                "--contents-directory", ".", "--version-file", str(resource),
                "--icon", str(ROOT / "assets" / "playlist-studio.ico"),
                "--add-data", str(ROOT / "assets") + os.pathsep + "assets",
                "--distpath", str(staged),
                "--workpath", str(scratch / "work"),
                "--specpath", str(scratch / "spec"), str(ROOT / "app.py"),
            ]
            subprocess.run(cmd, cwd=ROOT, check=True)
        finally:
            source.write_bytes(original)
        bundle = staged / "PlaylistStudio"
        validate_output(bundle)
        smoke_frozen(bundle, value, scratch)
        destination = ROOT / "dist"
        # Only replace the generated bundle after a successful freeze.
        if destination.exists():
            if not destination.is_dir() or destination.is_symlink():
                raise RuntimeError("dist klasörü güvenli şekilde temizlenemedi.")
            shutil.rmtree(destination)
        shutil.move(str(bundle), str(destination))
        validate_output(destination)
        print("Windows application bundle:", destination / "PlaylistStudio.exe")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    try:
        build(args.version)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit("Windows EXE derlemesi başarısız: " + str(exc)) from exc

if __name__ == "__main__":
    main()

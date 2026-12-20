"""Package the pinned #89 artifact, or a fresh native build, for USB use.
No connection to a car, no credentials from the car, no public release creation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent.parent
BASE = "27e20329fc8a6df6715825f22ce5800f06d94bf4"
ARTIFACT_SHA256 = "c454a9e8c2c88093739f79ffc7968c448aa506cfcacd5004f2b4738a428407f9"
RELEASE_SHA256 = "793f5c2e52e60ff9a136d98081cee19814d1942316956a8a9bbdb532feb4cdb0"
RELEASE_ROOT = "NBT-AndroidAuto-Installer-2026.12.14.48-be19f03d-python/payload/slot/"
PINNED_VERSION = "2026.12.16.89-27e20329+USB-REPACK"
PEMS = ("cert.pem", "key.pem", "ca.pem")
REQUIRED = ("nbt_cluster", "nbt_decoder", "nbt_carplay", "libnbt_a2i_shim.so",
            "native_service", "oneplus_native", "libNbtAndroidAutoMain.so")


def check_hash(path, wanted):
    if hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
        raise ValueError(f"SHA-256 mismatch: {path.name}")


def extract_identity(path, destination):
    check_hash(path, RELEASE_SHA256)
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        for name in PEMS:
            (destination / name).write_bytes(z.read(RELEASE_ROOT + name))


def extract_artifact(path, destination):
    check_hash(path, ARTIFACT_SHA256)
    with zipfile.ZipFile(path) as z:
        for member in z.infolist():
            p = Path(member.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in member.filename:
                raise ValueError("Unsafe ZIP member")
        z.extractall(destination)
    return destination / "qnx-build-20261216T192100"


def run(*args):
    subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, check=True)


def package(args):
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="f07-usb-") as tmp:
        tmp = Path(tmp)
        pinned = args.artifact_zip is not None
        build = extract_artifact(args.artifact_zip, tmp) if pinned else args.built_dir.resolve()
        usb = tmp / "usb"
        shutil.copytree(build / "programs", usb / "programs")
        shutil.copytree(build / "plugin-resources", usb / "plugin-resources")
        for name in ("nbt_wifi", "nbt_iapgate"):
            (usb / "programs" / name).unlink(missing_ok=True)
        for name in REQUIRED:
            if not (usb / "programs" / name).is_file():
                raise ValueError("Build missing required program: " + name)
        pem = tmp / "pem"
        extract_identity(args.release_zip, pem)
        version = PINNED_VERSION if pinned else args.version
        if not version:
            raise ValueError("--version is required for a fresh native build")
        run(ROOT / "installer/make_payload.py", version, "--built", usb, "--pem-dir", pem)
        payload = ROOT / "installer/payload"
        manifest = json.loads((payload / "manifest.json").read_text(encoding="utf-8"))
        if manifest["layout"] != "slots" or manifest["version"] != version:
            raise ValueError("Unexpected payload metadata")
        for e in manifest["files"]:
            p = payload / e["source"]
            check_hash(p, e["sha256"])
            if p.stat().st_size != e["size"]:
                raise ValueError("Unexpected payload size")
        for name in ("nbt_wifi", "nbt_iapgate"):
            if (payload / "slot" / name).exists():
                raise ValueError("Local Wi-Fi accidentally included")
        run(ROOT / "installer/test_installer_guard.py")
        if pinned:
            run(ROOT / "installer/check_test89.py")
            run(ROOT / "installer/test_precheck.py")
        commit = os.environ.get("GITHUB_SHA", "local").strip()
        suffix = commit[:8]
        name = f"NBT-F07-{'Test89' if pinned else 'Native'}-USB-{suffix}"
        folder = tmp / name
        folder.mkdir()
        for file in ["nbt_aa_installer.py", "requirements.txt", "README.md", "test_installer_guard.py"]:
            shutil.copy2(ROOT / "installer" / file, folder / file)
        if pinned:
            for file in ["check_test89.py", "test_precheck.py"]:
                shutil.copy2(ROOT / "installer" / file, folder / file)
        for file in ["LICENSE", "LICENSE-GPL-3.0.txt", "NOTICE.md"]:
            shutil.copy2(ROOT / file, folder / file)
        shutil.copy2(ROOT / "docs/F07-TEST89-USB.md", folder / "F07-TEST89-USB.md")
        shutil.copytree(payload, folder / "payload")
        repo = os.environ.get("GITHUB_REPOSITORY", "redcastleiron/nbt-aacp")
        source = BASE if pinned else commit
        (folder / "BUILD_INFO.txt").write_text(
            f"Mode: {'pinned upstream #89 repack (no native compilation)' if pinned else 'fresh native QNX build'}\n"
            f"Package version: {version}\n"
            f"Packaging source: https://github.com/{repo}/tree/{commit}\n"
            f"Native source: https://github.com/{'valinet/nbt-aacp' if pinned else repo}/tree/{source}\n"
            "USB package; local Wi-Fi mode excluded. Noncommercial personal testing only.\n"
            "Offline validation only; no vehicle test. Preserve the existing proven slot.\n",
            encoding="utf-8")
        (folder / "READ_FIRST.txt").write_text(
            "Do not install before checking the existing vehicle and recovery plan.\n"
            + ("First run: py check_test89.py ; next, ENET read-only verification: py check_test89.py --vehicle\n"
               if pinned else "Fresh native build: the Test89-specific checker is intentionally not included. Review slot compatibility separately.\n")
            + "Do not use Uninstall to switch versions. Park the car and ensure stable power.\n"
              "The old Korean custom speed-camera and diagnostic functions are not merged.\n"
              "No vehicle connection, reboot or road test has been carried out by CI.\n",
            encoding="utf-8")
        result = out / (name + ".zip")
        with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(folder.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(tmp).as_posix())
        with zipfile.ZipFile(result) as z:
            if z.testzip() is not None:
                raise ValueError("Corrupted output ZIP")
            for e in manifest["files"]:
                data = z.read(name + "/payload/" + e["source"])
                if len(data) != e["size"] or hashlib.sha256(data).hexdigest() != e["sha256"]:
                    raise ValueError("ZIP payload verification failed")
        (out / "SHA256SUMS.txt").write_text(
            hashlib.sha256(result.read_bytes()).hexdigest() + "  " + result.name + "\n", encoding="ascii")
        print(f"Verified {len(manifest['files'])} files: {result}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--artifact-zip", type=Path)
    modes.add_argument("--built-dir", type=Path)
    modes.add_argument("--prepare-pem", type=Path)
    parser.add_argument("--release-zip", type=Path, required=True)
    parser.add_argument("--version")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist-f07")
    args = parser.parse_args()
    if args.prepare_pem:
        extract_identity(args.release_zip, args.prepare_pem)
    else:
        package(args)


if __name__ == "__main__":
    main()

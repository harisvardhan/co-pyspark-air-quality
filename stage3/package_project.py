"""Package all project stages without altering the Stage 2 archive or checksums."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(destination):
    destination = destination.resolve()
    if destination.exists():
        raise FileExistsError(f"Preserving existing archive: {destination}; use a new --output name")
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError("Write the archive outside the project directory")
    preserved = json.loads((ROOT / "stage3/stage2_preservation.json").read_text())
    for name, digest in preserved.items():
        if sha(ROOT / name) != digest:
            raise ValueError(f"Stage 2 file changed: {name}")
    excluded = {"__pycache__", ".git", ".pytest_cache", "artifacts", "spark-warehouse"}
    files = [p for p in sorted(ROOT.rglob("*")) if p.is_file()
             and not any(part in excluded or part.startswith(".venv") for part in p.relative_to(ROOT).parts)
             and p.relative_to(ROOT).as_posix() != "stage3/PACKAGE_CHECKSUMS.sha256"]
    # Include the final manifest inside the ZIP only. Preserve the historical
    # root CHECKSUMS.sha256 and all original Stage 2 files on disk.
    manifest = "".join(f"{sha(p)}  {p.relative_to(ROOT).as_posix()}\n" for p in files)
    with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo((Path(ROOT.name) / p.relative_to(ROOT)).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, p.read_bytes())
        info = zipfile.ZipInfo(f"{ROOT.name}/stage3/PACKAGE_CHECKSUMS.sha256", (2026, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, manifest)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP integrity check failed")
        for line in manifest.splitlines():
            expected, name = line.split("  ", 1)
            if hashlib.sha256(z.read(f"{ROOT.name}/{name}")).hexdigest() != expected:
                raise ValueError(f"Packaged checksum mismatch: {name}")
    print(json.dumps({"archive": str(destination), "files_verified": len(files), "bytes": destination.stat().st_size, "sha256": sha(destination), "stage2_files_unchanged": len(preserved)}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT.parent / "CO_PySpark_Project_Stage3.zip")
    package(parser.parse_args().output)

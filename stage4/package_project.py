"""Build a separate Stage 4 ZIP, preserving prior archives and checksums."""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package(destination):
    destination=destination.resolve()
    if destination.exists() or ROOT in destination.parents:
        raise ValueError('Choose a new ZIP name outside the project directory')
    snapshot=json.loads((ROOT/'stage4/prior_preservation.json').read_text())
    for name,digest in snapshot.items():
        if sha(ROOT/name)!=digest:raise ValueError(f'Prior artifact changed: {name}')
    files=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and not any(s in ['__pycache__','.git','.plot_cache','artifacts','spark-warehouse'] or s.startswith('.venv') for s in p.relative_to(ROOT).parts)]
    manifest=''.join(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in files)
    with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info=zipfile.ZipInfo(f'{ROOT.name}/{p.relative_to(ROOT).as_posix()}',(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,p.read_bytes())
        z.writestr(f'{ROOT.name}/stage4/PACKAGE_CHECKSUMS.sha256',manifest)
    with zipfile.ZipFile(destination) as z:
        assert z.testzip() is None
        for line in manifest.splitlines():
            digest,name=line.split('  ',1)
            assert hashlib.sha256(z.read(f'{ROOT.name}/{name}')).hexdigest()==digest
    print(json.dumps({'path':str(destination),'files_verified':len(files),'bytes':destination.stat().st_size,'sha256':sha(destination),'prior_files_unchanged':len(snapshot)},indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT.parent/'CO_PySpark_Project_Stage4.zip');package(p.parse_args().output)

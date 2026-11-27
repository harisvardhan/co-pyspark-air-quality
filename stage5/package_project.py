"""Package preserved project evidence and Stage 5; never replace an existing ZIP."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import zipfile

S = Path(__file__).resolve().parent
R = S.parent

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(name):
    if Path(name).name != name or not name.endswith('.zip'):
        raise ValueError('Use a ZIP filename, without directory components.')
    target = S/name
    if target.exists():
        raise FileExistsError(f'Preserving {target}; choose --name with a new filename.')
    prior = json.loads((S/'evidence/prior_preservation.json').read_text())
    for relative, expected in prior.items():
        assert sha(R/relative) == expected, relative
    for proof in ['scientific_verification', 'deliverable_validation']:
        assert json.loads((S/f'evidence/{proof}.json').read_text())['status'] == 'PASS'
    files = {R/p for p in prior}
    external = {'FILE_INVENTORY.csv', 'PACKAGE_SHA256.txt', 'evidence/package_validation.json'}
    for path in S.rglob('*'):
        rel = path.relative_to(S)
        if not path.is_file() or any(p in {'.cache', '__pycache__'} for p in rel.parts):
            continue
        if rel.as_posix() in external or path.suffix == '.zip':
            continue
        files.add(path)
    rows = [{'path': p.relative_to(R).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(files)]
    inventory = S/'FILE_INVENTORY.csv'
    with inventory.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['path', 'bytes', 'sha256'])
        writer.writeheader()
        writer.writerows(rows)
    files.add(inventory)
    with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(files):
            z.write(p, (Path(R.name)/p.relative_to(R)).as_posix())
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        for row in rows:
            archived = z.read(f"{R.name}/{row['path']}")
            assert len(archived) == row['bytes']
            assert hashlib.sha256(archived).hexdigest() == row['sha256'], row['path']
    for relative, expected in prior.items():
        assert sha(R/relative) == expected, relative
    checksum = sha(target)
    (S/'PACKAGE_SHA256.txt').write_text(f'{checksum}  {name}\n')
    result = {'status': 'PASS', 'archive': name, 'bytes': target.stat().st_size,
              'sha256': checksum, 'archive_members': len(files),
              'prior_artifacts_preserved_and_included': len(prior),
              'all_member_checksums_verified': True,
              'excluded': ['virtual environments', 'caches', 'temporary Spark directories',
                           'older whole-project ZIPs', 'this ZIP and external packaging status']}
    (S/'evidence/package_validation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='CO_PySpark_Project_Final.zip')
    main(parser.parse_args().name)

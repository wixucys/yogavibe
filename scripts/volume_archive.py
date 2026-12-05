"""Runs inside a disposable backend image with stopped service volumes attached."""
import os
import hashlib
import json
from pathlib import Path
import sys
import tarfile
import time

os.umask(0o077)
mode, provider = sys.argv[1:]
roots = {'database': Path('/app/data'), 'uploads': Path('/app/app/data/uploads')}
if provider == 's3':
    roots['minio'] = Path('/data')
archive = Path('/backup/volumes.tar')
manifest = Path('/backup/manifest.json')
started = time.monotonic()
if mode == 'backup':
    if archive.exists() or manifest.exists():
        raise SystemExit('Backup directory already contains a backup; use a new directory')
    for root in roots.values():
        if not root.is_dir():
            raise SystemExit(f'Missing volume: {root}')
        if any(p.is_symlink() for p in root.rglob('*')):
            raise SystemExit('Symlinks are not supported')
    with tarfile.open(archive, 'w') as tar:
        for name, root in roots.items():
            tar.add(root, arcname=name)
    digest = hashlib.file_digest(archive.open('rb'), 'sha256').hexdigest()
    manifest.write_text(json.dumps({'format': 1, 'provider': provider, 'sha256': digest,
                                    'roots': list(roots), 'bytes': archive.stat().st_size}, indent=2))
else:
    info = json.loads(manifest.read_text())
    digest = hashlib.file_digest(archive.open('rb'), 'sha256').hexdigest()
    if info != {**info, 'format': 1, 'provider': provider, 'sha256': digest, 'roots': list(roots)}:
        raise SystemExit('Backup format, provider or checksum mismatch')
    if any(p.is_file() or p.is_symlink() for root in roots.values() for p in root.rglob('*')):
        raise SystemExit('Restore requires empty destination volumes; existing data is never overwritten')
    with tarfile.open(archive) as tar:
        members = tar.getmembers()
        for member in members:
            parts = Path(member.name).parts
            if not parts or parts[0] not in roots or '..' in parts or Path(member.name).is_absolute():
                raise SystemExit('Unsafe archive path')
            if not (member.isdir() or member.isfile()):
                raise SystemExit('Only regular files and directories are supported')
        # Validate all members before creating anything; never use extractall.
        for member in members:
            parts = Path(member.name).parts
            destination = roots[parts[0]].joinpath(*parts[1:])
            if member.isdir():
                destination.mkdir(parents=True, exist_ok=True)
            else:
                destination.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source, destination.open('xb') as target:
                    import shutil
                    shutil.copyfileobj(source, target)
print(json.dumps({'operation': mode, 'provider': provider, 'seconds': round(time.monotonic()-started, 3), 'sha256': digest}))

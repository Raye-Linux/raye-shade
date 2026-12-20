#!/usr/bin/env python3
"""Repack prebuilt rift-files and rift-wine debs with the published branding fixes.

The verified 2026-12-20 ISO used repacked prebuilt RiftOS debs for these two
components instead of a full rebuild. This script reproduces that repack when
the matching prebuilt debs are available in $WS/rift-old-debs:
  debs-compiled/rift-files_25.12.3+rift20_amd64.deb  (or another 25.12.3+rift20 build)
  debs/rift-wine_11.22-1~rift4_amd64.deb

It patches:
  - rift-files: same-length string in librift-files-private.so.25.12.3
    ("Rift Files preview" -> "Raye Shade preview")
  - rift-wine: replaces /usr/bin/rift-windows-package with the source script
    from wine/release/windows/rift-windows-package and patches the same-length
    string "Rift Synth" -> "Raye Synth" in winealsa.so
and updates DEBIAN/md5sums before writing new debs to $WS/local-debs/{files,wine}/.

The prebuilt debs themselves are not in this repository. Requires dpkg-deb.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import tempfile

WS = pathlib.Path(os.environ.get('WS', '/root/raye-shade-build2'))
OLD = WS / 'rift-old-debs'
SRC = pathlib.Path(os.environ.get(
    'SRC', str(pathlib.Path(__file__).resolve().parents[2])))
OUT = WS / 'local-debs'


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def patch_md5sums(root, files):
    ms = root / 'DEBIAN' / 'md5sums'
    if not ms.exists():
        print('  no md5sums file')
        return
    lines = ms.read_text().splitlines()
    out = []
    updated = set()
    relmap = {f.lstrip('/'): f for f in files}
    for line in lines:
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1] in relmap:
            rel = parts[1]
            out.append(f'{md5(root / rel)}  {rel}')
            updated.add(rel)
        else:
            out.append(line)
    ms.write_text('\n'.join(out) + '\n')
    print('  md5sums updated:', sorted(updated))
    for rel in relmap:
        if rel not in updated:
            print('  WARN md5sums missing', rel)


def repack(name, src_deb, patch_fn):
    print('==', name, '<-', src_deb)
    scratch = WS / '.repack'
    scratch.mkdir(exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix=f'repack-{name}-', dir=str(scratch)))
    try:
        root = work / 'pkg'
        subprocess.run(['dpkg-deb', '-R', str(src_deb), str(root)], check=True)
        changed = patch_fn(root)
        if changed:
            patch_md5sums(root, changed)
        outdir = OUT / name
        outdir.mkdir(parents=True, exist_ok=True)
        dst = outdir / src_deb.name
        subprocess.run(['dpkg-deb', '--root-owner-group', '-b', str(root), str(dst)], check=True,
                       stdout=subprocess.DEVNULL)
        print('  wrote', dst, dst.stat().st_size, 'bytes')
    finally:
        shutil.rmtree(work, ignore_errors=True)


def patch_files(root):
    so = root / 'usr/lib/x86_64-linux-gnu/librift-files-private.so.25.12.3'
    data = so.read_bytes()
    old = b'Rift Files preview'
    new = b'Raye Shade preview'
    assert len(old) == len(new) == 18
    n = data.count(old)
    print('  Rift Files preview occurrences:', n)
    assert n >= 1
    so.write_bytes(data.replace(old, new))
    return ['/usr/lib/x86_64-linux-gnu/librift-files-private.so.25.12.3']


def patch_wine(root):
    script_src = SRC / 'wine/release/windows/rift-windows-package'
    dst = root / 'usr/bin/rift-windows-package'
    mode = dst.stat().st_mode & 0o7777
    shutil.copyfile(script_src, dst)
    dst.chmod(mode)
    txt = dst.read_text()
    assert 'Rift OS' not in txt
    bad = [l for l in txt.splitlines()
           if 'Rift' in l and any(k in l for k in ('kdialog', '"en"', '"fr"', '"es"', '"de"', '"pt"', '"it"'))]
    print('  remaining Rift in user-facing TEXT lines:', bad[:5])
    assert not bad, bad
    so = root / 'opt/rift-wine/lib/wine/x86_64-unix/winealsa.so'
    data = so.read_bytes()
    old = b'Rift Synth\x00'
    new = b'Raye Synth\x00'
    assert len(old) == len(new)
    n = data.count(old)
    print('  Rift Synth occurrences:', n)
    if n:
        so.write_bytes(data.replace(old, new))
    return ['/usr/bin/rift-windows-package', '/opt/rift-wine/lib/wine/x86_64-unix/winealsa.so']


def find_files_deb():
    preferred = OLD / 'debs-compiled' / 'rift-files_25.12.3+rift20_amd64.deb'
    if preferred.exists():
        return preferred
    cand = sorted(list((OLD / 'debs-compiled').glob('rift-files_*.deb')) +
                  list((OLD / 'debs').glob('rift-files_*.deb')))
    exact = [c for c in cand if '25.12.3+rift20' in c.name]
    return exact[-1] if exact else None


def main():
    files_deb = find_files_deb()
    if files_deb is None:
        raise SystemExit(f'rifts-files 25.12.3+rift20 deb not found under {OLD}')
    wine_deb = OLD / 'debs' / 'rift-wine_11.22-1~rift4_amd64.deb'
    if not wine_deb.exists():
        wine_cands = sorted((OLD / 'debs').glob('rift-wine_11.22-1~rift4_amd64.deb'))
        if not wine_cands:
            raise SystemExit(f'rift-wine 11.22-1~rift4 deb not found under {OLD}')
        wine_deb = wine_cands[0]
    repack('files', files_deb, patch_files)
    repack('wine', wine_deb, patch_wine)


if __name__ == '__main__':
    main()

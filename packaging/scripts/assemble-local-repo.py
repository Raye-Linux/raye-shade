#!/usr/bin/env python3
"""Re-assemble the build workspace local apt repo without touching work/chroot or work/iso.

Layout expected under $WS (default /root/raye-shade-build2):
  local-debs/<component>/*.deb   locally rebuilt packages (priority 1)
  rift-old-debs/{debs,debs-compiled,debs-proton}/*.deb   prebuilt RiftOS packages (priority 0)
  local-repo/                    output apt repository (recreated)
  work/debs/                     copy used by the ISO build (updated, chroot untouched)
"""
import os
import pathlib
import shutil
import subprocess

B = pathlib.Path(os.environ.get('WS', '/root/raye-shade-build2'))
cand = []
for d in sorted((B / 'local-debs').glob('*')):
    if d.is_dir():
        cand += [(p, 1) for p in d.glob('*.deb')]
for sub in ['debs', 'debs-compiled', 'debs-proton']:
    d = B / 'rift-old-debs' / sub
    if d.is_dir():
        cand += [(p, 0) for p in d.glob('*.deb')]


def meta(p):
    out = subprocess.check_output(['dpkg-deb', '-f', str(p), 'Package', 'Version', 'Architecture'], text=True)
    f = {}
    for line in out.splitlines():
        if ': ' in line:
            k, v = line.split(': ', 1)
            f[k] = v
    return f


latest = {}
for p, prio in cand:
    f = meta(p)
    key = (f['Package'], f['Architecture'])
    cur = latest.get(key)
    if cur is None:
        latest[key] = (f['Version'], prio, p)
    else:
        cver, cprio, cp = cur
        gt = subprocess.run(['dpkg', '--compare-versions', f['Version'], 'gt', cver]).returncode == 0
        eq = subprocess.run(['dpkg', '--compare-versions', f['Version'], 'eq', cver]).returncode == 0
        if gt or (eq and prio > cprio):
            latest[key] = (f['Version'], prio, p)

repo = B / 'local-repo'
if repo.exists():
    shutil.rmtree(repo)
repo.mkdir()
skip = {'rift-release', 'rift-archive-keyring'}
chosen = []
for key, (ver, prio, p) in sorted(latest.items()):
    pkg, arch = key
    if pkg in skip or pkg.endswith('-dbgsym') or pkg.endswith('-dbg'):
        continue
    shutil.copy2(p, repo / p.name)
    chosen.append((pkg, arch, ver, str(p.relative_to(B))))
out = subprocess.check_output('dpkg-scanpackages --multiversion . /dev/null', shell=True, cwd=str(repo), text=True)
(repo / 'Packages').write_text(out)
print('chosen', len(chosen), 'total MB', round(sum(x.stat().st_size for x in repo.glob('*.deb')) / 1e6, 1),
      'Packages bytes', len(out))
for pkg, arch, ver, src in chosen:
    if pkg in {'rift-theme', 'rift-shell', 'rift-style', 'rift-icon-theme', 'rift-clock', 'rift-store',
               'rift-system', 'rift-windows-ui', 'rift-settings', 'rift-update', 'rift-account',
               'qml6-module-org-rift-account', 'rift-files', 'rift-wine', 'rift-desktop',
               'rift-taskmanager', 'rift-polkit-agent', 'rift-app-identity', 'calamares-settings-rift',
               'rift-first-run'}:
        print(f'  {pkg} {ver} <- {src}')

debs = B / 'work' / 'debs'
if debs.exists():
    shutil.rmtree(debs)
debs.mkdir(parents=True)
for p in repo.glob('*'):
    if p.name == 'Packages':
        shutil.copy2(p, debs / p.name)
    else:
        try:
            os.link(p, debs / p.name)
        except OSError:
            shutil.copy2(p, debs / p.name)
print('work/debs ready', len(list(debs.glob('*.deb'))))

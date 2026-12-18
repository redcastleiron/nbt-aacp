"""Local verifier and read-only precheck for the user's known Korean package.
No automatic install, no reboot, no password persistence.
"""
import argparse
import getpass
import hashlib
import sys
from pathlib import Path
import nbt_aa_installer as upstream

EXPECTED_OLD = '2026.12.16-f795063f+CLEAN'
EXPECTED_NEW = '2026.12.16.89-27e20329+USB-REPACK'
HOST = '169.254.199.99'


def verify_payload():
    m = upstream.load_manifest()
    if m.get('layout') != 'slots' or m.get('version') != EXPECTED_NEW:
        raise RuntimeError('Unexpected payload layout or version')
    seen = set()
    for e in m['files']:
        p = e['source']
        if p in seen or len(e['data']) != e['size']:
            raise RuntimeError('Unexpected file size or duplicate')
        if not (e['target'].startswith('{slot}/') or e['target'].startswith(upstream.PLUGIN_DIR + '/')):
            raise RuntimeError('Unexpected target outside slots and plugin')
        seen.add(p)
    print(f'LOCAL OK: {m["version"]}; {len(seen)} files verified by SHA-256 and size')
    return m


def read(nbt, path):
    code, out, _ = nbt.run("cat '%s'" % path, check=False)
    return out if code == 0 else None


def test(nbt, mode, path):
    code, _, _ = nbt.run("test %s '%s'" % (mode, path), check=False)
    return code == 0


def check(nbt, manifest, log=print):
    # Used only with upstream.Nbt(dry_run=True). No remote file changes.
    if not nbt.dry_run:
        raise RuntimeError('Read-only mode required')
    code, out, _ = nbt.run('uname -s; uname -m; uname -r', check=False)
    system = out.decode('ascii', 'replace').split()
    log('System: ' + ' '.join(system))
    if code != 0 or not system or system[0] != 'QNX':
        raise RuntimeError('Not the expected QNX head unit')
    for mode, path in [('-d', '/var/opt/hmi/data/rw'),
                       ('-x', '/opt/mm/bin/NmeCmdLine'),
                       ('-f', '/opt/mm/lib/cinemo/cinemo_classes.xml')]:
        if not test(nbt, mode, path):
            raise RuntimeError('NBT prerequisite not found: ' + path)
    for path in ['/opt/hmi/ID5/data/ro/Plugins/NbtAad', '/var/opt/hmi/data/rw/Plugins/NbtAad']:
        if test(nbt, '-d', path):
            raise RuntimeError('Another NbtAad installation found. Stop.')
    if test(nbt, '-e', upstream.RT_DIR + '/disabled'):
        raise RuntimeError('Existing installation disabled. Stop.')
    slot_info = read(nbt, upstream.SLOT_INFO)
    selected_file = read(nbt, upstream.SLOT_FILE)
    if slot_info is None or selected_file is None:
        raise RuntimeError('Missing slot info or selected slot. Stop.')
    info = dict(line.split('=', 1) for line in slot_info.decode('ascii').splitlines() if '=' in line)
    running = info.get('running')
    chosen = selected_file.decode('ascii').strip().lower()
    log(f'Running slot: {running!r}; selected slot: {chosen!r}')
    if running not in ('a', 'b') or chosen != running or info.get('selected') != running:
        raise RuntimeError('Not a stable, selected running slot. Stop.')
    olddir = upstream.RT_DIR + '/slot-' + running
    ver = read(nbt, olddir + '/version')
    ver = ver.decode('ascii').strip() if ver else ''
    log('Existing version: ' + ver)
    if ver != EXPECTED_OLD:
        raise RuntimeError('Existing version differs from the expected Korean package. Stop.')
    if not test(nbt, '-f', olddir + '/proven') or test(nbt, '-e', olddir + '/unproven'):
        raise RuntimeError('Existing slot is not proven. Stop.')
    log('Existing slot proven: YES')
    other = 'b' if running == 'a' else 'a'
    otherdir = upstream.RT_DIR + '/slot-' + other
    if test(nbt, '-e', otherdir):
        code, out, _ = nbt.run("ls '%s'" % otherdir, check=False)
        if code != 0 or [n for n in out.decode('utf-8','replace').split() if n not in ('.', '..')]:
            raise RuntimeError('Inactive slot already contains files or cannot be checked. Stop; preserve it.')
    log(f'Inactive slot {other.upper()}: empty or absent')
    for leaf in ('libNbtAndroidAuto.so', 'NbtAndroidAuto.manifest'):
        now = read(nbt, upstream.PLUGIN_DIR + '/' + leaf)
        new = next(e['data'] for e in manifest['files'] if e['source'] == 'plugin/' + leaf)
        # XML has line-end differences only in the supplied old package. Binary must match exactly.
        if now is None or (now != new if leaf.endswith('.so') else
                now.replace(b'\r\n', b'\n') != new.replace(b'\r\n', b'\n')):
            raise RuntimeError('Shared loader/manifest is not compatible with this package: ' + leaf)
        log('Shared ' + leaf + ': matches (XML line endings ignored)')
    log(f'PRECHECK OK: preserve slot {running.upper()}, candidate test slot {other.upper()}')
    log('NO VEHICLE FILES WRITTEN. Do not run installer before reviewing this output.')
    return running, other


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--vehicle', action='store_true', help='read-only ENET/SSH check; default is offline verification')
    args = p.parse_args()
    manifest = verify_payload()
    if not args.vehicle:
        return
    if upstream.paramiko is None:
        raise RuntimeError('Install dependencies first: py -m pip install -r requirements.txt')
    password = getpass.getpass(f'NBT root password for {HOST}: ')
    nbt = upstream.Nbt(HOST, 22, 'root', password=password, dry_run=True)
    try:
        print('READ ONLY: no vehicle file writes, no reboot.')
        check(nbt, manifest)
    finally:
        nbt.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('STOP:', e)
        sys.exit(1)

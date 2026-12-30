"""Kiloude's recomp package: ZA Recomp 0.1.30's Windows release with our program in it.

    python tools/za/kiloude_pack.py <0.1.30 zip> <folder with lasrecomp.exe and lasrecomp.dll.a> <output folder>

Stops when the new program would not run with what is already there: a function it needs that the shipped DLLs don't
have, or one it no longer offers that a compiled game (lasgame.dll) or mod could need.
"""
import hashlib, os, shutil, sys, zipfile
import pefile

base, built, out = sys.argv[1:4]
name = 'Kiloude Recomp'
root = os.path.join(out, name)
os.makedirs(out, exist_ok=True)
if os.path.exists(root):
    sys.exit(f'{root} is already there')
with zipfile.ZipFile(base) as z:
    tops = {n.split('/')[0] for n in z.namelist()}
    if tops != {'ZA Recomp'}:
        sys.exit(f'unexpected folders in the zip: {tops}')
    z.extractall(out)
os.rename(os.path.join(out, 'ZA Recomp'), root)


def exports(path):
    pe = pefile.PE(data=open(path, 'rb').read(), fast_load=True)
    pe.parse_data_directories([pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    return {s.name for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name}


def imports(path):
    pe = pefile.PE(data=open(path, 'rb').read(), fast_load=True)
    pe.parse_data_directories([pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
    return {e.dll.decode().lower(): {i.name for i in e.imports if i.name} for e in pe.DIRECTORY_ENTRY_IMPORT}


new, old = os.path.join(built, 'lasrecomp.exe'), os.path.join(root, 'lasrecomp.exe')
gone = exports(old) - exports(new)
if gone:
    sys.exit(f'{len(gone)} functions of 0.1.30 are missing from the new program: {sorted(gone)[:20]}')
shipped = {f.lower(): os.path.join(root, f) for f in os.listdir(root) if f.lower().endswith('.dll')}
had = imports(old)
for dll, names in imports(new).items():
    if dll in shipped:
        lack = names - exports(shipped[dll])
        if lack:
            sys.exit(f'{dll} of 0.1.30 lacks: {sorted(lack)[:20]}')
    elif dll not in had and not dll.startswith('api-ms-win-'):
        sys.exit(f'the new program needs {dll}, which 0.1.30 does not ship')

for f in ('lasrecomp.exe', 'lasrecomp.dll.a'):
    shutil.copyfile(os.path.join(built, f), os.path.join(root, f))
shutil.copyfile('docs/icon/icon_1024.png', os.path.join(root, 'icon.png'))
for f in ('README.md', 'LICENSE', 'recomplauncher.json'):
    shutil.copyfile(f, os.path.join(root, f))
os.makedirs(os.path.join(root, 'docs'), exist_ok=True)
shutil.copyfile('docs/ZA-Recomp-README.md', os.path.join(root, 'docs', 'ZA-Recomp-README.md'))
if os.path.exists(os.path.join(root, 'README.pt-BR.md')):
    os.remove(os.path.join(root, 'README.pt-BR.md'))

# program-files.txt: the start screen checks every program file against it (as in dist.sh)
rows = []
for d, _, files in os.walk(root):
    for f in files:
        if f.lower().endswith(('.exe', '.dll')):
            p = os.path.join(d, f)
            rows.append((os.path.relpath(p, root).replace(os.sep, '/'), hashlib.sha256(open(p, 'rb').read()).hexdigest(), os.path.getsize(p)))
with open(os.path.join(root, 'program-files.txt'), 'w', newline='\n') as f:
    f.write('\n'.join(f'{h} {n} {p}' for p, h, n in sorted(rows)) + '\n')

dst = os.path.join(out, 'Kiloude-Recomp-windows.zip')
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for d, _, files in os.walk(root):
        for f in sorted(files):
            p = os.path.join(d, f)
            z.write(p, os.path.relpath(p, out).replace(os.sep, '/'))
print(f'{dst}: {os.path.getsize(dst) / 1e6:.0f} MB, {len(rows)} program files, all functions of 0.1.30 still there')

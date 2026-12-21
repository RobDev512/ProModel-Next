"""Respalda el árbol local. Solo --limpiar retira instaladores conocidos."""
from pathlib import Path
import argparse, hashlib, subprocess, sys, zipfile, datetime, stat

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def regular(p):
    s = p.lstat()
    return not (stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 1024)

KNOWN = {
    "ProModelNext-Motor07.zip": "8f69ecd18956bd6b55a462866d61bbab5087e9dcdb21462553243861e27b36bc",
    "ProModelNext-Motor08.zip": "9db55490781b2aaca2f6e39e1a5ca6b005db43f4f063433bb440e86653c44a93",
    "ProModelNext-Motor09.1.zip": "a72bdb94972c2045d4ad88f99502681ec412cd21110a9fa8ce3a1939722719cf",
    "ProModelNext-Motor09.2.zip": "b17b0bdbd12f66347e54be6e9596a1a531402efbce37edd4fa7a5eb0c0874b1f",
    "ProModelNext-Motor09.3.zip": "5f5741b39077fe81889bdf78f2e9f2775815ba0fc2f2a8407214fe81b8fb04a7",
    "ProModelNext-Motor09.4.zip": "17338adcea87295d8870bd25b2429626961560e05771f5a30942ce65d901345c",
    "ProModelNext-Motor09.zip": "72ab162b375ef089ba64d0db43cd6c3573283eb3212285e0f1a55c9e0218dfe7",
    "ProModelNext-Motor10.zip": "e0ecea97d8118532ac63f7f2f03ef66ecf0c3b31b9a1451334215bb4f47907af",
    "ProModelNext-Motor11.zip": "66bcd8c6a4693be40906b0c7dd85e02a1f1adbe125d851f2e5adeb0393c6ed11",
}
root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--limpiar', action='store_true')
args = parser.parse_args()
if Path.cwd() != root or not Path('tests/test_vb20.py').is_file():
    sys.exit('Ejecuta desde la raíz de VB20.')
if args.limpiar:
    subprocess.run([sys.executable, '-X', 'faulthandler', '-m', 'pytest', 'tests', '-q'], check=True)

def walk(folder):
    for p in folder.iterdir():
        if p.name in {'.git','.venv','venv','__pycache__','.pytest_cache','.mypy_cache','.ruff_cache','dist','build','node_modules'}:
            continue
        if p.name.startswith('.env') or p.suffix.lower() in {'.pyc','.pyo','.key','.pem','.pfx'}:
            continue
        if not regular(p):
            print('Enlace omitido',p)
        elif p.is_dir():
            yield from walk(p)
        elif p.is_file():
            yield p

out = root.parent / datetime.datetime.now().strftime('ProModelNext-Respaldo-VB20-%Y%m%d-%H%M%S-%f.zip')
files = {p.relative_to(root).as_posix():p for p in walk(root)}
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
    for name,p in files.items():
        z.write(p,name)
with zipfile.ZipFile(out) as z:
    if z.testzip() or not {'tests/test_vb20.py','src/promodel_next/ui/pages/display_mode.py','docs/ROADMAP.md'} <= set(z.namelist()) or any(z.read(n)!=p.read_bytes() for n,p in files.items()):
        sys.exit('Falló la verificación. Se conserva Descargas.')
print('Respaldo verificado',out,len(files),'archivos')
if args.limpiar:
    for name,h in KNOWN.items():
        p = Path.home() / 'Downloads' / name
        if p.is_file() and regular(p) and digest(p)==h:
            p.unlink()
            print('Retirado',name)

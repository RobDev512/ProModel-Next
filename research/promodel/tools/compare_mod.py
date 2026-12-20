"""Comparación de muestras, sin modificar originales."""
import argparse
from difflib import SequenceMatcher
from pathlib import Path
from hashlib import sha256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('variants',nargs='+',type=Path)
    args=p.parse_args()
    a=args.base.read_bytes()
    print(f'Base: {args.base.name} ({len(a)} bytes, SHA256 {sha256(a).hexdigest()})')
    for file in args.variants:
        b=file.read_bytes()
        print(f'\n{file.name}: {len(b)} bytes; delta {len(b)-len(a):+}')
        if len(a)==len(b):
            print('Bytes diferentes en la misma posición:',sum(x!=y for x,y in zip(a,b)))
        for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if tag!='equal':
                print(f'{tag:7} base 0x{i:04X}:0x{j:04X} -> variante 0x{k:04X}:0x{l:04X}')
                print('  antes:',a[i:j][:64].hex(' '),'...' if j-i>64 else '')
                print('  ahora:',b[k:l][:64].hex(' '),'...' if l-k>64 else '')
    return 0
if __name__=='__main__':
    raise SystemExit(main())

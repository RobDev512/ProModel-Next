"""Diagnóstico de tamaño, cabecera y resultado del lector experimental."""
import argparse
from pathlib import Path
from hashlib import sha256
from import_mod import parse, FormatError

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path)
    args=p.parse_args()
    for path in args.files:
        data=path.read_bytes()
        print(f'\n{path.name}: {len(data)} bytes; SHA256 {sha256(data).hexdigest()}')
        print('Cabecera:',data[:24].hex(' '))
        try:
            m=parse(data)
        except FormatError as exc:
            print('Perfil no reconocido:',exc);continue
        print('Duración:',m['duracion_texto'])
        for section in ('entidades','locaciones','arribos','procesos'):
            print(section, len(m[section]))
            for row in m[section]:
                print(f'  0x{row["offset"]:04X}',row)
        print('Bloque final sin interpretar:',m['bytes_finales_no_interpretados'],'bytes')
    return 0
if __name__=='__main__':
    raise SystemExit(main())

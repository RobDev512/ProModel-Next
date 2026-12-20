"""Pruebas sobre muestras locales; compara campos con JSON del importador TXT."""
import argparse
import json
from pathlib import Path
from import_mod import parse, FormatError, ROOT

FIELDS = {'entidades':('nombre','velocidad'), 'locaciones':('nombre','capacidad'), 'arribos':('entidad','locacion','frecuencia','ocurrencias','cantidad','primera_vez'), 'procesos':('entidad','locacion','operacion','salida','destino','movimiento')}

def projection(m):
    return {section:[{key:row[key] for key in keys} for row in m[section]] for section,keys in FIELDS.items()}

def check_variant(stem,m):
    checks={
        'R00':lambda: m['duracion_texto']=='2400',
        'R01':lambda: m['duracion_texto']=='2400',
        'R02':lambda: m['locaciones'][1]['capacidad']=='7',
        'R03':lambda: 'e(9)' in m['procesos'][1]['operacion'].lower(),
        'R04':lambda: 'e(8)' in m['arribos'][0]['frecuencia'].lower(),
        'R05':lambda: m['duracion_texto']=='1200',
        'R06':lambda: m['procesos'][0]['destino']=='EXIT',
        'R07':lambda: m['entidades'][0]['nombre']=='Producto' and all(p['entidad']=='Producto' for p in m['procesos']),
        'R08':lambda: m['locaciones'][1]['nombre']=='Maquina' and m['procesos'][0]['destino']=='Maquina',
        'R09':lambda: m['locaciones'][1]['capacidad']=='250',
        'R10':lambda: m['locaciones'][1]['capacidad']=='INF',
        'R11':lambda: m['arribos'][0]['primera_vez']=='15',
        'R12':lambda: m['arribos'][0]['cantidad']=='3',
        'R13':lambda: m['duracion_texto']=='2400 min',
        'R14':lambda: [r['nombre'] for r in m['entidades']]==['Pieza','Producto2'],
        'R15':lambda: [r['nombre'] for r in m['locaciones']]==['Fila','Prensa','Almacen'],
    }
    key=stem.split('_')[0]
    return checks[key]() if key in checks else None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--samples',type=Path,default=ROOT/'samples')
    p.add_argument('--references',type=Path,default=ROOT/'analysis')
    args=p.parse_args()
    files=sorted(f for f in args.samples.rglob('*') if f.is_file() and f.suffix.lower()=='.mod')
    if not files:
        print('No hay muestras MOD.');return 1
    good=bad=matched=variants=0
    for f in files:
        try:
            m=parse(f.read_bytes())
            ref=args.references/(f.stem+'_imported.json')
            note=[]
            if ref.is_file():
                expected=json.loads(ref.read_text(encoding='utf-8-sig'))
                if projection(m)!=projection(expected):
                    raise ValueError('Campos diferentes del JSON de referencia')
                matched+=1;note.append('JSON coincide')
            status=check_variant(f.stem,m)
            if status is False: raise ValueError('Cambio esperado no recuperado')
            if status is True: variants+=1;note.append('variante comprobada')
            if not note: note.append('solo lectura estructural')
            # Dos entradas inválidas deben ser rechazadas.
            for invalid in (b'NO MOD',f.read_bytes()[:24]):
                try: parse(invalid)
                except FormatError: pass
                else: raise ValueError('Entrada inválida aceptada')
            good+=1;print(f'OK {f.name}: '+', '.join(note))
        except (FormatError,ValueError,OSError,KeyError,IndexError) as exc:
            bad+=1;print(f'FALLO {f.name}: {exc}')
    print(f'\nResultado: {good}/{len(files)}; fallos: {bad}; comparados con JSON: {matched}; variantes verificadas: {variants}')
    return int(bool(bad))
if __name__=='__main__':
    raise SystemExit(main())

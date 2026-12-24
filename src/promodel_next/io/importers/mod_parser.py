"""Importador de investigación: subconjunto observado, no lector MOD general."""
import argparse
import json
import re
import struct
from pathlib import Path
from .binary_reader import Reader, FormatError

SIGNATURE = bytes.fromhex('88 AF 67 42')
ROOT = Path(__file__).resolve().parent.parent
LOC_TAIL = bytes(14) + bytes.fromhex('01 00 03 00 00 00 00 00 01 00 01 00')

def check(condition, message):
    if not condition:
        raise FormatError(message)

def count(r, label):
    n = r.u16()
    check(0 < n <= 10000, f'Cantidad de {label} no admitida: {n}')
    return n

def name(r):
    s = r.string()
    check(bool(s) and len(s) <= 256 and s.isprintable(), 'Nombre inválido')
    return s

def ref(items, index):
    check(1 <= index <= len(items), f'Referencia fuera de rango: {index}')
    return items[index-1]['nombre']

def clock_precision(r):
    """Precisión del reloj. Solo se conoce la de 0.001, con cualquiera de las cuatro unidades."""
    try:
        _, a, b, unit, _ = (r.u16() for _ in range(5))
    except FormatError:
        return ''
    if (a, b) != (2, 4) or not 1 <= unit <= 4:
        return ''
    return '0.001 '+('segundo', 'minuto', 'hora', 'día')[unit-1]

def graphic(data, pos):
    """Número de figura y punto de un gráfico de biblioteca, o (0, None) si es de otro tipo."""
    try:
        kind, _, visible = struct.unpack_from('<3H', data, pos)
        number, _, _, x, y = struct.unpack_from('<H4i', data, pos+18)
    except struct.error:
        return 0, None
    if kind != 1 or visible != 1 or not 1 <= number <= 999 or max(abs(x), abs(y)) > 100000:
        return 0, None
    return number, (x, y)

def read_locations(r, n):
    result = []
    for idx in range(n):
        start = r.pos
        label = name(r)
        r.require(bytes(12))
        figure, point = graphic(r.data, r.pos)
        r.skip(18)  # Tipo, cantidad de gráficos y dimensiones.
        # La parte gráfica tiene tamaño variable. Buscar un final de registro
        # con capacidad válida, patrón observado e índice consecutivo.
        tail = LOC_TAIL + idx.to_bytes(2, 'little')
        candidates = []
        pos = r.data.find(tail, r.pos)
        while pos != -1:
            for size in range(1, 17):
                off = pos-size-2
                if off < r.pos:
                    continue
                probe = Reader(r.data, off)
                try:
                    value = probe.string()
                except FormatError:
                    continue
                if probe.pos == pos and re.fullmatch(r'INF|[1-9][0-9]*',value):
                    candidates.append((value,off,pos+len(tail)))
            pos = r.data.find(tail,pos+1)
        check(len(candidates)==1, f'Final ambiguo de locación {label}: {len(candidates)} candidatos')
        capacity, offset, r.pos = candidates[0]
        result.append(dict(nombre=label, capacidad=capacity, figura=figure, posicion=point, offset=start, offset_capacidad=offset))
    return result

def parse(data):
    r = Reader(data)
    r.require(SIGNATURE)
    r.skip(20)
    duration = r.string()
    check(bool(re.fullmatch(r'\d+(?:\.\d+)?(?:\s+\w+)?',duration)), 'Duración no reconocida')
    r.skip(10)
    r.string()  # Ruta de resultados (no exportar por privacidad).
    graphics = r.string()
    check(graphics.lower().endswith('.glb'), 'Biblioteca gráfica no reconocida')
    options = Reader(data, r.pos)
    replicas = options.string()
    clock = clock_precision(options)
    r.skip(112)
    baseline = r.string()
    check(baseline.startswith('Baseline'), 'Escenario base no reconocido')
    r.skip(27)
    entities = []
    for _ in range(count(r,'entidades')):
        start = r.pos
        label = name(r)
        r.skip(6)
        speed = r.string()
        check(bool(re.fullmatch(r'\d+(?:\.\d+)?',speed)), 'Velocidad no reconocida')
        figure = graphic(r.data, r.pos)[0]
        r.skip(40)
        dimensions = [r.string(),r.string()]
        check(all(re.fullmatch(r'\d+(?:\.\d+)?',s) for s in dimensions),'Dimensiones no reconocidas')
        r.skip(12)
        entities.append(dict(nombre=label, velocidad=speed, figura=figure, offset=start))
    locations = read_locations(r,count(r,'locaciones'))
    arrivals = []
    for _ in range(count(r,'arribos')):
        start = r.pos
        entity = ref(entities,r.u16())
        check(r.u16()==1,'Variante de arribo no admitida')
        location = ref(locations,r.u16())
        frequency, occurrences, quantity, first = [r.string() for _ in range(4)]
        check(bool(frequency) and bool(re.fullmatch(r'INF|[1-9]\d*',occurrences)) and bool(re.fullmatch(r'[1-9]\d*',quantity)), 'Arribo no reconocido')
        r.skip(49)
        arrivals.append(dict(entidad=entity,locacion=location,frecuencia=frequency,ocurrencias=occurrences,cantidad=quantity,primera_vez=first,offset=start))
    r.skip(4)
    processes = []
    n = count(r,'procesos')
    ignored_empty = 0
    next_entity = None
    for i in range(n):
        start = r.pos
        # Algunos Guardar como dejan un registro vacío de 47 bytes.
        empty_record = bytes(8) + b'\x01' + bytes(38)
        if i == n-1 and r.data[r.pos:r.pos+47] == empty_record:
            r.skip(47)
            ignored_empty += 1
            break
        word = r.u16()
        if next_entity is not None:
            check(word==1, 'Encabezado de proceso no reconocido')
        entity = ref(entities, next_entity if next_entity is not None else word)
        location = ref(locations,r.u16())
        opflag = r.u16()
        check(opflag in (0,1),'Operaciones múltiples no admitidas')
        operation = r.string() if opflag else ''
        check(r.u16()==1,'Solo una ruta por proceso admitida')
        dest = r.u16()
        destination = ref(locations,dest) if dest else 'EXIT'
        r.require(bytes(16))
        output_flag = r.u16()
        output_idx = r.u16()
        check(output_idx in (0,1) and bool(output_idx)==bool(output_flag),'Salida no reconocida')
        output = ref(entities,output_flag) if output_flag else ''
        graphic_flag = r.u16()
        check(graphic_flag in (0,2),'Variante gráfica de ruta no admitida')
        if graphic_flag==2:
            r.skip(16)
        moveflag = r.u16()
        check(moveflag in (0,1),'Movimiento no reconocido')
        movement = r.string() if moveflag else ''
        quantity = r.string()
        check(quantity=='1','Cantidad de enrutamiento no admitida')
        r.require(bytes([0 if dest else 1])+bytes.fromhex('01 00 00 00 01 00 00 00'))
        if i<n-1:
            # Prefijo del siguiente registro; las muestras con una fila
            # vacía final tienen un prefijo cero dentro de ese bloque.
            if i==n-2 and r.data[r.pos:r.pos+47] == empty_record:
                pass
            else:
                prefix = r.u16()
                check(1 <= prefix <= len(entities), 'Prefijo de proceso no reconocido')
                next_entity = prefix
        processes.append(dict(entidad=entity,locacion=location,operacion=operation,salida=output,destino=destination,movimiento=movement, cantidad_ruta=quantity,offset=start))
    check(r.data[r.pos:r.pos+4] == SIGNATURE, 'No se encontró la marca esperada al final de los procesos')
    return dict(registros_vacios_omitidos=ignored_empty, formato='promodel-next-mod-experimental', estado='parcial_no_ejecutable', duracion_texto=duration, replicas=replicas, reloj=clock, biblioteca=re.split(r'[\\/]', graphics)[-1], entidades=entities,locaciones=locations,arribos=arrivals,procesos=processes, bytes_finales_no_interpretados=len(data)-r.pos, advertencias=['Perfil observado de ProModel 2016; no es compatibilidad general.', 'Bloques gráficos, estadísticas, reglas completas, opciones y lógica avanzada no interpretados. No usar como modelo ejecutable.'])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',nargs='*',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'analysis'/'mod_binary')
    args=parser.parse_args()
    files=args.files or sorted(p for p in (ROOT/'samples').rglob('*') if p.is_file() and p.suffix.lower()=='.mod')
    if not files:
        print('No se encontraron muestras MOD.');return 1
    args.output.mkdir(parents=True,exist_ok=True)
    ok=0
    for path in files:
        try:
            model=parse(path.read_bytes());model['origen']=path.name
            target=args.output/(path.stem+'_binary.json')
            target.write_text(json.dumps(model,ensure_ascii=False,indent=2),encoding='utf-8')
            print(f'OK {path.name}: {len(model["entidades"])} entidades, {len(model["locaciones"])} locaciones, {len(model["arribos"])} arribos, {len(model["procesos"])} procesos (parcial)');ok+=1
        except (OSError,FormatError) as exc:
            print(f'NO COMPATIBLE {path.name}: {exc}')
    print(f'Resumen: {ok}/{len(files)} analizados; {len(files)-ok} no compatibles.');return int(ok!=len(files))

if __name__=='__main__':
    raise SystemExit(main())


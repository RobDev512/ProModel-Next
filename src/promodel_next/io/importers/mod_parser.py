"""Lector de los .mod de ProModel 2016.

El formato no está publicado: se dedujo comparando cada archivo con su exportación de texto. Por
eso cada valor inesperado detiene la lectura con FormatError, en lugar de adivinar.
"""
import argparse
from datetime import date
import json
import re
import struct
from pathlib import Path
from .binary_reader import Reader, FormatError

SIGNATURE = bytes.fromhex('88 AF 67 42')
ROOT = Path(__file__).resolve().parent.parent
VARIABLE_GRAPHIC = 97
RESOURCE_GRAPHIC = 48
RESOURCE_TAIL = re.compile(rb'[\x01-\x04]\x00[\x00-\x04]\x00([\x00\x01])[\x00\x01]\x00{8}')
UNITS = {1: 'Segundos', 2: 'Minutos', 3: 'Horas', 4: 'Días'}
KINDS = {2: 'Integer', 4: 'Real'}
RULES = {1: 'FIRST', 2: 'MOST', 3: 'TURN', 8: 'ALT', 9: 'PROB', 10: 'IF', 11: 'RANDOM', 12: 'LU'}
LOC_TAIL = re.compile(rb'(?=\x00{14}\x01\x00\x03\x00\x00{4}([\x01-\x09])\x00\x01\x00(..))', re.S)
LOC_TAIL_SIZE = 28
EXITS = {1: '', 2: 'FIFO'}  # Regla de salida de una locación.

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

def u32(r):
    return struct.unpack('<I', r.take(4))[0]

def zeros(r, size, what):
    check(not any(r.take(size)), f'{what} no se reconoce en este .mod')

def lines(r):
    n = r.u16()
    check(n <= 2000, 'Lógica demasiado larga')
    return [r.string() for _ in range(n)]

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

def queue_point(data, pos, kind):
    """Primer punto de una fila o banda (2) o de un contador (8)."""
    r = Reader(data, pos)
    try:
        if kind == 2:
            r.skip(4)
            r.string(), r.string()
            r.skip(5)
            if not 1 <= r.u16() <= 200:
                return None
        x, y = struct.unpack('<2i', r.take(8))
    except FormatError:
        return None
    return (x, y) if max(abs(x), abs(y)) <= 100000 else None

def graphic(data, pos):
    """Número de figura y punto de un gráfico de biblioteca, o (0, None) si es de otro tipo."""
    try:
        kind, _, visible = struct.unpack_from('<3H', data, pos)
        if kind == 1 and visible in (2, 8):
            return 0, queue_point(data, pos+6, visible)
        number, _, _, x, y = struct.unpack_from('<H4i', data, pos+18)
    except struct.error:
        return 0, None
    if kind != 1 or visible != 1 or not 1 <= number <= 999 or max(abs(x), abs(y)) > 100000:
        return 0, None
    return number, (x, y)

def read_header(r):
    """Título, duración y horario de una simulación semanal."""
    r.skip(16)
    title = r.string()
    r.string()
    duration = r.string()
    check(bool(re.fullmatch(r'\d*\.?\d+(?:\s+\w+)?',duration)), 'Duración no reconocida')
    start = r.pos
    library = re.compile(rb'(?i)[ -\xff]{0,250}?\.glb').search(r.data, start, start+600)
    check(bool(library), 'Biblioteca gráfica no reconocida')
    # La cadena empieza dos bytes después de su propia longitud.
    end = library.end()
    begin = next((p for p in range(start, end-4) if struct.unpack_from('<H', r.data, p)[0] == end-p-2), None)
    check(begin is not None, 'Biblioteca gráfica no reconocida')
    r.pos = begin
    schedule, mode = None, r.data[start+3]
    if mode:
        # Inicio y fin: segundo, minuto, hora, día, mes, año, día de la semana y semana (o día del año).
        schedule = {'modo': mode}
        try:
            first, last = (struct.unpack_from('<9i', r.data, start+5+36*i) for i in range(2))
        except struct.error:
            return title, duration, r.string(), schedule
        if all(0 <= x[0] < 60 and 0 <= x[1] < 60 and 0 <= x[2] < 24 and 0 <= x[6] < 7 for x in (first, last)):
            days = None
            if mode == 2 and all(1 <= x[7] < 1000 for x in (first, last)):  # Semana y día.
                days = (last[7]-first[7])*7+(last[6]-1) % 7-(first[6]-1) % 7
            elif mode == 1:
                try:
                    days = (date(last[5]+1900, last[4]+1, last[3])-date(first[5]+1900, first[4]+1, first[3])).days
                except (ValueError, OverflowError):
                    pass
            if days is not None:
                schedule.update(inicio=[(first[6]-1) % 7, first[2]*60+first[1]],
                                minutos=days*1440+(last[2]-first[2])*60+last[1]-first[1])
    return title, duration, r.string(), schedule

def read_symbols(r):
    """Archivos externos, variables y atributos."""
    r.skip(9)
    files = []
    for _ in range(r.u16()):
        r.string()
        files.append(r.string())
        r.string()
        r.skip(4)
        r.skip(16)  # Fecha y tamaño del archivo.
        zeros(r, 4, 'Un archivo externo')
    zeros(r, 6, 'Un arreglo, una macro o una subrutina')
    variables = []
    for _ in range(r.u16()):
        label, initial = name(r), r.string()
        zeros(r, 2, 'Una variable')
        shown = r.u16()
        check(shown in (0, 1), 'Variable con gráfico no reconocido')
        r.skip(VARIABLE_GRAPHIC*shown)
        variables.append((label, KINDS.get(r.u16(), 'desconocido'), initial))
        r.skip(2)
    attributes = []
    for _ in range(r.u16()):
        label = name(r)
        zeros(r, 2, 'Un atributo')
        owner = r.u16()
        attributes.append((label, KINDS.get(r.u16(), 'desconocido'), 'Entidad' if owner == 1 else 'Locación'))
    zeros(r, 6, 'Una tabla')
    return files, variables, attributes

def read_downtimes(r, what):
    """Fallas por reloj que siguen al nombre de una locación."""
    zeros(r, 2, f'Una falla por uso de {what}')
    result = []
    n = r.u16()
    check(n <= 50, f'Fallas de {what} no reconocidas')
    for _ in range(n):
        logic = '\n'.join(lines(r))
        r.u16()
        frequency, first, priority = r.string(), r.string(), r.string()
        r.u16()
        result.append((what, frequency, first, logic, priority))
    zeros(r, 8, f'Una falla por entradas, uso o preparación de {what}')
    return result

def read_networks(r, locations):
    paths, interfaces, nodes_of = [], [], {}
    n = r.u16()
    check(n <= 50, 'Cantidad de redes no admitida')
    names = []
    for _ in range(n):
        label = name(r)
        names.append(label)
        nodes, points = [], {}
        for _ in range(r.u16()):
            node = name(r)
            zeros(r, 10, f'Un límite de nodo de la red {label}')
            points[node] = struct.unpack('<2i', r.take(8))
            r.skip(2)
            nodes.append(node)
        nodes_of[label] = nodes
        segments = []
        for _ in range(r.u16()):
            a, b, factor, distance = r.u16(), r.u16(), r.string(), r.string()
            check(1 <= min(a, b) and max(a, b) <= len(nodes), f'Tramo no reconocido en la red {label}')
            zeros(r, 2, f'Un tramo de la red {label}')
            r.skip(8*r.u16())
            segments.append((nodes[a-1], nodes[b-1], 'Bi' if r.take(1)[0] else 'Uni', distance, factor))
        for _ in range(r.u16()):
            place, node, _ = ref(locations, r.u16()), r.u16(), r.u16()
            check(1 <= node <= len(nodes), f'Interfaz no reconocida en la red {label}')
            interfaces.append((label, nodes[node-1], place))
        for _ in range(r.u16()):
            r.skip(6)
            r.skip(4*r.u16())
        zeros(r, 2, f'La red {label}')
        passing, by_speed = r.take(2)
        r.skip(8)
        paths.extend((label, 'Sobrepasar' if passing else 'No Sobrepasar', 'Velocidad & Distancia' if by_speed == 1 else 'Tiempo', *s) for s in segments)
    return names, paths, interfaces, nodes_of

def read_resources(r, networks, names):
    result = []
    n = r.u16()
    check(n <= 500, 'Cantidad de recursos no admitida')
    for i in range(n):
        network, label = r.u16(), name(r)
        r.string()
        units = r.string()
        check(units.isdecimal() and network <= len(networks), f'Recurso {label} no reconocido')
        zeros(r, 6, f'Una falla del recurso {label}')
        # Nodos de base, de descanso y de fuera de turno.
        codes = [r.u16() for _ in range(3)] if network else []
        pickup, deposit = r.string(), r.string()
        zeros(r, 2, f'El movimiento de {label}')
        r.skip(RESOURCE_GRAPHIC)
        empty, full = r.string(), r.string()
        check(all(re.fullmatch(r'\d*\.?\d+', s) for s in (empty, full)), f'Velocidad de {label} no reconocida')
        label_net = networks[network-1] if network else ''
        result.append(dict(nombre=label, unidades=units, red=label_net, base='', regresa=False, codigos=codes,
                           vacio=float(empty), cargado=float(full),
                           recoger=float(pickup or 0)/60, dejar=float(deposit or 0)/60))
        # Los puntos del dibujo tienen largo variable; el registro termina siempre igual.
        zeros(r, 4, f'El recurso {label}')
        r.skip(10*r.u16())
        r.skip(14)
        end = RESOURCE_TAIL.search(r.data, r.pos, r.pos+600)
        check(bool(end), f'Final del recurso {label} no reconocido')
        r.pos = end.end()
        if network:
            nodes = names[label_net]
            check(1 <= codes[0] <= len(nodes), f'Nodo base de {label} no reconocido')
            result[-1].update(base=nodes[codes[0]-1], regresa=end[1] == b'\x01')
    return result

def read_locations(r, n):
    result, stops = [], []
    for idx in range(n):
        start = r.pos
        label = name(r)
        stops.extend(read_downtimes(r, label))
        figure, point = graphic(r.data, r.pos)
        r.skip(18)  # Tipo, cantidad de gráficos y dimensiones.
        # La parte gráfica tiene tamaño variable. Buscar un final de registro
        # con capacidad válida, patrón observado e índice consecutivo.
        candidates = []
        for found in LOC_TAIL.finditer(r.data, r.pos):
            pos = found.start()
            if int.from_bytes(found[2], 'little') != idx:
                continue
            for size in range(1, 17):
                off = pos-size-2
                if off < r.pos:
                    continue
                probe = Reader(r.data, off)
                try:
                    value = probe.string()
                except FormatError:
                    continue
                if probe.pos == pos and re.fullmatch(r'(?i)INF|INFINITE|[1-9][0-9]*',value):
                    candidates.append((value,off,pos+LOC_TAIL_SIZE,found[1][0]))
        check(len(candidates)==1, f'Final ambiguo de locación {label}: {len(candidates)} candidatos')
        capacity, offset, r.pos, leaving = candidates[0]
        result.append(dict(nombre=label, capacidad=capacity, salida=EXITS.get(leaving, f'número {leaving}'), figura=figure, posicion=point, offset=start, offset_capacidad=offset))
    return result, stops

def read_processes(r, n, entities, locations):
    """Procesos con todas sus rutas. Un registro vacío, que dejan algunos Guardar como, se omite."""
    def entity(index, kind):
        check(kind in (0, 1, 3), 'Entidad de proceso no reconocida')
        return 'ALL' if kind == 3 else ref(entities, index) if index else ''
    result = []
    for _ in range(n):
        start = r.pos
        label, place = entity(r.u16(), r.u16()), r.u16()
        if not place:
            r.require(bytes(8-6)+b'\x01'+bytes(38))
            continue
        row = dict(entidad=label, locacion=ref(locations, place), operacion='\n'.join(lines(r)).strip('\n'), rutas=[], offset=start)
        routes = r.u16()
        check(1 <= routes <= 200, 'Cantidad de rutas no reconocida')
        block = 0
        for _ in range(routes):
            dest, condition = r.u16(), r.string()
            zeros(r, 2, 'Una ruta')
            chance = r.string()
            zeros(r, 10, 'Una ruta')
            output = entity(r.u16(), r.u16())
            r.skip(8*r.u16())
            movement = [l for l in lines(r) if l.strip()]
            quantity = r.string()
            r.require(b'\x00' if dest else b'\x01')
            code, first = u32(r), r.u16()
            block += first
            check(code in RULES, 'Una regla de ruta no se reconoce en este .mod')
            rule = {'IF': f'IF {condition}', 'PROB': chance}.get(RULES[code], RULES[code])
            if first or RULES[code] == 'FIRST':
                rule += (', ' if RULES[code] == 'IF' else ' ')+(quantity or '1')
            row['rutas'].append(dict(bloque=str(max(block, 1)), salida=output, destino=ref(locations, dest) if dest else 'EXIT',
                                     regla=rule, movimiento=movement, cantidad=quantity))
        zeros(r, 2, 'El final de un proceso')
        result.append(row)
    return result

def read_shifts(data, start, files, locations, resources):
    """Asignaciones de turno, casi al final del archivo. Busca el único registro con esa forma."""
    found = {}
    for pos in range(max(start, len(data)-4000), len(data)-20):
        r = Reader(data, pos)
        try:
            n, rows = r.u16(), []
            if not 1 <= n <= 50:
                continue
            for _ in range(n):
                places, people = _pairs(r, locations), _pairs(r, resources)
                shifts = _indices(r, len(files))
                priorities = [r.string() for _ in range(4)]
                check((places or people) and shifts and all(p.isdecimal() for p in priorities), '')
                rows.append((places, people, files[shifts[0]-1], ','.join(priorities)))
                break
        except (FormatError, StopIteration):
            continue
        found[pos] = rows, n
    if len(found) != 1:
        return None
    rows, n = next(iter(found.values()))
    return rows if n == 1 else None

def _pairs(r, items):
    n, result = r.u16(), []
    check(n <= len(items), '')
    for _ in range(n):
        result.append(ref(items, r.u16()))
        r.u16()
    return result

def _indices(r, top):
    n = r.u16()
    check(1 <= n <= 20, '')
    result = []
    for _ in range(n):
        result.append(r.u16())
        r.u16()
        check(1 <= result[-1] <= top, '')
    return result

def parse(data):
    r = Reader(data)
    r.require(SIGNATURE)
    title, duration, graphics, schedule = read_header(r)
    options = Reader(data, r.pos)
    replicas = options.string()
    r.pos = options.pos
    clock = clock_precision(options)
    block = r.take(39)
    units, feet = block[2], block[29]
    opening, closing = lines(r), lines(r)
    r.skip(66)
    baseline = r.string()
    check(baseline.startswith('Baseline'), 'Escenario base no reconocido')
    files, variables, attributes = read_symbols(r)
    entities = []
    for _ in range(count(r,'entidades')):
        start = r.pos
        label = name(r)
        r.skip(6)
        speed = r.string()
        check(bool(re.fullmatch(r'\d+(?:\.\d+)?',speed)), 'Velocidad no reconocida')
        figure = graphic(r.data, r.pos)[0]
        r.skip(2)
        for _ in range(100):  # Una entidad puede tener varias figuras.
            r.skip(38)
            dimensions = [r.string(),r.string()]
            check(all(re.fullmatch(r'\d+(?:\.\d+)?',s) for s in dimensions),'Dimensiones no reconocidas')
            if not r.u16():
                break
            r.pos -= 2
        r.skip(10)
        entities.append(dict(nombre=label, velocidad=speed, figura=figure, offset=start))
    locations, stops = read_locations(r,count(r,'locaciones'))
    arrivals = []
    for _ in range(count(r,'arribos')):
        start = r.pos
        entity = ref(entities,r.u16())
        check(r.u16()==1,'Variante de arribo no admitida')
        location = ref(locations,r.u16())
        frequency, occurrences, quantity, first = [r.string() for _ in range(4)]
        check(bool(frequency) and bool(re.fullmatch(r'(?i)INF|[1-9]\d*',occurrences)) and bool(re.fullmatch(r'[1-9]\d*',quantity)), 'Arribo no reconocido')
        r.skip(49)
        arrivals.append(dict(entidad=entity,locacion=location,frecuencia=frequency,ocurrencias=occurrences,cantidad=quantity,primera_vez=first,offset=start))
    networks, paths, interfaces, nodes = read_networks(r, locations)
    resources = read_resources(r, networks, nodes)
    processes = read_processes(r, count(r,'procesos'), entities, locations)
    check(r.data[r.pos:r.pos+4] == SIGNATURE, 'No se encontró la marca esperada al final de los procesos')
    calendars = [f for f in files if f.lower().endswith(('.sft', '.pmcal'))]
    shifts = read_shifts(data, r.pos, files, locations, resources) if calendars else []
    return dict(formato='promodel-next-mod', titulo=title, inicial='\n'.join(opening).strip(), final='\n'.join(closing).strip(), duracion_texto=duration, horario=schedule, tiempo=UNITS.get(units, ''), distancia={1: 'Pies', 2: 'Metros'}.get(feet, ''), replicas=replicas, reloj=clock,
                biblioteca=re.split(r'[\\/]', graphics)[-1], entidades=entities, locaciones=locations, arribos=arrivals, procesos=processes,
                redes=paths, interfaces=interfaces, recursos=resources, variables=variables, atributos=attributes,
                paros=stops, turnos=shifts, calendarios=calendars, bytes_finales_no_interpretados=len(data)-r.pos)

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


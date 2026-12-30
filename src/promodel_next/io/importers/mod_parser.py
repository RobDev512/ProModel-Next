"""Lector de los .mod de ProModel: tablas con nombres a partir de lo que entrega `formato_mod`.

Se probó con archivos de ProModel 2008 a 2016. Ante un valor inesperado se detiene con FormatError,
en lugar de adivinar.
"""
from datetime import date
import re
import struct

from ..formato_mod import BANDA, CONTADOR, FIGURA, LUZ, PUNTO, REGLAS, ROTULO, FormatError, leer
from .binary_reader import Reader

UNITS = {1: 'Segundos', 2: 'Minutos', 3: 'Horas', 4: 'Días'}
SHORT = {1: 'seg', 2: 'min', 3: 'hr', 4: 'día'}
KINDS = {2: 'Integer', 4: 'Real'}
CLOCK = {3: '0.01', 4: '0.001'}
EXITS = {1: '', 2: 'FIFO'}  # Regla de salida de una locación.
SELECT = {0: '', 1: 'Aleatorio', 2: 'Por Turno', 3: 'Primera'}
ENTITY, ALL = 1, 3
SHAPES = {1: 'Discreta', 2: 'Continua'}

def check(condition, message):
    if not condition:
        raise FormatError(message)

def ref(items, index):
    check(1 <= index <= len(items), f'Referencia fuera de rango: {index}')
    return items[index-1]['nombre']

def joined(lines):
    return '\n'.join(lines).strip('\n')

def clock_precision(value, unit):
    """Precisión del reloj, o vacío si no se conoce."""
    if value not in CLOCK or unit not in UNITS:
        return ''
    return f'{CLOCK[value]} '+('segundo', 'minuto', 'hora', 'día')[unit-1]

def read_schedule(mode, raw):
    """Inicio y fin: segundo, minuto, hora, día, mes, año, día de la semana y semana (o día del año)."""
    schedule = {'modo': mode}
    first, last = (struct.unpack_from('<9i', raw, 36*i) for i in range(2))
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
    return schedule

def place(shape):
    """Punto donde empieza un gráfico, o None."""
    if shape['tipo'] == BANDA:
        shape = shape['puntos'][0] if shape['puntos'] else {}
    elif shape['tipo'] not in (FIGURA, CONTADOR, ROTULO, LUZ, PUNTO, 8):
        return None
    x, y = shape.get('x'), shape.get('y')
    return (x, y) if x is not None and max(abs(x), abs(y)) <= 100000 else None

def figure(shapes):
    return next((g['figura'] for g in shapes if g.get('tipo') == FIGURA and 1 <= g['figura'] <= 999), 0)

def cost(value, unit):
    """Costo como lo escribe el texto de ProModel, por ejemplo 15/hr."""
    return f"{value}/{SHORT.get(unit, 'hr')}" if value.strip() else ''

def belt(shapes):
    """Datos del transportador si la locación lo es."""
    g = next((g for g in shapes if g['tipo'] == BANDA and g['banda']), None)
    return g and dict(largo=g['largo'], velocidad=g['velocidad'], acumula=bool(g['acumula']),
                      orientacion='ancho' if g['transversal'] else 'largo')

def read_locations(rows):
    result = []
    for row in rows:
        shapes = row.get('graficos', [])
        rules = [EXITS.get(row['salida'], f"número {row['salida']}"), SELECT.get(row['seleccion'], '') if row['hijas'] else '']
        check(re.fullmatch(r'.+', row['capacidad']), f"Capacidad de {row['nombre']} no reconocida")
        result.append(dict(
            nombre=row['nombre'], capacidad=row['capacidad'], unidades=str(row['unidades']), salida=rules[0],
            reglas=f'Más Tiempo, {rules[0]}, {rules[1]}' if any(rules) else '', costos=cost(row['costo'], row['costo_unidad']),
            figura=figure(shapes), posicion=next(filter(None, map(place, shapes)), None), banda=belt(shapes)))
    return result

def read_stops(rows, field, names=None):
    """Fallas: (nombre, frecuencia, primera vez, lógica, prioridad). Las deshabilitadas se separan."""
    active, disabled = [], []
    for row in rows:
        for stop in row[field]:
            data = row['nombre'], stop['cada'], stop['primera'], joined(stop['logica']), stop.get('prioridad', '')
            (disabled if stop['a'] else active).append(data)
    return active, disabled

def read_networks(rows, locations):
    paths, interfaces = [], []
    for row in rows:
        label, nodes = row['nombre'], row['nodos']
        for s in row['tramos']:
            paths.append((label, 'Sobrepasar' if row['rebasa'] else 'No Sobrepasar', 'Velocidad & Distancia' if row['por_velocidad'] else 'Tiempo',
                          ref(nodes, s['desde']), ref(nodes, s['hasta']), 'Bi' if s['doble'] else 'Uni', s['distancia'], s['factor']))
        for i in row['interfaces']:
            interfaces.append((label, ref(nodes, i['nodo']), ref(locations, i['locacion'])))
    limits = [f"{r['nombre']}.{n['nombre']}" for r in rows for n in r['nodos'] if n['limite'].strip()]
    points = {r['nombre']: {n['nombre']: (n['x'], n['y']) for n in r['nodos']} for r in rows}
    return paths, interfaces, limits, points

def read_resources(rows, networks):
    result = []
    for row in rows:
        network = networks[row['red']-1] if row['red'] else None
        check(row['red'] <= len(networks), f"Recurso {row['nombre']} no reconocido")
        result.append(dict(
            nombre=row['nombre'], unidades=row['unidades'], red=network['nombre'] if network else '',
            base=ref(network['nodos'], row['base']) if network else '', regresa=bool(network and row['regresa']),
            vacio=row['vacio'] or '150', cargado=row['cargado'] or '150', recoger=row['recoger'] or '0', dejar=row['dejar'] or '0',
            costo_hora=cost(row['costo_hora'], row['costo_unidad']), costo_uso=row['costo_uso'],
            logica_nodos=any(joined(n['entrada']+n['salida']).strip() for n in row['nodos'])))
    return result

def read_processes(rows, entities, locations):
    """Procesos con todas sus rutas. Un registro vacío, que dejan algunos Guardar como, se omite."""
    def entity(index, kind):
        check(kind in (0, ENTITY, ALL), 'Entidad de proceso no reconocida')
        return 'ALL' if kind == ALL else ref(entities, index) if index else ''
    result = []
    for row in rows:
        if not row['locacion'] or row['fin'] >> 8:  # La lógica de interrupción se avisa aparte.
            continue
        data = dict(entidad=entity(row['entidad'], row['clase']), locacion=ref(locations, row['locacion']),
                    operacion=joined(row['logica']), rutas=[])
        block = 0
        for r in row['rutas']:
            if not r['regla'] and not r['final']:
                continue
            check(not r['regla'] or r['regla'] in REGLAS, 'Una regla de ruta no se reconoce en este .mod')
            block += r['primera'] & 0xFF
            separate = '*' if r['primera'] >> 8 or data['rutas'] and data['rutas'][-1]['bloque'] == f'{block}*' else ''
            name = REGLAS.get(r['regla'], 'FIRST')  # Una salida sin regla es la única del bloque.
            rule = {'IF': f"IF {r['condicion']}", 'PROB': r['probabilidad']}.get(name, name)
            if r['primera'] or name == 'FIRST':
                rule += (', ' if name == 'IF' else ' ')+(r['cantidad'] or '1')
            target = ref(locations, r['destino']) if r['destino'] else r['destino_escrito'] or 'EXIT'
            data['rutas'].append(dict(bloque=f'{max(block, 1)}{separate}', salida=entity(r['salida'], r['salida_clase']), destino=target,
                                      regla=rule, movimiento=[l for l in r['movimiento'] if l.strip()], cantidad=r['cantidad']))
        result.append(data)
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
            places, people = _pairs(r, locations), _pairs(r, resources)
            shifts = _indices(r, len(files))
            priorities = [r.string() for _ in range(4)]
            check((places or people) and shifts and all(p.isdecimal() for p in priorities), '')
            rows.append((places, people, files[shifts[0]-1], ','.join(priorities)))
        except (FormatError, ValueError):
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
    m, end = leer(data)
    check(re.fullmatch(r'\s*(?:\d*\.?\d+(?:\s*[^\W\d]+)?)?\s*', m['duracion']), 'Duración no reconocida')
    entities, raw = m['entidades'], m['locaciones']
    check(entities and raw, 'El modelo no tiene entidades o locaciones')
    locations = read_locations(raw)
    paths, interfaces, limits, points = read_networks(m['redes'], raw)
    stops = {f'paros{suffix}_{name}': read_stops(rows, field) for name, rows, field, suffix in (
        ('locaciones', raw, 'paros_reloj', ''), ('recursos', m['recursos'], 'paros_reloj', ''),
        ('locaciones', raw, 'paros_uso', '_uso'), ('recursos', m['recursos'], 'paros_uso', '_uso'))}
    unsupported = [(what, [l['nombre'] for l in raw if l[field]]) for what, field in (
        ('fallas por número de entradas', 'paros_entradas'), ('tiempos de preparación', 'preparaciones'))]
    unsupported += [('lógica al quitarle un recurso o su lugar a una entidad', [
        ref(raw, p['locacion']) for p in m['procesos'] if p['locacion'] and p['fin'] >> 8])]
    unsupported += [('límite de entidades en un nodo', limits), ('lógica al entrar o salir de un nodo', [
        r['nombre'] for r in m['recursos'] if any(joined(n['entrada']+n['salida']).strip() for n in r['nodos'])])]
    unsupported += [('prioridad de una ruta', list(dict.fromkeys(
        ref(raw, p['locacion']) for p in m['procesos'] if p['locacion'] and any(r['prioridad'].strip() not in ('', '0') for r in p['rutas']))))]
    files = [f['nombre'] for f in m['archivos']]
    calendars = [f for f in files if f.lower().endswith(('.sft', '.pmcal'))]
    arrivals = []
    for a in m['arribos']:
        if not a['entidad']:
            continue
        cycle = ref(m['ciclos'], a['ciclo']) if a['ciclo'] else ''
        arrivals.append(dict(entidad=ref(entities, a['entidad']), locacion=ref(raw, a['locacion']), frecuencia=a['frecuencia'], ocurrencias=a['ocurrencias'],
                             cantidad=a['cantidad']+(f'; {cycle}' if cycle else ''), primera_vez=a['primera'], logica=joined(a['logica'])))
    return dict(
        formato='promodel-next-mod', titulo=m['titulo'], inicial=joined(m['inicial']).strip(), final=joined(m['final']).strip(),
        duracion_texto=m['duracion'].strip(), calentamiento=m['calentamiento'].strip(),
        horario=read_schedule(m['modo'], m['fechas']) if 'fechas' in m else None, tiempo=UNITS.get(m['tiempo'], ''),
        distancia={1: 'Pies', 2: 'Metros'}.get(m['distancia'], ''), replicas=m['replicas'], reloj=clock_precision(m['precision'], m['reloj']),
        biblioteca=re.split(r'[\\/]', m['biblioteca'])[-1],
        entidades=[dict(nombre=e['nombre'], velocidad=e['velocidad'], costos=e['costo'], figura=figure(e['graficos']),
                        medida=[e['graficos'][0]['largo_real'], e['graficos'][0]['ancho_real']] if e['graficos'] else None) for e in entities],
        locaciones=locations, arribos=arrivals, procesos=read_processes(m['procesos'], entities, raw),
        redes=paths, interfaces=interfaces, puntos_redes=points, recursos=read_resources(m['recursos'], m['redes']),
        variables=[(v['nombre'], KINDS.get(v['tipo'], 'desconocido'), v['inicial']) for v in m['variables']],
        contadores=[(v['nombre'], *place(v['grafico'])) for v in m['variables'] if v['hay'] and place(v['grafico'])],
        atributos=[(a['nombre'], KINDS.get(a['tipo'], 'desconocido'), 'Entidad' if a['clase'] == 1 else 'Locación') for a in m['atributos']],
        arreglos=[(a['nombre'], [d['n'] for d in a['dimensiones']], KINDS.get(a['tipo'], 'desconocido')) for a in m['arreglos']],
        macros=[(a['nombre'], joined(a['texto'])) for a in m['macros']],
        subrutinas=[(s['nombre'], [(p['nombre'], KINDS.get(p['tipo'], 'Real')) for p in s['parametros']], joined(s['logica'])) for s in m['subrutinas']],
        distribuciones=[(d['nombre'], SHAPES.get(d['tipo'], ''), bool(d['acumulada']), [(f['a'], f['b']) for f in d['filas']]) for d in m['distribuciones']],
        ciclos=[(c['nombre'], bool(c['por_cantidad']), bool(c['acumulada']), [(f['b'], f['a']) for f in c['filas']]) for c in m['ciclos']],
        funciones=[(t['nombre'], [(f['a'], f['b']) for f in t['filas']]) for t in m['tablas']],
        **{k: v[0] for k, v in stops.items()}, deshabilitadas=[s[0] for v in stops.values() for s in v[1]], sin_equivalente=[(w, n) for w, n in unsupported if n],
        turnos=read_shifts(data, end, files, raw, m['recursos']) if calendars else [], calendarios=calendars,
        bytes_finales_no_interpretados=len(data)-end)

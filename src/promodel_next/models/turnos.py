"""Turnos, descansos y fallas (esquema 15).

Project.turnos asocia un nombre con {"dias": [0..6], "inicio", "fin", "descansos": [[inicio, fin], ...]}.
Las horas son minutos del día. Un fin menor o igual que el inicio termina al día siguiente.

Project.disponibilidad es {"inicio": [día, minuto], "locaciones": {id: ficha}, "recursos": {nombre: ficha}}.
Una ficha es {"turno": nombre o "", "fallas": [{"nombre", "base", "cada", "dura"}, ...]}. Lo que no
aparece ahí está siempre disponible.

Desde el esquema 19 hay dos datos opcionales. "termina": True en la ficha de una locación hace que
espere a quedar vacía antes de parar. "desde": "inicio" en una falla por reloj cuenta la siguiente
desde que empezó la anterior, no desde que terminó. Así funcionan las fallas de ProModel.
"""
import math
import re

DIAS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
CORTOS = ("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom")
DIA, SEMANA = 1440, 10080
BASES = {"reloj": "Reloj", "uso": "Horas de uso"}
DESDE = {"fin": "La reparación", "inicio": "La falla anterior"}
NOMBRE = r"[^\W\d][\w ]{0,39}"


def vacia():
    return {"inicio": [0, 480], "locaciones": {}, "recursos": {}}


def nueva_ficha():
    return {"turno": "", "fallas": []}


def hora(minuto):
    return f"{int(minuto) // 60 % 24:02d}:{int(minuto) % 60:02d}"


def leer_hora(texto):
    """Minuto del día de 8, 8:30 u 08:30. También 24:00 como fin del día."""
    m = re.fullmatch(r"\s*(\d{1,2})(?:[:.](\d{2}))?\s*", texto)
    valor = int(m[1])*60+int(m[2] or 0) if m else -1
    if not m or int(m[2] or 0) > 59 or not 0 <= valor <= DIA:
        raise ValueError(f"Hora inválida: {texto.strip() or 'vacía'}. Usa el formato 08:30.")
    return valor % DIA


def leer_descansos(texto):
    """Lista de descansos escrita como 10:00-10:15, 13:00-13:30."""
    pares = []
    for parte in (p for p in re.split(r"[,;]", texto) if p.strip()):
        horas = re.split(r"\s*(?:-|–|a)\s*", parte.strip())
        if len(horas) != 2:
            raise ValueError(f"Descanso inválido: {parte.strip()}. Usa 10:00-10:15, 13:00-13:30.")
        pares.append([leer_hora(h) for h in horas])
    return pares


def escribir_descansos(pares):
    return ", ".join(f"{hora(a)}-{hora(b)}" for a, b in pares)


def escribir_dias(dias):
    """Lun–Vie, o Lun, Mié, Vie."""
    if len(dias) > 2 and dias == list(range(dias[0], dias[-1]+1)):
        return f"{CORTOS[dias[0]]}–{CORTOS[dias[-1]]}"
    return ", ".join(CORTOS[d] for d in dias)


def _entero(v, tope):
    return type(v) is int and 0 <= v < tope


def validar_turno(nombre, t):
    if not isinstance(nombre, str) or not re.fullmatch(NOMBRE, nombre) or nombre != nombre.strip():
        raise ValueError("Escribe un nombre de turno de hasta 40 letras, por ejemplo Matutino.")
    if not isinstance(t, dict) or set(t) != {"dias", "inicio", "fin", "descansos"}:
        raise ValueError(f"{nombre}: datos de turno inválidos.")
    dias = t["dias"]
    if not isinstance(dias, list) or not dias or any(not _entero(d, 7) for d in dias) or dias != sorted(set(dias)):
        raise ValueError(f"{nombre}: elige al menos un día.")
    if not _entero(t["inicio"], DIA) or not _entero(t["fin"], DIA):
        raise ValueError(f"{nombre}: horario inválido.")
    duracion = (t["fin"]-t["inicio"]) % DIA or DIA
    previo = 0
    if not isinstance(t["descansos"], list):
        raise ValueError(f"{nombre}: descansos inválidos.")
    for d in t["descansos"]:
        if not isinstance(d, list) or len(d) != 2 or any(not _entero(v, DIA) for v in d):
            raise ValueError(f"{nombre}: descansos inválidos.")
        a = (d[0]-t["inicio"]) % DIA
        b = a+(d[1]-d[0]) % DIA
        if a == b or b > duracion:
            raise ValueError(f"{nombre}: el descanso {hora(d[0])}-{hora(d[1])} debe quedar dentro del turno.")
        if a < previo:
            raise ValueError(f"{nombre}: escribe los descansos en orden y sin encimarlos.")
        previo = b
    if sum((b-a) % DIA for a, b in t["descansos"]) >= duracion:
        raise ValueError(f"{nombre}: los descansos ocupan todo el turno.")


def validar(turnos, disponibilidad, recursos, locaciones):
    if not isinstance(turnos, dict):
        raise ValueError("Catálogo de turnos inválido.")
    for nombre, t in turnos.items():
        validar_turno(nombre, t)
    if len({n.casefold() for n in turnos}) != len(turnos):
        raise ValueError("Hay dos turnos con el mismo nombre.")
    d = disponibilidad
    if not isinstance(d, dict) or set(d) != {"inicio", "locaciones", "recursos"}:
        raise ValueError("Disponibilidad inválida.")
    if not isinstance(d["inicio"], list) or len(d["inicio"]) != 2 or not _entero(d["inicio"][0], 7) or not _entero(d["inicio"][1], DIA):
        raise ValueError("Inicio de la simulación inválido.")
    for clase, claves in (("locaciones", locaciones), ("recursos", recursos)):
        if not isinstance(d[clase], dict) or not d[clase].keys() <= set(claves):
            raise ValueError(f"Disponibilidad de {clase} inválida.")
        for ficha in d[clase].values():
            if (not isinstance(ficha, dict) or set(ficha)-{"termina"} != {"turno", "fallas"} or not isinstance(ficha["fallas"], list)
                    or type(ficha.get("termina", False)) is not bool or (clase == "recursos" and "termina" in ficha)):
                raise ValueError(f"Disponibilidad de {clase} inválida.")
            if ficha["turno"] != "" and ficha["turno"] not in turnos:
                raise ValueError(f"No existe el turno {ficha['turno']}.")
            for f in ficha["fallas"]:
                validar_falla(f, clase)


def validar_falla(f, clase):
    if not isinstance(f, dict) or set(f)-{"desde"} != {"nombre", "base", "cada", "dura"} or any(not isinstance(v, str) for v in f.values()):
        raise ValueError("Datos de falla inválidos.")
    if not re.fullmatch(NOMBRE, f["nombre"]) or f["nombre"] != f["nombre"].strip():
        raise ValueError("Escribe un nombre de falla de hasta 40 letras, por ejemplo Falla mecánica.")
    if f["base"] not in BASES or (clase == "recursos" and f["base"] != "reloj"):
        raise ValueError(f"{f['nombre']}: los recursos solo admiten fallas por tiempo transcurrido.")
    if f.get("desde", "fin") not in DESDE or (f["base"] == "uso" and f.get("desde") == "inicio"):
        raise ValueError(f"{f['nombre']}: solo una falla por reloj se cuenta desde el inicio de la anterior.")
    for campo, texto in (("cada", "Ocurre cada"), ("dura", "Reparación")):
        if not f[campo].strip():
            raise ValueError(f"{f['nombre']}, {texto}: escribe un tiempo, por ejemplo e(4) hr.")


# Cambios del modelo -----------------------------------------------------

def ficha(proyecto, clase, clave):
    return proyecto.disponibilidad[clase].get(clave) or nueva_ficha()


def guardar_ficha(proyecto, clase, clave, datos):
    """Una ficha sin turno ni fallas no se guarda. Los datos opcionales se escriben solo cuando se usan."""
    if not datos.get("termina"):
        datos.pop("termina", None)
    for f in datos["fallas"]:
        if f.get("desde") == "fin":
            del f["desde"]
    if datos["turno"] or datos["fallas"]:
        proyecto.disponibilidad[clase][clave] = datos
    else:
        proyecto.disponibilidad[clase].pop(clave, None)


def fichas(proyecto):
    return [f for clase in ("locaciones", "recursos") for f in proyecto.disponibilidad[clase].values()]


def citas(proyecto, nombre):
    nombres = {l["id"]: l["nombre"] for l in proyecto.locaciones}
    return [nombres.get(k, k) for clase in ("locaciones", "recursos")
            for k, f in proyecto.disponibilidad[clase].items() if f["turno"] == nombre]


def guardar_turno(proyecto, anterior, nombre, datos):
    """Crea (anterior None) o modifica un turno y actualiza a quien lo usa."""
    validar_turno(nombre, datos)
    if any(n.casefold() == nombre.casefold() for n in proyecto.turnos if n != anterior):
        raise ValueError("Ya existe un turno con ese nombre.")
    if anterior is None:
        proyecto.turnos[nombre] = datos
        return
    proyecto.turnos = {nombre if n == anterior else n: datos if n == anterior else t for n, t in proyecto.turnos.items()}
    for f in fichas(proyecto):
        if f["turno"] == anterior:
            f["turno"] = nombre


def eliminar_turno(proyecto, nombre):
    usan = citas(proyecto, nombre)
    if usan:
        raise ValueError(f"{nombre} está asignado a {', '.join(usan[:4])}{'…' if len(usan) > 4 else ''}. Cambia primero su turno.")
    del proyecto.turnos[nombre]


# Calendario -------------------------------------------------------------

class Calendario:
    """Convierte un turno en intervalos de trabajo sobre la semana y la hora de inicio."""

    def __init__(self, turno, inicio):
        self.origen = inicio[0]*DIA+inicio[1]
        largo = (turno["fin"]-turno["inicio"]) % DIA or DIA
        cortes = [0]
        for a, b in turno["descansos"]:
            cortes += [(a-turno["inicio"]) % DIA, (a-turno["inicio"]) % DIA+(b-a) % DIA]
        cortes.append(largo)
        tramos = []
        for dia in turno["dias"]:
            base = dia*DIA+turno["inicio"]
            for a, b in zip(cortes[::2], cortes[1::2]):
                a, b = base+a, base+b
                if a < b:
                    tramos += [(a, min(b, SEMANA)), (0, b-SEMANA)] if b > SEMANA > a else [(a % SEMANA, a % SEMANA+b-a)]
        self.tramos = []
        for a, b in sorted(tramos):
            if self.tramos and a <= self.tramos[-1][1]:
                self.tramos[-1][1] = max(b, self.tramos[-1][1])
            else:
                self.tramos.append([a, b])
        self.siempre = self.tramos == [[0, SEMANA]]
        # Un turno que cruza la medianoche del domingo no se interrumpe ahí.
        self.cambios = [] if self.siempre else sorted(
            {m % SEMANA for a, b in self.tramos for m in (a, b)} -
            ({0} if self.tramos[0][0] == 0 and self.tramos[-1][1] == SEMANA else set()))

    def activo(self, t):
        m = (self.origen+t) % SEMANA
        return any(a <= m < b for a, b in self.tramos)

    def siguiente(self, t):
        """Primer cambio estrictamente posterior a t, o infinito."""
        if not self.cambios:
            return math.inf
        absoluto = self.origen+t
        semana = math.floor(absoluto/SEMANA)*SEMANA
        for vuelta in (semana, semana+SEMANA):
            for m in self.cambios:
                if vuelta+m > absoluto:
                    return float(vuelta+m-self.origen)
        return math.inf


def fecha(proyecto, t):
    """Día y hora del reloj, como Mar 14:05."""
    dia, minuto = proyecto.disponibilidad["inicio"]
    m = int(dia*DIA+minuto+t+1e-9)
    return f"{CORTOS[m // DIA % 7]} {hora(m % DIA)}"

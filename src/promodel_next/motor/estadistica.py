"""Intervalos de confianza con la t de Student, sin dependencias."""
from math import ceil, exp, lgamma, log, log1p, sqrt
from statistics import NormalDist, mean, stdev

NIVELES = (90, 95, 99)


def _beta(a, b, x):
    """Beta incompleta regularizada por fracción continua (Lentz)."""
    if x <= 0 or x >= 1:
        return float(x >= 1)
    if x > (a+1)/(a+b+2):
        return 1-_beta(b, a, 1-x)
    frente = exp(lgamma(a+b)-lgamma(a)-lgamma(b)+a*log(x)+b*log1p(-x))/a
    minimo, c, d = 1e-300, 1., 1-(a+b)*x/(a+1)
    d = 1/(d if abs(d) > minimo else minimo)
    total = d
    for m in range(1, 500):
        for num in (m*(b-m)*x/((a+2*m-1)*(a+2*m)), -(a+m)*(a+b+m)*x/((a+2*m)*(a+2*m+1))):
            d = 1+num*d
            d = 1/(d if abs(d) > minimo else minimo)
            c = 1+num/c
            c = c if abs(c) > minimo else minimo
            total *= c*d
        if abs(c*d-1) < 1e-15:
            break
    return frente*total


def cuantil_t(nivel, grados):
    """Valor de t que deja `nivel` % al centro."""
    cola = 1-nivel/100
    bajo, alto = 0., 2.
    while _beta(grados/2, .5, grados/(grados+alto*alto)) > cola:
        alto *= 2
    for _ in range(200):
        medio = (bajo+alto)/2
        if medio in (bajo, alto):
            break
        if _beta(grados/2, .5, grados/(grados+medio*medio)) > cola:
            bajo = medio
        else:
            alto = medio
    return (bajo+alto)/2


def intervalo(valores, nivel=95):
    """Resumen de una muestra. Con un solo valor no hay desviación ni intervalo."""
    n, media = len(valores), mean(valores)
    datos = dict(n=n, media=media, minimo=min(valores), maximo=max(valores), desviacion=None, mitad=None)
    if n > 1:
        datos["desviacion"] = s = stdev(valores)
        datos["mitad"] = cuantil_t(nivel, n-1)*s/sqrt(n)
    return datos


def replicas_para(datos, nivel=95, precision=.05):
    """Réplicas aproximadas para que el intervalo mida ± `precision` de la media, o None."""
    if datos["desviacion"] is None or not datos["media"]:
        return None
    meta = abs(datos["media"])*precision
    if datos["mitad"] <= meta:
        return datos["n"]
    n = max(2, ceil((NormalDist().inv_cdf(.5+nivel/200)*datos["desviacion"]/meta)**2))
    while n < 1_000_000 and cuantil_t(nivel, n-1)*datos["desviacion"]/sqrt(n) > meta:
        n += max(1, n//200)
    return max(n, datos["n"]+1)


def indicadores(r):
    """Medidas de una réplica que se pueden comparar: {(grupo, nombre): valor o None}."""
    datos = {("General", "Salidas"): r["salidas"], ("General", "Tiempo medio (min)"): r["tiempo_medio"],
             ("General", "En el sistema al final"): r["generadas"]-r["salidas"]}
    if len(r["entidades"]) > 1:
        for n, e in r["entidades"].items():
            datos["Entidad", f"Salidas · {n}"] = e["salidas"]
            datos["Entidad", f"Tiempo medio · {n} (min)"] = e["tiempo"]/e["medidas"] if e["medidas"] else None
    for n, v in r["ocupacion_media"].items():
        datos["Locación", f"Contenido medio · {n}"] = v
        if n in r["utilizacion"]:
            datos["Locación", f"Utilización · {n} (%)"] = 100*r["utilizacion"][n]
    for n, g in r["recursos"].items():
        datos["Recurso", f"Utilización · {n} (%)"] = 100*g["utilizacion"]
        datos["Recurso", f"Espera media · {n} (min)"] = g["espera_media"]
    for f in r["paros"]:
        datos["Disponibilidad", f"Disponible · {f['nombre']} (%)"] = 100*f["disponible"]
    for n, v in r["variables"].items():
        datos["Variable", f"Media · {n}"] = v["media"]
        datos["Variable", f"Final · {n}"] = v["final"]
    return datos


def resumir(filas, nivel=95):
    """Intervalo de cada indicador entre réplicas. Omite los que no se midieron en todas."""
    listas = [indicadores(r) for r in filas]
    return {k: intervalo([d[k] for d in listas], nivel) for k in listas[0]
            if all(d.get(k) is not None for d in listas)}


def comparar(base, otro, nivel=95):
    """Diferencia otro − base réplica a réplica, con la misma semilla en ambos."""
    datos = intervalo([b-a for a, b in zip(base, otro)], nivel)
    if datos["mitad"] is None:
        datos["cambio"] = None
    else:
        bajo, alto = datos["media"]-datos["mitad"], datos["media"]+datos["mitad"]
        datos["cambio"] = 1 if bajo > 1e-12 else -1 if alto < -1e-12 else 0
    return datos

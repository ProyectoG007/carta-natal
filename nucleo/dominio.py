"""Núcleo: reglas puras de la carta. Sin librerías de cálculo ni nombres de proveedores, países o marcas."""
from dataclasses import dataclass, field

SIGNOS = ["Aries", "Tauro", "Géminis", "Cáncer", "Leo", "Virgo",
          "Libra", "Escorpio", "Sagitario", "Capricornio", "Acuario", "Piscis"]
CUERPOS = ["sol", "luna", "mercurio", "venus", "marte", "jupiter", "saturno", "urano", "neptuno", "pluton", "nodo_norte"]
PLANETAS_ASPECTOS = CUERPOS[:10]          # el nodo no forma aspectos en F1
ASPECTOS = {"conjuncion": 0, "sextil": 60, "cuadratura": 90, "trigono": 120, "oposicion": 180}


def norm(lon):
    return lon % 360.0


def signo_de(lon):
    """signo = parte entera de longitud / 30, longitud en [0, 360)."""
    lon = norm(lon)
    i = int(lon // 30)
    r = lon - i * 30
    g = int(r)
    m = int((r - g) * 60)
    return {"signo": SIGNOS[i], "grado": g, "minuto": m, "longitud": round(lon, 4)}


def casa_de(lon, cuspides):
    """Casa (1-12) que contiene la longitud, dadas las 12 cúspides en orden."""
    lon = norm(lon)
    for i in range(12):
        a, b = norm(cuspides[i]), norm(cuspides[(i + 1) % 12])
        if (a <= lon < b) if a < b else (lon >= a or lon < b):
            return i + 1
    return 12


def aspectos_entre(posiciones, orbes):
    """Un aspecto existe solo si la separación medida entra en el orbe configurado."""
    out = []
    nombres = [c for c in PLANETAS_ASPECTOS if c in posiciones]
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            d = abs(norm(posiciones[a]) - norm(posiciones[b]))
            d = min(d, 360 - d)
            for tipo, ang in ASPECTOS.items():
                orbe = abs(d - ang)
                if orbe <= orbes.get(tipo, 0):
                    out.append({"a": a, "b": b, "tipo": tipo, "orbe": round(orbe, 2)})
    return out


def separar_para_dibujo(angulos, minimo=7.0):
    """Devuelve ángulos de dibujo con al menos `minimo` grados entre vecinos (el dato real no cambia)."""
    items = sorted(angulos.items(), key=lambda kv: kv[1])
    n = len(items)
    if n < 2:
        return dict(angulos)
    # arrancar justo después del mayor hueco, para trabajar en línea recta sin dar la vuelta
    gaps = [((items[(i + 1) % n][1] - items[i][1]) % 360) for i in range(n)]
    k = (gaps.index(max(gaps)) + 1) % n
    items = items[k:] + items[:k]
    base = items[0][1]
    ang = [((v - base) % 360) for _, v in items]
    for _ in range(500):
        movido = False
        for i in range(n - 1):
            gap = ang[i + 1] - ang[i]
            if gap < minimo - 1e-9:
                f = (minimo - gap) / 2
                ang[i] -= f
                ang[i + 1] += f
                movido = True
        if not movido:
            break
    return {key: round((a + base) % 360, 2) for (key, _), a in zip(items, ang)}


@dataclass
class Carta:
    avisos: list = field(default_factory=list)
    momento: dict = field(default_factory=dict)
    resumen: dict = field(default_factory=dict)
    planetas: list = field(default_factory=list)
    casas: list = field(default_factory=list)
    aspectos: list = field(default_factory=list)
    dibujo: dict = field(default_factory=dict)

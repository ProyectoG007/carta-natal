from datetime import datetime, timedelta
from .dominio import (CUERPOS, Carta, aspectos_entre, casa_de, separar_para_dibujo, signo_de, norm)


class ErrorCarta(Exception):
    def __init__(self, codigo, estado, extra=None):
        super().__init__(codigo)
        self.codigo, self.estado, self.extra = codigo, estado, extra or {}


def armar_carta(fecha, hora, lugar, config, efemerides, zonas):
    """fecha: date; hora: time | None; lugar: dict con lat, lon, zona. Devuelve Carta."""
    c = Carta()
    hora_conocida = hora is not None
    local = datetime.combine(fecha, hora) if hora_conocida else datetime.combine(fecha, datetime.min.time()).replace(hour=12)
    r = zonas.resolver(lugar["zona"], local, config.get("hora_repetida", "primera"))
    utc = r["utc"]
    if r["estado"] == "inexistente":
        c.avisos.append("Esa hora no existió en ese lugar y fecha (el reloj se adelantó); se usó la siguiente hora válida.")
    elif r["estado"] == "repetida":
        c.avisos.append("Esa hora ocurrió dos veces ese día (cambio de horario); se usó la primera. Alternativa: %s." % r["alternativa"])
    if fecha.year < 1970:
        c.avisos.append("Para fechas anteriores a 1970 el huso horario es el mejor dato disponible y puede tener diferencias.")
    c.avisos.append("Se usó el huso %s vigente en ese lugar ese día." % _fmt(r["desfase_min"]))
    if not hora_conocida:
        c.avisos.append("Sin hora de nacimiento no hay Ascendente ni casas; se calculó a las 12:00 locales.")

    pos = efemerides.posiciones(utc, CUERPOS)
    sistema = config.get("casas", "placidus")
    cusp = asc = None
    usado = None
    if hora_conocida:
        h = efemerides.casas(utc, lugar["lat"], lugar["lon"], sistema)
        cusp, asc, usado = h
        if usado != sistema:
            c.avisos.append("A esa latitud el sistema %s no se puede calcular; se usaron casas de signos enteros." % sistema)
    lons = {k: v[0] for k, v in pos.items()}
    for k in CUERPOS:
        lon, vel = pos[k]
        d = signo_de(lon)
        d.update({"cuerpo": k, "retrogrado": vel < 0,
                  "casa": casa_de(lon, cusp) if cusp else None})
        c.planetas.append(d)
    if cusp:
        c.casas = [dict(n=i + 1, **signo_de(x)) for i, x in enumerate(cusp)]
    c.aspectos = aspectos_entre(lons, config["orbes"])
    luna = next(p for p in c.planetas if p["cuerpo"] == "luna")
    if luna["grado"] * 60 + luna["minuto"] >= 29 * 60 + 55 or luna["grado"] * 60 + luna["minuto"] <= 5:
        c.avisos.append("La Luna está muy cerca del cambio de signo: pequeñas diferencias de hora o lugar pueden cambiarla.")
    rango = None
    if not hora_conocida:
        a = efemerides.posiciones(zonas.resolver(lugar["zona"], local.replace(hour=0), "primera")["utc"], ["luna"])["luna"][0]
        b = efemerides.posiciones(zonas.resolver(lugar["zona"], local.replace(hour=0) + timedelta(days=1), "primera")["utc"], ["luna"])["luna"][0]
        rango = {"desde": signo_de(a), "hasta": signo_de(b)}
        c.avisos.append("Sin hora, la Luna puede estar en cualquier punto entre %s %d° y %s %d°." % (
            rango["desde"]["signo"], rango["desde"]["grado"], rango["hasta"]["signo"], rango["hasta"]["grado"]))
    c.momento = {"utc": utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "lat": round(lugar["lat"], 2), "lon": round(lugar["lon"], 2),
                 "zona": lugar["zona"], "desfase": _fmt(r["desfase_min"]), "hora_conocida": hora_conocida,
                 "casas_sistema": usado if hora_conocida else None}
    ref = norm(asc) if asc is not None else 0.0
    c.resumen = {"sol": next(p for p in c.planetas if p["cuerpo"] == "sol"), "luna": luna,
                 "ascendente": signo_de(asc) if asc is not None else None,
                 "luna_rango": rango}
    base = {p["cuerpo"]: norm(p["longitud"] - ref) for p in c.planetas}
    c.dibujo = {"referencia": "ascendente" if asc is not None else "aries",
                "angulo_dibujo": separar_para_dibujo(base),
                "casas": [norm(x - ref) for x in cusp] if cusp else None}
    return c


def _fmt(min_):
    s = "-" if min_ < 0 else "+"
    m = abs(min_)
    return "%s%02d:%02d" % (s, m // 60, m % 60)

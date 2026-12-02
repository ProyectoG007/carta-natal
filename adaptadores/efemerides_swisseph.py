import swisseph as swe

_IDS = {"sol": swe.SUN, "luna": swe.MOON, "mercurio": swe.MERCURY, "venus": swe.VENUS, "marte": swe.MARS,
        "jupiter": swe.JUPITER, "saturno": swe.SATURN, "urano": swe.URANUS, "neptuno": swe.NEPTUNE,
        "pluton": swe.PLUTO, "nodo_norte": swe.MEAN_NODE}
_SIS = {"placidus": b"P", "koch": b"K", "signos_enteros": b"W"}


class EfemeridesSwiss:
    """Cálculo con el motor de efemérides en modo analítico (sin archivos de datos): precisión de décimas de segundo de arco."""
    version = "pyswisseph " + swe.version + " (modo analítico)"

    def _jd(self, utc):
        return swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60 + utc.second / 3600)

    def posiciones(self, utc, cuerpos):
        jd, fl = self._jd(utc), swe.FLG_MOSEPH | swe.FLG_SPEED
        out = {}
        for c in cuerpos:
            r = swe.calc_ut(jd, _IDS[c], fl)[0]
            out[c] = (r[0], r[3])
        return out

    def casas(self, utc, lat, lon, sistema):
        jd = self._jd(utc)
        for s in (sistema, "signos_enteros"):
            try:
                cusps, ascmc = swe.houses(jd, lat, lon, _SIS[s])
                if s != "signos_enteros" and abs(lat) > 66:
                    raise ValueError
                return list(cusps), ascmc[0], s
            except Exception:
                continue
        raise RuntimeError("casas")

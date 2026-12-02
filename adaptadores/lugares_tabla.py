import unicodedata
import geonamescache

_ES = {"argentina": "AR", "espana": "ES", "chile": "CL", "uruguay": "UY", "mexico": "MX", "colombia": "CO", "peru": "PE",
       "brasil": "BR", "paraguay": "PY", "bolivia": "BO", "venezuela": "VE", "ecuador": "EC", "estados unidos": "US",
       "italia": "IT", "francia": "FR", "alemania": "DE", "portugal": "PT", "reino unido": "GB", "cuba": "CU", "noruega": "NO", "suecia": "SE", "dinamarca": "DK", "finlandia": "FI", "paises bajos": "NL", "suiza": "CH", "austria": "AT", "belgica": "BE", "grecia": "GR", "irlanda": "IE", "polonia": "PL", "rusia": "RU", "china": "CN", "japon": "JP", "india": "IN", "israel": "IL", "turquia": "TR", "canada": "CA", "australia": "AU"}


def _n(s):
    s = s.lower().translate(str.maketrans({"ø": "o", "æ": "ae", "ß": "ss", "ł": "l", "đ": "d"}))
    return "".join(c for c in unicodedata.normalize("NFD", s.lower().strip()) if unicodedata.category(c) != "Mn")


class LugaresTabla:
    """Tabla local de ciudades (más de 15.000 habitantes, sin internet)."""
    def __init__(self):
        gc = geonamescache.GeonamesCache()
        self.paises = {c["iso"]: c["name"] for c in gc.get_countries().values()}
        self.ciudades = {}
        for g, v in gc.get_cities().items():
            for nom in {v["name"], *v.get("alternatenames", [])[:0]}:
                self.ciudades.setdefault(_n(nom), []).append(dict(
                    id=str(g), nombre="%s, %s" % (v["name"], self.paises.get(v["countrycode"], v["countrycode"])),
                    lat=v["latitude"], lon=v["longitude"], zona=v["timezone"], poblacion=v["population"], pais=v["countrycode"]))

    def buscar(self, texto):
        partes = [p.strip() for p in texto.split(",")]
        ciudad = self.ciudades.get(_n(partes[0]), [])
        if len(partes) > 1:
            pn = _n(partes[-1])
            cod = _ES.get(pn) or next((k for k, n in self.paises.items() if _n(n) == pn or k.lower() == pn), None)
            ciudad = [c for c in ciudad if c["pais"] == cod]
        return sorted(ciudad, key=lambda c: -c["poblacion"])[:6]

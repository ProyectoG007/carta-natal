"""Servicio HTTP chico (solo biblioteca estándar). Escucha en 127.0.0.1; exige el secreto compartido si CARTA_SECRETO está definido."""
import json, os, sys, time, uuid, hmac, logging
from datetime import date, time as dtime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from nucleo.casos_uso import armar_carta, ErrorCarta
from adaptadores.efemerides_swisseph import EfemeridesSwiss
from adaptadores.zona_zoneinfo import ZonaSistema
from adaptadores.lugares_tabla import LugaresTabla

MARCA = json.load(open(os.environ.get("CARTA_MARCA") or os.path.join(RAIZ, "marcas", "ejemplo", "marca.json")))
EF, ZONAS, LUGARES = EfemeridesSwiss(), ZonaSistema(), LugaresTabla()
SECRETO = os.environ.get("CARTA_SECRETO", "")
ESTATICOS = os.environ.get("CARTA_ESTATICOS", "")      # solo para pruebas locales: carpeta de la página
logging.basicConfig(level=logging.INFO, format="%(message)s")
_cubo = {"t": time.time(), "n": 5.0}


def ritmo_ok():
    ahora = time.time()
    _cubo["n"] = min(5.0, _cubo["n"] + (ahora - _cubo["t"]) * 5)
    _cubo["t"] = ahora
    if _cubo["n"] >= 1:
        _cubo["n"] -= 1
        return True
    return False


def calcular(cuerpo):
    try:
        f = date.fromisoformat(str(cuerpo.get("fecha", "")))
    except ValueError:
        raise ErrorCarta("fecha_invalida", 400)
    if f < date.fromisoformat(MARCA["fecha_minima"]) or f > date.today():
        raise ErrorCarta("fecha_invalida", 400)
    h = cuerpo.get("hora")
    if h in (None, ""):
        hora = None
    else:
        try:
            hh, mm = str(h).split(":")[:2]
            hora = dtime(int(hh), int(mm))
        except ValueError:
            raise ErrorCarta("hora_invalida", 400)
    texto = str(cuerpo.get("lugar", "")).strip()
    if not texto or len(texto) > 80:
        raise ErrorCarta("lugar_no_encontrado", 404)
    elegido = cuerpo.get("lugar_elegido")
    cand = LUGARES.buscar(texto)
    if elegido:
        cand = [c for c in cand if c["id"] == str(elegido)] or [c for c in LUGARES.buscar(texto.split(",")[0]) if c["id"] == str(elegido)]
    if not cand:
        raise ErrorCarta("lugar_no_encontrado", 404)
    grandes = [c for c in cand if c["poblacion"] >= 100000]
    if not elegido and len(grandes) >= 2 and "," not in texto:
        raise ErrorCarta("lugar_ambiguo", 409, {"candidatos": [{"id": c["id"], "nombre": c["nombre"]} for c in grandes]})
    lugar = cand[0]
    carta = armar_carta(f, hora, lugar, MARCA, EF, ZONAS)
    if not elegido and len(cand) > 1:
        carta.avisos.insert(0, "Se usó %s." % lugar["nombre"])
    return {"version": "1.0", "lugar": lugar["nombre"], "avisos": carta.avisos, "momento": carta.momento, "resumen": carta.resumen,
            "planetas": carta.planetas, "casas": carta.casas, "aspectos": carta.aspectos, "dibujo": carta.dibujo,
            "motor": {"efemerides": EF.version, "zonas": ZONAS.version}}


class H(BaseHTTPRequestHandler):
    def _json(self, st, obj, tid):
        obj["trace_id"] = tid
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(st)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not ESTATICOS:
            return self._json(404, {"error": "no_existe"}, uuid.uuid4().hex[:12])
        p = "index.html" if self.path in ("/", "") else self.path.lstrip("/").split("?")[0]
        ruta = os.path.realpath(os.path.join(ESTATICOS, p))
        if not ruta.startswith(os.path.realpath(ESTATICOS)) or not os.path.isfile(ruta):
            return self._json(404, {"error": "no_existe"}, uuid.uuid4().hex[:12])
        b = open(ruta, "rb").read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8" if ruta.endswith(".html") else "image/jpeg")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        tid, t0 = self.headers.get("X-Trace-Id") or uuid.uuid4().hex[:12], time.time()
        if SECRETO and not hmac.compare_digest(self.headers.get("X-Origen-Secreto", ""), SECRETO):
            return self._json(403, {"error": "prohibido"}, tid)
        if self.path != "/v1/carta":
            return self._json(404, {"error": "no_existe"}, tid)
        if not ritmo_ok():
            return self._json(429, {"error": "demasiados_pedidos"}, tid)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 2048:
                return self._json(400, {"error": "pedido_grande"}, tid)
            cuerpo = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(cuerpo, dict):
                raise ValueError
        except ValueError:
            return self._json(400, {"error": "pedido_invalido"}, tid)
        try:
            r = calcular(cuerpo)
            est, ok = 200, "ok"
        except ErrorCarta as e:
            r, est, ok = dict({"error": e.codigo}, **e.extra), e.estado, e.codigo
        except Exception:
            r, est, ok = {"error": "calculo_no_disponible"}, 503, "error"
        logging.info("%s %s %s %.0fms", tid, est, ok, (time.time() - t0) * 1000)   # sin datos personales
        self._json(est, r, tid)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    puerto = int(os.environ.get("CARTA_PUERTO", "8050"))
    ThreadingHTTPServer(("127.0.0.1", puerto), H).serve_forever()

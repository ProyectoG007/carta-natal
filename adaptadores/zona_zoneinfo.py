from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import zoneinfo


class ZonaSistema:
    """Huso histórico con la base de zonas horarias del sistema (incluye horario de verano de cada época)."""
    version = "tzdata del sistema"

    def resolver(self, zona, local, preferir="primera"):
        z = ZoneInfo(zona)
        a = local.replace(tzinfo=z, fold=0)
        b = local.replace(tzinfo=z, fold=1)
        ua, ub = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
        ida = ua.astimezone(z).replace(tzinfo=None) == local
        idb = ub.astimezone(z).replace(tzinfo=None) == local
        if not ida and not idb:                       # hueco: la hora no existió → la siguiente válida
            ref = max(ua, ub)
            return {"utc": ref.replace(tzinfo=None), "estado": "inexistente",
                    "desfase_min": int(ref.astimezone(z).utcoffset().total_seconds() // 60), "alternativa": None}
        if ua != ub and ida and idb:                  # repetida
            sel = ua if preferir == "primera" else ub
            alt = ub if preferir == "primera" else ua
            f = lambda u: u.astimezone(z).strftime("%H:%M (%z)")
            return {"utc": min(ua, ub).replace(tzinfo=None) if preferir == "primera" else max(ua, ub).replace(tzinfo=None),
                    "estado": "repetida", "desfase_min": int(sel.astimezone(z).utcoffset().total_seconds() // 60),
                    "alternativa": f(alt)}
        return {"utc": ua.replace(tzinfo=None), "estado": "unico",
                "desfase_min": int(ua.astimezone(z).utcoffset().total_seconds() // 60), "alternativa": None}

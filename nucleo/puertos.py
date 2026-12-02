"""Puertos que el núcleo necesita. Cada adaptador los implementa en su propio archivo."""
from typing import Protocol


class Efemerides(Protocol):
    version: str
    def posiciones(self, instante_utc, cuerpos): ...          # -> {cuerpo: (longitud, velocidad)}
    def casas(self, instante_utc, lat, lon, sistema): ...     # -> (cuspides[12], ascendente, sistema_usado) | None


class ZonaHoraria(Protocol):
    version: str
    def resolver(self, zona, local_naive, preferir): ...      # -> {"utc","estado","desfase_min","alternativa"}


class Geolocalizador(Protocol):
    def buscar(self, texto): ...                              # -> lista de candidatos [{id,nombre,lat,lon,zona,poblacion}]

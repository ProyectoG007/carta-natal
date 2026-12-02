# carta-natal

Servicio de cálculo de cartas natales (astrología occidental): posiciones de Sol, Luna, planetas y Nodo Norte, Ascendente, casas (Placidus; signos enteros en latitudes polares) y aspectos. Recibe fecha, hora y lugar de nacimiento y devuelve JSON. No guarda datos personales.

- `nucleo/`: reglas puras, sin librerías de cálculo. `adaptadores/`: efemérides, huso horario histórico, tabla de ciudades. `servicio/`: HTTP (`POST /v1/carta`, escucha en 127.0.0.1).
- Pruebas: `python -m unittest pruebas.test_carta`. Dependencias: `pip install -r requirements.txt`.

## Licencia
Este servicio usa [Swiss Ephemeris](https://www.astro.com/swisseph/) (pyswisseph), licenciado bajo AGPL-3.0, por lo que este código se publica bajo **GNU AGPL v3** (ver `LICENSE`). La tabla de ciudades viene de [GeoNames](https://www.geonames.org/) (CC BY 4.0) a través de `geonamescache`.

Este repositorio no incluye textos interpretativos, marcas ni la página que lo consume.

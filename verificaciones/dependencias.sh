#!/bin/bash
# Protocolo B'H: el núcleo no conoce a nadie. Falla si aparecen nombres propios o librerías de cálculo en nucleo/.
cd "$(dirname "$0")/.."
MALOS='swisseph|pyswisseph|geonames|zoneinfo|eabel|argentin|espa[nñ]a|cloudflare|turnstile|astrology-api|prokerala|divine|roxy'
if grep -rniE "$MALOS" nucleo/ --include=*.py; then echo "VIOLACIONES en nucleo/"; exit 1; fi
echo "núcleo limpio (0 violaciones)"

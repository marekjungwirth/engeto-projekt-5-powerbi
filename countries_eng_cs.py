import csv
import os

from babel import Locale

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_CSV = os.path.join(SCRIPT_DIR, "dim_countries.csv")
NODES_CSV = os.path.join(SCRIPT_DIR, "nodes_geo.csv")

en_territories = Locale('en').territories
cs_territories = Locale('cs').territories

# Shorter display names and overrides for names that differ between babel and the CSV files
overrides = {
    "United States": "USA",
    "United Kingdom": "Velká Británie",
    "The Netherlands": "Nizozemsko",
    "Netherlands": "Nizozemsko",
    "Czechia": "Česko",
    "Czech Republic": "Česko",
    "South Korea": "Jižní Korea",
    "Russia": "Rusko",
    # babel calls these "... SAR China", geoip2fast (nodes_geo.csv) uses the short names
    "Hong Kong": "Hongkong",
    "Hong Kong SAR China": "Hongkong",
    "Macao": "Macao",
    "Macao SAR China": "Macao",
    # pseudo-countries from get_nodes_geo.py
    "Tor network (.onion)": "Síť Tor",
    "I2P network": "Síť I2P",
    "CJDNS network": "Síť CJDNS",
    "Unknown": "Neznámé",
}

rows = {}
for code, en_name in en_territories.items():
    if len(code) == 2 and code in cs_territories:
        rows[en_name] = overrides.get(en_name, cs_territories[code])

# Add aliases and pseudo-countries that babel does not know
for en_name, cz_name in overrides.items():
    rows[en_name] = cz_name

with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["Country_EN", "Country_CZ"])
    for en_name, cz_name in sorted(rows.items()):
        writer.writerow([en_name, cz_name])
print(f"Saved {len(rows)} country names to {OUT_CSV}.")

# Check: every Country_Name in nodes_geo.csv should have a Czech translation
if os.path.exists(NODES_CSV):
    with open(NODES_CSV, encoding="utf-8") as f:
        missing = [r["Country_Name"] for r in csv.DictReader(f) if r["Country_Name"] not in rows]
    if missing:
        print("WARNING: no translation for:", ", ".join(missing), "- add them to 'overrides'.")
    else:
        print("All countries from nodes_geo.csv have a Czech name.")
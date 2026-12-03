import csv
import ipaddress
import os
import sys
from collections import Counter

import geoip2fast
import requests
from geoip2fast import GeoIP2Fast  # pip install geoip2fast

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
NODES_CSV = os.path.join(SCRIPT_DIR, "nodes_geo.csv")
API_URL = "https://bitnodes.io/api/v1/snapshots/latest/"

# Speciální "země" pro uzly, které nemají IP adresu v běžném smyslu
SPECIAL_NAMES = {
    "TOR": "Tor network (.onion)",
    "I2P": "I2P network",
    "CJDNS": "CJDNS network",
    "??": "Unknown",
}

CJDNS_NET = ipaddress.ip_network("fc00::/8")
# Výchozí DB v geoip2fast umí jen IPv4 -> explicitně načteme variantu s IPv6 (pokrývá obojí)
geo = GeoIP2Fast(geoip2fast_data_file=os.path.join(
    os.path.dirname(geoip2fast.__file__), "geoip2fast-ipv6.dat.gz"))


def host_from_key(key):
    """'1.2.3.4:8333' / '[2001:db8::1]:8333' / 'abc.onion:8333' -> hostitel bez portu."""
    host, _, _port = key.rpartition(":")
    return host.strip("[]").lower()


def lookup_country(host):
    """Vrátí (kód, název) pro daného hostitele."""
    if host.endswith(".onion"):
        return "TOR", SPECIAL_NAMES["TOR"]
    if host.endswith(".i2p"):
        return "I2P", SPECIAL_NAMES["I2P"]
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "??", SPECIAL_NAMES["??"]
    if ip.version == 6 and ip in CJDNS_NET:
        return "CJDNS", SPECIAL_NAMES["CJDNS"]

    res = geo.lookup(str(ip))
    code = res.country_code
    if not code or code == "--":
        return "??", SPECIAL_NAMES["??"]
    return code, res.country_name or code


def main():
    print("Fetching latest Bitcoin node snapshot from Bitnodes API...")
    try:
        response = requests.get(API_URL, timeout=60, headers={"User-Agent": "nodes-geo-script/1.0"})
        if response.status_code == 429:
            retry = response.headers.get("retry-after", "?")
            sys.exit(f"Rate limit exceeded (10 requests/day). Retry after {retry} s.")
        response.raise_for_status()
        nodes = response.json().get("nodes", {})
    except Exception as e:
        sys.exit(f"Error fetching node data: {e}")

    print(f"Total reachable nodes found: {len(nodes)}")

    counts = Counter()
    names = {}

    # Aktuální snapshot má jen 5 polí (verze, user agent, connected since, services, height),
    # takže zemi určujeme podle IP adresy z klíče "adresa:port".
    for key in nodes:
        code, name = lookup_country(host_from_key(key))
        counts[code] += 1
        names.setdefault(code, name)

    with open(NODES_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Country_Code", "Country_Name", "Node_Count"])
        writer.writeheader()
        for code, count in counts.most_common():
            writer.writerow({
                "Country_Code": code,
                "Country_Name": names[code],
                "Node_Count": count,
            })

    print(f"Node geographical data successfully saved to {NODES_CSV}.")


if __name__ == "__main__":
    main()
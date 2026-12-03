import csv
import os
import re
import sys
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BLOCKS_CSV = os.path.join(SCRIPT_DIR, "bitcoin_blocks.csv")
POOLS_GEO_CSV = os.path.join(SCRIPT_DIR, "pools_geo.csv")

COUNTRY_COLUMN = "Country"

POOL_RULES = [
    (r"foundry",                "Foundry USA",   "United States"),
    (r"antpool",                "AntPool",       "China"),
    (r"f2pool",                 "F2Pool",        "China"),
    (r"viabtc",                 "ViaBTC",        "China"),
    (r"binance",                "Binance Pool",  "Malta"),
    (r"braiins|slush",          "Braiins Pool",  "Czech Republic"),
    (r"\bmara(thon)?\b",        "MARA Pool",     "United States"),
    (r"^ocean( pool)?$",        "OCEAN",         "United States"), 
    (r"sbi crypto",             "SBI Crypto",    "Japan"),
    (r"luxor",                  "Luxor",         "United States"),
    (r"kucoin",                 "KuCoin Pool",   "Seychelles"),     
    (r"kanopool",               "KanoPool",      "Australia"),       
    (r"spiderpool",             "SpiderPool",    "China"),
    (r"clover|btc\.com",        "CloverPool",    "China"),
    (r"secpool",                "SECPOOL",       "China"),
    (r"solo ck|ckpool",         "Solo CK",       "Australia"),
    (r"trustpool",              "TrustPool",     "Russia"),         
]
COMPILED_RULES = [(re.compile(pattern), clean, country) for pattern, clean, country in POOL_RULES]


def get_clean_name_and_country(raw_name):
    name = (raw_name or "").strip()
    lower_name = name.lower()
    for pattern, clean_name, country in COMPILED_RULES:
        if pattern.search(lower_name):
            return clean_name, country
    return (name or "Unknown"), "Unknown"


def main():
    if not os.path.exists(BLOCKS_CSV):
        sys.exit(f"{BLOCKS_CSV} not found - run get_blocks.py first.")

    print(f"Reading existing blocks from {BLOCKS_CSV}...")
    blocks_per_pool = Counter()
    with open(BLOCKS_CSV, mode='r', encoding='utf-8') as file:
        for row in csv.DictReader(file):
            blocks_per_pool[row.get('Pool_Name') or 'Unknown'] += 1

    geo_data = []
    no_country = [] 
    for raw_pool in sorted(blocks_per_pool):
        clean_name, country = get_clean_name_and_country(raw_pool)
        geo_data.append({
            'Original_Pool_Name': raw_pool,
            'Clean_Pool_Name': clean_name,
            COUNTRY_COLUMN: country,
        })
        if country == "Unknown":
            no_country.append((raw_pool, blocks_per_pool[raw_pool]))

    with open(POOLS_GEO_CSV, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['Original_Pool_Name', 'Clean_Pool_Name', COUNTRY_COLUMN])
        writer.writeheader()
        writer.writerows(geo_data)

    print(f"Successfully generated pool geography mapping in {POOLS_GEO_CSV}.")

    total = sum(blocks_per_pool.values())
    missing = sum(count for _, count in no_country)
    if total:
        print(f"Blocks without a country: {missing} of {total} ({missing / total:.1%}).")
    unidentified = blocks_per_pool.get('Unknown', 0)
    if unidentified:
        print(f"  - {unidentified} blocks were not attributed to any pool by mempool.space ('Unknown').")
    unmapped = sorted(((r, c) for r, c in no_country if r != 'Unknown'), key=lambda x: -x[1])
    if unmapped:
        print("Pools missing from POOL_RULES (most blocks first):")
        for raw_pool, count in unmapped[:15]:
            print(f"  - {raw_pool}: {count} blocks")


if __name__ == "__main__":
    main()
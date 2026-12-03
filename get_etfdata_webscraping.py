import os
import requests
import pandas as pd
from io import StringIO

# --- CONFIGURATION ---
URL = "https://farside.co.uk/bitcoin-etf-flow-all-data/"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILENAME = os.path.join(SCRIPT_DIR, "etf_flows.csv")

def clean_currency(x):
    """Převede Farside účetní formát '(123.4)' na záporné číslo '-123.4' a '-' na 0."""
    if pd.isna(x):
        return 0.0
    val = str(x).strip()
    if val == '-':
        return 0.0
    if val.startswith('(') and val.endswith(')'):
        val = '-' + val[1:-1]
    val = val.replace(',', '')
    try:
        return float(val)
    except ValueError:
        return 0.0

def main():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    print(f"Stahuji data z: {URL} ...")
    response = requests.get(URL, headers=headers)
    response.raise_for_status()

    # Pandas umí načíst všechny HTML tabulky ze stringu najednou
    tables = pd.read_html(StringIO(response.text))
    
    if not tables:
        print("Na stránce nebyla nalezena žádná tabulka.")
        return
        
    # Na Farside je hlavní tabulka s toky hned ta první
    df = tables[0]
    
    # Přejmenování prvního sloupce pro jistotu na 'Date'
    df.rename(columns={df.columns[0]: 'Date'}, inplace=True)
    
    # Odstraníme případný součtový řádek 'Total' na konci, který by rozbil kalendář v modelu
    df = df[df['Date'].astype(str).str.contains('Total', na=False) == False]
    
    # Standardizace data na formát YYYY-MM-DD
    try:
        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')
    except Exception as e:
        print(f"Varování: Nepodařilo se zformátovat sloupec s datem: {e}")

    # Aplikace očištění na všechny číselné sloupce (Tickery fondů a sloupec Total)
    for col in df.columns:
        if col != 'Date':
            df[col] = df[col].apply(clean_currency)
            
    # Uložení do CSV
    df.to_csv(CSV_FILENAME, index=False)
    print(f"Úspěšně staženo, očištěno a uloženo {len(df)} řádků do {CSV_FILENAME}.")

if __name__ == "__main__":
    main()
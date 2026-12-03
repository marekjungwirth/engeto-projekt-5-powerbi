# Bitcoin: Síť, těžba a ETF / Bitcoin: Network, Mining & ETFs
 
**[Česky](#česky) | [English](#english)**
 
![Náhled reportu / Report preview](docs/preview.png)
 
---
 
# Česky
 
Interaktivní Power BI report o ceně Bitcoinu, těžebních poolech, uzlech sítě a kapitálových tocích amerických spotových BTC ETF. Data sbírají Python skripty, datový model a vizualizace jsou v Power BI.
 
## Obsah reportu
 
| Stránka | Co ukazuje |
|---|---|
| Úvod | Popis projektu, metodika, zdroje dat, datum poslední aktualizace |
| Základní přehled | Cena BTC v CZK / EUR / USD, průměrný poplatek za transakci, výška bloku, počet transakcí |
| Síť a těžaři | Podíly těžebních poolů, země jejich sídla, vztah poplatků a transakcí k ceně |
| Síť a uzly | Geografické rozložení uzlů včetně podílu uzlů za sítěmi Tor a I2P |
| Trh a ETFs | Denní a kumulativní toky kapitálu a obchodované objemy spotových BTC ETF |
 
## Zdroje dat
 
| Zdroj | Co z něj beru |
|---|---|
| [Mempool.space API](https://mempool.space/docs/api) | bloky, poplatky, těžební pooly |
| [Bitnodes API](https://bitnodes.io/api/) | snímek uzlů sítě (limit 10 požadavků za den) |
| [Yahoo Finance](https://finance.yahoo.com) | cena BTC, ceny a objemy ETF |
| [Farside Investors](https://farside.co.uk/bitcoin-etf-flow-all-data/) | denní toky kapitálu do ETF (web scraping) |
| [open.er-api.com](https://open.er-api.com) | aktuální kurzy USD/CZK a USD/EUR (stahuje přímo Power BI při obnovení) |
 
## Požadavky
 
- Python 3.15 (testováno na 3.15.2) a knihovny z `requirements.txt` s připnutými verzemi (stahování dat, funguje i na macOS a Linuxu)
- Windows a [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (jen pro otevření reportu, na macOS ani Linuxu nefunguje)
- Připojení k internetu
 
## Struktura repozitáře
 
Skripty ukládají CSV do složky, ve které leží samy (ne do aktuálního adresáře terminálu), takže data skončí vedle nich.
 
```
engeto-projekt-5-powerbi/
├── README.md
├── LICENSE
├── requirements.txt
├── BTC_PowerBI.pbix
├── docs/preview.png              # náhled reportu v README
├── get_blocks.py                 # vytváří bitcoin_blocks.csv
├── get_pools_geo.py              # vytváří pools_geo.csv (čte bitcoin_blocks.csv)
├── get_market_data.py            # vytváří btc_price.csv, etf_data.csv
├── get_etfdata_webscraping.py    # vytváří etf_flows.csv
├── get_nodes_geo.py              # vytváří nodes_geo.csv
├── countries_eng_cs.py           # vytváří dim_countries.csv
└── *.csv                         # data pro Power BI
```
 
## Získání dat
 
```bash
git clone https://github.com/marekjungwirth/engeto-projekt-5-powerbi.git
cd engeto-projekt-5-powerbi
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
 
Spusť skripty v tomto pořadí. Závislosti: `get_pools_geo.py` musí běžet až po `get_blocks.py` a `countries_eng_cs.py` až po `get_nodes_geo.py` (kontroluje překlady zemí z `nodes_geo.csv`). Ostatní skripty jsou nezávislé.
 
```bash
python get_blocks.py                # bloky, poplatky, pooly (Mempool.space)
python get_pools_geo.py             # mapování poolů na země sídla
python get_market_data.py           # cena BTC a ETF (Yahoo Finance)
python get_etfdata_webscraping.py   # denní toky ETF (Farside)
python get_nodes_geo.py             # snímek uzlů podle zemí (Bitnodes)
python countries_eng_cs.py          # překlad názvů zemí + kontrola nodes_geo.csv
```
 
| Skript | Co dělá a na co si dát pozor |
|---|---|
| `get_blocks.py` | Stáhne bloky za posledních `DAYS_BACK` dní (výchozí 90, cca 13 000 bloků). První běh trvá zhruba 15–20 minut, další běhy jen doplní nové bloky. Po přerušení (Ctrl+C) stačí spustit znovu. Čas je v UTC. Délku historie změníš konstantou `DAYS_BACK` (nebo `MIN_HEIGHT`) na začátku skriptu. |
| `get_pools_geo.py` | Z `bitcoin_blocks.csv` vytvoří mapování poolů na čisté názvy a země sídla podle pravidel `POOL_RULES` ve skriptu. Pool bez pravidla dostane zemi `Unknown`. Skript vypíše až 15 poolů bez pravidla (seřazené podle počtu bloků) a podíl bloků bez země. Pro nový pool stačí přidat řádek do `POOL_RULES` a spustit znovu. |
| `get_market_data.py` | Denní ceny BTC od 2020-01-01 a ETF od 2024-01-10 přes `yfinance`. Pokud se některý ticker nepodaří stáhnout, zachovají se jeho staré řádky. Soubor obsahuje i ticker `DEFI`, který Power BI při načtení odfiltruje. |
| `get_etfdata_webscraping.py` | Přečte HTML tabulku na Farside Investors a při každém spuštění přepíše celý `etf_flows.csv`. Pokud Farside změní strukturu stránky, bude potřeba skript upravit. |
| `get_nodes_geo.py` | Stáhne poslední snímek uzlů z Bitnodes a zemi určí offline podle IP adresy (`geoip2fast`). Bitnodes povoluje jen 10 požadavků za den. Výsledek je snímek k datu spuštění, soubor datum neobsahuje. |
| `countries_eng_cs.py` | Vytvoří tabulku anglických a českých názvů zemí přes knihovnu `babel`. Aliasy (Hong Kong, Macao) a názvy pseudo-zemí (Tor, I2P, CJDNS, Unknown) jsou v `overrides`. Na konci skript vypíše názvy z `nodes_geo.csv`, které nemají český překlad (pokud `nodes_geo.csv` chybí, kontrola se přeskočí). Spusť ho znovu po každém novém snímku uzlů. |
 
## Datový slovník
 
| Soubor | Sloupce | Poznámka |
|---|---|---|
| `bitcoin_blocks.csv` | `Block_Height`, `Date`, `Time`, `Tx_Count`, `Size_MB`, `Total_Fees_BTC`, `Pool_Name` | jeden řádek = jeden blok, čas v UTC |
| `btc_price.csv` | `Date`, `Close_USD`, `Volume` | denní data |
| `etf_data.csv` | `Date`, `Ticker`, `Close_USD`, `Volume` | denní data, jeden řádek = ETF a den |
| `etf_flows.csv` | `Date`, sloupec pro každý ticker, `Total` | toky v mil. USD, v Power BI se převádí na dlouhý formát |
| `nodes_geo.csv` | `Country_Code`, `Country_Name`, `Node_Count` | zahrnuje i pseudo-země Tor, I2P, CJDNS a neznámé (`Unknown`) |
| `pools_geo.csv` | `Original_Pool_Name`, `Clean_Pool_Name`, `Country` | generuje `get_pools_geo.py` podle pravidel ve skriptu |
| `dim_countries.csv` | `Country_EN`, `Country_CZ` | překlad názvů zemí do češtiny |
 
## Lokální spuštění (Power BI)
 
Soubor `.pbix` obsahuje již načtená data, takže ho můžeš otevřít a prohlížet bez jakéhokoli nastavení. Cestu k CSV potřebuješ až při **obnovení dat**.
 
Report načítá data z lokálních CSV souborů pomocí Power Query parametru `SlozkaDat`:
 
1. Stáhni si repozitář (případně nejdřív obnov data podle sekce [Získání dat](#získání-dat)).
2. Otevři `.pbix` soubor v Power BI Desktop.
3. V horní liště klikni na **Transformovat data > Upravit parametry** (*Transform data > Edit parameters*).
4. Do pole **`SlozkaDat`** vlož lokální cestu ke složce s CSV včetně koncového zpětného lomítka, např. `C:\Users\Jmeno\engeto-projekt-5-powerbi\`.
5. Potvrď **OK** a klikni na **Použít změny** (*Apply changes*).
6. Při prvním obnovení se Power BI může zeptat na úrovně soukromí nebo přihlášení k `open.er-api.com`. Zvol anonymní přístup.
 
## Metodika a omezení
 
- **Měnový přepočet:** historické hodnoty v CZK a EUR jsou pro srovnatelnost objemů přepočítané aktuálním kurzem. Nejde o skutečnou historickou cenu v dané měně.
- **Těžba a poplatky:** první a poslední neúplný kalendářní den jsou z metrik bloků vyřazeny, aby nezkreslovaly denní součty a průměry.
- **Pooly:** mapa zobrazuje zemi sídla provozovatele poolu, ne fyzické umístění hashrate.
- **Uzly:** údaje jsou snímek k jednomu datu. Velká část uzlů je za sítěmi Tor a I2P a nemá dohledatelnou lokaci.
- **ETF:** pouze americké spotové Bitcoin ETF.
 
## Aktualizace dat
 
1. Spusť skripty podle sekce [Získání dat](#získání-dat).
2. V Power BI klikni na **Obnovit** (*Refresh*).
3. Datum poslední aktualizace se zobrazuje na úvodní stránce reportu.
 
## Licence a kontakt
 
Kód a report jsou volně k použití pod licencí [MIT](LICENSE): můžeš je kopírovat, upravovat a používat i komerčně, jen zachovej informaci o autorovi. Na stažená data se vztahují podmínky jejich zdrojů (viz [Zdroje dat](#zdroje-dat)).
 
[GitHub](https://github.com/marekjungwirth) · [LinkedIn](https://www.linkedin.com/in/marekjungwirth) · [jungwirth.marek@gmail.com](mailto:jungwirth.marek@gmail.com)
 
---
 
# English
 
An interactive Power BI report on the Bitcoin price, mining pools, network nodes and capital flows of US spot Bitcoin ETFs. Python scripts collect the data; the data model and visuals live in Power BI. The report itself is in Czech.
 
## Report contents
 
| Page | What it shows |
|---|---|
| Úvod (Intro) | Project description, methodology, data sources, last data refresh |
| Přehled (Overview) | BTC price in CZK / EUR / USD, average transaction fee, block height, transaction count |
| Síť a těžaři (Network & miners) | Mining pool shares, countries of pool headquarters, fees and transactions vs. price |
| Síť a uzly (Network & nodes) | Geographic distribution of nodes, including the share hidden behind Tor and I2P |
| Trh a ETFs (Market & ETFs) | Daily and cumulative capital flows and traded volumes of spot BTC ETFs |
 
## Data sources
 
| Source | What it provides |
|---|---|
| [Mempool.space API](https://mempool.space/docs/api) | blocks, fees, mining pools |
| [Bitnodes API](https://bitnodes.io/api/) | network node snapshot (limit of 10 requests per day) |
| [Yahoo Finance](https://finance.yahoo.com) | BTC price, ETF prices and volumes |
| [Farside Investors](https://farside.co.uk/bitcoin-etf-flow-all-data/) | daily ETF capital flows (web scraping) |
| [open.er-api.com](https://open.er-api.com) | current USD/CZK and USD/EUR exchange rates (fetched by Power BI on refresh) |
 
## Requirements
 
- Python 3.15 (tested on 3.15.2) and the libraries from `requirements.txt` with pinned versions (data download, works on macOS and Linux too)
- Windows and [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (only to open the report; not available for macOS or Linux)
- Internet connection
 
## Repository structure
 
The scripts save CSV files into the folder where the scripts themselves live (not the terminal's current directory), so the data ends up next to them.
 
```
engeto-projekt-5-powerbi/
├── README.md
├── LICENSE
├── requirements.txt
├── BTC_PowerBI.pbix
├── docs/preview.png              # report preview in README
├── get_blocks.py                 # creates bitcoin_blocks.csv
├── get_pools_geo.py              # creates pools_geo.csv (reads bitcoin_blocks.csv)
├── get_market_data.py            # creates btc_price.csv, etf_data.csv
├── get_etfdata_webscraping.py    # creates etf_flows.csv
├── get_nodes_geo.py              # creates nodes_geo.csv
├── countries_eng_cs.py           # creates dim_countries.csv
└── *.csv                         # data for Power BI
```
 
## Getting the data
 
```bash
git clone https://github.com/marekjungwirth/engeto-projekt-5-powerbi.git
cd engeto-projekt-5-powerbi
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
 
Run the scripts in this order. Dependencies: `get_pools_geo.py` must run after `get_blocks.py`, and `countries_eng_cs.py` after `get_nodes_geo.py` (it checks the country names in `nodes_geo.csv`). The other scripts are independent.
 
```bash
python get_blocks.py                # blocks, fees, pools (Mempool.space)
python get_pools_geo.py             # pool-to-country mapping
python get_market_data.py           # BTC and ETF prices (Yahoo Finance)
python get_etfdata_webscraping.py   # daily ETF flows (Farside)
python get_nodes_geo.py             # node snapshot by country (Bitnodes)
python countries_eng_cs.py          # country name translation + nodes_geo.csv check
```
 
| Script | What it does and what to watch for |
|---|---|
| `get_blocks.py` | Downloads blocks for the last `DAYS_BACK` days (default 90, about 13,000 blocks). The first run takes roughly 15–20 minutes; later runs only top up new blocks. After an interruption (Ctrl+C) just run it again. Times are UTC. Change the history length with the `DAYS_BACK` (or `MIN_HEIGHT`) constant at the top of the script. |
| `get_pools_geo.py` | Builds the pool-to-clean-name and headquarters-country mapping from `bitcoin_blocks.csv` using the `POOL_RULES` in the script. A pool without a rule gets the country `Unknown`. The script prints up to 15 pools without a rule (most blocks first) and the share of blocks without a country. For a new pool just add a line to `POOL_RULES` and rerun. |
| `get_market_data.py` | Daily BTC prices since 2020-01-01 and ETF prices since 2024-01-10 via `yfinance`. If a ticker fails to download, its old rows are kept. The file also contains the `DEFI` ticker, which Power BI filters out on load. |
| `get_etfdata_webscraping.py` | Reads the HTML table on Farside Investors and overwrites the whole `etf_flows.csv` on every run. If Farside changes the page structure, the script will need an update. |
| `get_nodes_geo.py` | Downloads the latest node snapshot from Bitnodes and resolves the country offline from the IP address (`geoip2fast`). Bitnodes allows only 10 requests per day. The result is a snapshot at the run date; the file contains no date column. |
| `countries_eng_cs.py` | Creates a table of English and Czech country names using the `babel` library. Aliases (Hong Kong, Macao) and pseudo-country names (Tor, I2P, CJDNS, Unknown) are in `overrides`. At the end the script lists any names from `nodes_geo.csv` that have no Czech translation (the check is skipped if `nodes_geo.csv` is missing). Rerun it after every new node snapshot. |
 
## Data dictionary
 
| File | Columns | Note |
|---|---|---|
| `bitcoin_blocks.csv` | `Block_Height`, `Date`, `Time`, `Tx_Count`, `Size_MB`, `Total_Fees_BTC`, `Pool_Name` | one row = one block, time in UTC |
| `btc_price.csv` | `Date`, `Close_USD`, `Volume` | daily data |
| `etf_data.csv` | `Date`, `Ticker`, `Close_USD`, `Volume` | daily data, one row = ETF and day |
| `etf_flows.csv` | `Date`, one column per ticker, `Total` | flows in USD millions, unpivoted to long format in Power BI |
| `nodes_geo.csv` | `Country_Code`, `Country_Name`, `Node_Count` | includes the pseudo-countries Tor, I2P, CJDNS and unknown (`Unknown`) |
| `pools_geo.csv` | `Original_Pool_Name`, `Clean_Pool_Name`, `Country` | generated by `get_pools_geo.py` from rules in the script |
| `dim_countries.csv` | `Country_EN`, `Country_CZ` | translation of country names into Czech |
 
## Running locally (Power BI)
 
The `.pbix` file already contains loaded data, so you can open and browse it without any setup. You only need the CSV path when **refreshing the data**.
 
The report loads data from local CSV files using the Power Query parameter `SlozkaDat`:
 
1. Clone or download the repository (optionally refresh the data first, see [Getting the data](#getting-the-data)).
2. Open the `.pbix` file in Power BI Desktop.
3. On the top ribbon click **Transform data > Edit parameters** (in a Czech UI: *Transformovat data > Upravit parametry*).
4. Enter the local path to the folder with the CSV files into the **`SlozkaDat`** field, including the trailing backslash, e.g. `C:\Users\Name\engeto-projekt-5-powerbi\`.
5. Confirm with **OK** and click **Apply changes**.
6. On the first refresh, Power BI may ask about privacy levels or credentials for `open.er-api.com`. Choose anonymous access.
 
## Methodology and limitations
 
- **Currency conversion:** historical CZK and EUR values are converted at the current exchange rate to keep volumes comparable. They are not true historical prices in that currency.
- **Mining and fees:** the first and last, incomplete calendar days are excluded from block metrics so they do not distort daily totals and averages.
- **Pools:** the map shows the country of the pool operator's headquarters, not the physical location of the hashrate.
- **Nodes:** the data is a snapshot at a single date. A large share of nodes sits behind Tor and I2P and has no traceable location.
- **ETFs:** US spot Bitcoin ETFs only.
 
## Updating the data
 
1. Run the scripts as described in [Getting the data](#getting-the-data).
2. Click **Refresh** in Power BI.
3. The date of the last update is shown on the report's intro page.
 
## License and contact
 
The code and the report are free to use under the [MIT License](LICENSE): you may copy, modify and use them, including commercially, as long as you keep the author notice. The downloaded data is subject to the terms of its sources (see [Data sources](#data-sources)).
 
[GitHub](https://github.com/marekjungwirth) · [LinkedIn](https://www.linkedin.com/in/marekjungwirth) · [jungwirth.marek@gmail.com](mailto:jungwirth.marek@gmail.com)
 
import os
import time

import pandas as pd
import yfinance as yf

# --- CONFIGURATION ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BTC_CSV = os.path.join(SCRIPT_DIR, "btc_price.csv")
ETF_CSV = os.path.join(SCRIPT_DIR, "etf_data.csv")

BTC_TICKER = "BTC-USD"
BTC_START = "2020-01-01"
ETF_START = "2024-01-10"
ETF_TICKERS = [
    "IBIT", "FBTC", "ARKB", "BITB", "BTCO",
    "HODL", "BRRR", "EZBC", "BTCW", "DEFI", "GBTC",
    "BTC",  # Grayscale Bitcoin Mini Trust (ticker is literally "BTC")
    "MSBT",
]

DOWNLOAD_TRIES = 3


def download_history(symbol, start):
    """Returns the price history of a symbol, or None if it could not be fetched after a few tries."""
    for attempt in range(1, DOWNLOAD_TRIES + 1):
        try:
            data = yf.Ticker(symbol).history(start=start)
            if not data.empty:
                return data
            print(f"  {symbol}: empty response (attempt {attempt}/{DOWNLOAD_TRIES})")
        except Exception as e:
            print(f"  {symbol}: {e} (attempt {attempt}/{DOWNLOAD_TRIES})")
        if attempt < DOWNLOAD_TRIES:
            time.sleep(2 * attempt)
    return None


def tidy(history):
    """Date / Close_USD / Volume in the format used by the CSV files."""
    df = history.reset_index()
    return pd.DataFrame({
        'Date': df['Date'].dt.strftime('%Y-%m-%d'),
        'Close_USD': df['Close'].round(2),
        'Volume': df['Volume'].fillna(0).astype('int64'),
    })


def fetch_btc_data():
    print(f"Fetching historical data for {BTC_TICKER}...")
    btc_data = download_history(BTC_TICKER, BTC_START)

    if btc_data is not None:
        tidy(btc_data).to_csv(BTC_CSV, index=False, encoding='utf-8')
        print(f"BTC data saved to {BTC_CSV}")
    else:
        print("Failed to fetch BTC data. Previous CSV (if any) was left untouched.")


def fetch_etf_data():
    print(f"Fetching historical data for ETFs: {', '.join(ETF_TICKERS)}...")

    old_data = pd.read_csv(ETF_CSV) if os.path.exists(ETF_CSV) else None

    frames, failed = [], []
    for symbol in ETF_TICKERS:
        data = download_history(symbol, ETF_START)
        if data is not None:
            df = tidy(data)
            df.insert(1, 'Ticker', symbol)
            frames.append(df)
        else:
            failed.append(symbol)
            if old_data is not None:
                frames.append(old_data[old_data['Ticker'] == symbol])

    if failed:
        print(f"WARNING: no new data for: {', '.join(failed)}"
              + (" (previous rows were kept)" if old_data is not None else ""))

    frames = [f for f in frames if not f.empty]
    if frames:
        pd.concat(frames, ignore_index=True).to_csv(ETF_CSV, index=False, encoding='utf-8')
        print(f"ETF data saved to {ETF_CSV}")
    else:
        print("Failed to fetch ETF data.")


def main():
    fetch_btc_data()
    fetch_etf_data()
    print("Market data extraction complete.")


if __name__ == "__main__":
    main()
import csv
import math
import os
import sys
import time
from datetime import datetime, timezone

import requests

# --- CONFIGURATION ---
API_URL = "https://mempool.space/api/v1/blocks"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILENAME = os.path.join(SCRIPT_DIR, "bitcoin_blocks.csv")
FIELDNAMES = ['Block_Height', 'Date', 'Time', 'Tx_Count', 'Size_MB', 'Total_Fees_BTC', 'Pool_Name']

# How much history the CSV should cover. On every run the script makes sure that ALL blocks from the
# last DAYS_BACK days are present: blocks already in the CSV are skipped, missing ones (older AND newer)
# are downloaded. Roughly 144 blocks are mined per day.
#   90 days  ~ 13,000 blocks ~   870 requests ~ 15-20 min on the first run
#   180 days ~ 26,000 blocks ~ 1,750 requests ~ 30-40 min
#   365 days ~ 52,500 blocks ~ 3,500 requests ~ 1-1.5 h
# Later runs only top up the newest blocks (a few requests).
DAYS_BACK = 90
BLOCKS_PER_DAY = 144

# Optional: fixed starting height instead of DAYS_BACK (e.g. 840_000 = 4th halving, April 2024).
# None = use DAYS_BACK.
MIN_HEIGHT = None

BATCH_SIZE = 15             # blocks returned by one API request
REQUEST_TIMEOUT = 30        # seconds
MAX_RETRIES = 5             # attempts per request (timeouts, connection errors, HTTP 429 / 5xx)
PAUSE_BETWEEN_REQUESTS = 1  # seconds


def load_saved_heights():
    """Returns the list of block heights already stored in the CSV (empty list if there is no CSV)."""
    if not os.path.exists(CSV_FILENAME):
        return []
    with open(CSV_FILENAME, mode='r', encoding='utf-8') as file:
        return [int(row['Block_Height']) for row in csv.DictReader(file) if row.get('Block_Height')]


def fetch_blocks(start_height=None):
    """Fetches a batch of 15 blocks (start_height and the 14 blocks below it) with retries."""
    url = f"{API_URL}/{start_height}" if start_height is not None else API_URL
    for attempt in range(1, MAX_RETRIES + 1):
        wait = 2 ** attempt
        try:
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
        except (requests.Timeout, requests.ConnectionError) as e:
            error = e
        else:
            if response.status_code == 429 or response.status_code >= 500:
                error = RuntimeError(f"HTTP {response.status_code}")
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    wait = int(retry_after)
            else:
                response.raise_for_status()  # other 4xx: retrying will not help
                return response.json()
        if attempt == MAX_RETRIES:
            raise error
        print(f"  Request failed ({error}); retry {attempt}/{MAX_RETRIES - 1} in {wait}s...")
        time.sleep(wait)


def to_row(block):
    # UTC, so the data does not depend on the timezone of the machine running the script
    dt = datetime.fromtimestamp(block['timestamp'], tz=timezone.utc)
    extras = block.get('extras') or {}
    pool_name = (extras.get('pool') or {}).get('name') or 'Unknown'
    return {
        'Block_Height': block['height'],
        'Date': dt.strftime('%Y-%m-%d'),
        'Time': dt.strftime('%H:%M:%S'),
        'Tx_Count': block['tx_count'],
        'Size_MB': round(block['size'] / 1000000, 2),
        'Total_Fees_BTC': extras.get('totalFees', 0) / 100_000_000,
        'Pool_Name': pool_name,
    }


def append_rows(rows):
    write_header = not os.path.exists(CSV_FILENAME) or os.path.getsize(CSV_FILENAME) == 0
    with open(CSV_FILENAME, mode='a', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def download_missing(saved, low, tip, total_missing):
    """Walks from `low` up to `tip`, downloads every block that is not in `saved`.
    Each batch is written to the CSV immediately, so an interruption loses nothing."""
    downloaded = 0
    requests_made = 0
    height = low
    while height <= tip:
        if height in saved:
            height += 1
            continue

        # One request returns `start` and the 14 blocks below it, i.e. height .. height+14
        start = min(height + BATCH_SIZE - 1, tip)
        try:
            blocks = fetch_blocks(start)
        except Exception as e:
            sys.exit(f"Error fetching data: {e}\n"
                     f"Everything downloaded so far is saved; run the script again to continue.")

        by_height = {b['height']: b for b in blocks}
        if height not in by_height:
            sys.exit(f"Unexpected API response for start height {start} (block {height} is missing). "
                     f"Has the API changed its batch size?")

        rows = [to_row(b) for h, b in sorted(by_height.items()) if low <= h <= start and h not in saved]
        append_rows(rows)
        saved.update(r['Block_Height'] for r in rows)
        downloaded += len(rows)
        requests_made += 1
        if requests_made % 20 == 0:
            print(f"  Downloaded {downloaded} of {total_missing} missing blocks...")

        height = start + 1
        if height <= tip:
            time.sleep(PAUSE_BETWEEN_REQUESTS)
    return downloaded


def compact_csv():
    """Removes duplicate rows and sorts the CSV by block height."""
    if not os.path.exists(CSV_FILENAME):
        return
    with open(CSV_FILENAME, mode='r', encoding='utf-8', newline='') as file:
        rows = [r for r in csv.DictReader(file) if r.get('Block_Height')]
    if not rows:
        return

    unique = {int(r['Block_Height']): r for r in rows}
    ordered = [unique[h] for h in sorted(unique)]

    tmp_filename = CSV_FILENAME + ".tmp"
    try:
        with open(tmp_filename, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=FIELDNAMES, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(ordered)
        os.replace(tmp_filename, CSV_FILENAME)
    except OSError as e:
        print(f"WARNING: could not clean up the CSV ({e}). Is it open in another program?")
        return

    removed = len(rows) - len(ordered)
    print(f"CSV: {len(ordered)} blocks (heights {min(unique)}-{max(unique)}), "
          f"{removed} duplicate row(s) removed.")


def main():
    try:
        saved = set(load_saved_heights())
    except Exception as e:
        sys.exit(f"Error reading existing CSV: {e}")

    try:
        tip = max(b['height'] for b in fetch_blocks(None))
    except Exception as e:
        sys.exit(f"Error fetching the latest block: {e}")

    low = MIN_HEIGHT if MIN_HEIGHT is not None else max(0, tip - DAYS_BACK * BLOCKS_PER_DAY + 1)
    wanted = tip - low + 1
    total_missing = sum(1 for h in range(low, tip + 1) if h not in saved)

    print(f"Chain tip: {tip}. Target range: {low}-{tip} ({wanted} blocks).")
    print(f"Already saved: {wanted - total_missing}, missing: {total_missing}.")

    try:
        if total_missing:
            est_requests = math.ceil(total_missing / BATCH_SIZE)
            est_minutes = est_requests * (PAUSE_BETWEEN_REQUESTS + 0.5) / 60
            print(f"About {est_requests} requests needed (roughly {est_minutes:.0f} min).")
            downloaded = download_missing(saved, low, tip, total_missing)
            print(f"Downloaded {downloaded} new blocks to {CSV_FILENAME}.")
        else:
            print("Everything is up to date. No new blocks were added.")
    except KeyboardInterrupt:
        print("\nInterrupted. Everything downloaded so far is saved; run the script again to continue.")
    finally:
        compact_csv()


if __name__ == "__main__":
    main()

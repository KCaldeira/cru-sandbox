#!/usr/bin/env python3
"""Download CRU TS v4.09 country-level precipitation and temperature data,
extract annual (ANN) values, and merge into a single CSV."""

import re
import time
import math

import requests
import pandas as pd

PRE_URL = "https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.09/crucy.2503061057.v4.09/countries/pre/"
TMP_URL = "https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.09/crucy.2503061057.v4.09/countries/tmp/"
OUTPUT_FILE = "/home/kcaldeira/cru-sandbox/cru_climate_data.csv"

MAX_RETRIES = 3
TIMEOUT = 30


def discover_files(url, session):
    """Fetch directory listing and extract .per filenames, excluding aggregate files."""
    resp = session.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    # Match href attributes pointing to .per files
    filenames = re.findall(r'href="([^"]+\.per)"', resp.text)
    # Exclude aggregate files (contain ".all.")
    filenames = [f for f in filenames if ".all." not in f]
    return filenames


def extract_country_name(filename):
    """Extract country name from filename like
    crucy.v4.09.1901.2024.Afghanistan.pre.per -> Afghanistan"""
    # Pattern: crucy.v4.09.1901.2024.{Country}.{var}.per
    parts = filename.split(".")
    # Country name is between the year fields and the variable name
    # parts: ['crucy', 'v4', '09', '1901', '2024', 'CountryName', 'pre', 'per']
    # Country name could contain dots, so join everything between index 5 and -2
    country = ".".join(parts[5:-2])
    return country.replace("_", " ")


def download_file(url, session):
    """Download a file with retry logic. Returns text content."""
    for attempt in range(MAX_RETRIES):
        try:
            resp = session.get(url, timeout=TIMEOUT)
            resp.raise_for_status()
            return resp.text
        except (requests.RequestException, ConnectionError) as e:
            if attempt < MAX_RETRIES - 1:
                wait = 2 ** attempt
                print(f"  Retry {attempt + 1}/{MAX_RETRIES} after {wait}s: {e}")
                time.sleep(wait)
            else:
                print(f"  FAILED after {MAX_RETRIES} attempts: {e}")
                return None


def parse_per_file(text):
    """Parse a .per file and extract Year and ANN (annual) values.

    Format: 3 header lines + 1 column header line, then data rows.
    Fixed-width Fortran format (i5,17f8.1):
      - chars 0:5   -> YEAR
      - chars 133:141 -> ANN (17th field)
    """
    lines = text.splitlines()
    records = []
    # Skip first 4 lines (3 header + 1 column header)
    for line in lines[4:]:
        if len(line) < 141:
            continue
        try:
            year = int(line[0:5].strip())
            ann_str = line[133:141].strip()
            ann_val = float(ann_str)
            if math.isclose(ann_val, -999.0, abs_tol=0.1):
                ann_val = float("nan")
            records.append({"Year": year, "ANN": ann_val})
        except (ValueError, IndexError):
            continue
    return pd.DataFrame(records)


def process_variable(url, var_name, session):
    """Download and parse all country files for one variable.
    Returns DataFrame with columns: Country, Year, <var_name>."""
    print(f"\nDiscovering files for {var_name}...")
    filenames = discover_files(url, session)
    print(f"  Found {len(filenames)} country files")

    all_dfs = []
    for i, fname in enumerate(filenames, 1):
        country = extract_country_name(fname)
        if i % 50 == 0 or i == 1:
            print(f"  Processing {i}/{len(filenames)}: {country}")
        file_url = url + fname
        text = download_file(file_url, session)
        if text is None:
            continue
        df = parse_per_file(text)
        if df.empty:
            continue
        df["Country"] = country
        df = df.rename(columns={"ANN": var_name})
        all_dfs.append(df[["Country", "Year", var_name]])

    result = pd.concat(all_dfs, ignore_index=True)
    print(f"  Total records for {var_name}: {len(result)}")
    return result


def main():
    session = requests.Session()

    # Process temperature
    tmp_df = process_variable(TMP_URL, "Temperature", session)

    # Process precipitation
    pre_df = process_variable(PRE_URL, "Precipitation", session)

    # Merge on Country and Year (outer join)
    print("\nMerging datasets...")
    merged = pd.merge(tmp_df, pre_df, on=["Country", "Year"], how="outer")
    merged = merged.sort_values(["Country", "Year"]).reset_index(drop=True)

    # Write CSV
    merged.to_csv(OUTPUT_FILE, index=False)
    print(f"\nOutput written to {OUTPUT_FILE}")
    print(f"Total rows: {len(merged)}")
    print(f"Countries: {merged['Country'].nunique()}")
    print(f"Year range: {merged['Year'].min()}-{merged['Year'].max()}")
    print(f"\nSample data:")
    print(merged.head(10).to_string(index=False))


if __name__ == "__main__":
    main()

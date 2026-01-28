# CRU Climate Data Downloader

Downloads country-level annual temperature and precipitation data from the [CRU TS v4.09](https://crudata.uea.ac.uk/cru/data/hrg/cru_ts_4.09/) dataset and merges them into a single CSV file.

## Data Source

- **Dataset**: CRU TS v4.09 (Climatic Research Unit, University of East Anglia)
- **Variables**: Near-surface temperature (tmp) and precipitation (pre)
- **Coverage**: 291 countries/territories, 1901-2024
- **Resolution**: Annual means derived from monthly gridded data aggregated to country level

## Output

The script produces `cru_climate_data.csv` with the following columns:

| Column | Description | Units |
|--------|-------------|-------|
| Country | Country or territory name | — |
| Year | Calendar year | — |
| Temperature | Annual mean near-surface temperature | degrees Celsius |
| Precipitation | Annual precipitation | mm/month |

The output contains ~36,000 rows (291 countries x 124 years).

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python download_cru_data.py
```

The script downloads all `.per` files from the CRU server (processed in-memory, no intermediate files saved), parses the fixed-width Fortran-formatted data, and writes the merged result to `cru_climate_data.csv` in the project directory.

## How It Works

1. Discovers available country files from the CRU directory listing
2. Downloads each file with retry logic (3 attempts, exponential backoff)
3. Parses the fixed-width format to extract the annual (ANN) column
4. Merges temperature and precipitation on (Country, Year)
5. Writes the sorted result to CSV

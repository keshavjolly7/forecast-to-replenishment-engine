# Data folder

The M5 data is **not included** in this repository. You download it yourself, and every table in `data/processed/` is rebuilt from it on your computer.

| Folder | What | In git? |
|---|---|---|
| `raw/` | The three original M5 files: `calendar.csv`, `sales_train_evaluation.csv`, `sell_prices.csv` (about 325 MB). | No |
| `processed/` | Tables this project builds from `raw/` with `python src/run_all.py`: weekly sales for 150 SKUs, SKU list, features, forecasts. | No (they contain SKU-level M5 data) |

## How to get the raw files
1. **Official source (recommended):** sign in to Kaggle, open the competition's data page, https://www.kaggle.com/competitions/m5-forecasting-accuracy/data , accept the competition rules, and download `calendar.csv`, `sales_train_evaluation.csv` and `sell_prices.csv` into `data/raw/`. Then run `python src/download_data.py`: it checks the files' SHA-256 fingerprints against the copies used for the published results and downloads nothing.
2. **Convenience:** if a file is missing, `python src/download_data.py` downloads it from the public Hugging Face mirror https://huggingface.co/datasets/kashif/M5 (no login). The mirror has no dataset card or licence of its own, so the Kaggle rules still govern the data.

The copies used here came from the mirror on 26 Nov 2026. The sales file's SHA-256 matches the mirror's published Git-LFS fingerprint, and the shapes match the M5 documentation (30,490 series x 1,941 days). They were not compared byte-for-byte with Kaggle's download (that needs a Kaggle login), so a file from Kaggle could show a fingerprint note; the script reports it and never overwrites your file.

## Licence and terms
* The data comes from the Kaggle competition "M5 Forecasting - Accuracy" (sponsor: University of Nicosia; data from Walmart). Its rules (https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules), section 7, say:
  * *"You may access and use the Competition Data for non-commercial purposes only, including for participating in the Competition and on Kaggle.com forums, and for academic research and education."*
  * *"You agree not to transmit, duplicate, publish, redistribute or otherwise provide or make available the Competition Data to any party not participating in the Competition."*
* For that reason this repository commits **no raw data and no SKU-level or SKU-week-level tables derived from it**. It keeps only code, summary metrics (for example fill rate and WAPE for the whole holdout), charts and screenshots.
* The MIT licence in `LICENSE` covers the code only. It does not cover the M5 data or anything derived from it.

## What the data does and does not contain
* Real Walmart daily unit sales, weekly shelf prices and a calendar (events, SNAP days), 2011-2016. Items are anonymised (ids like `FOODS_3_090`).
* It has **no costs, lead times or inventory levels**. Those are assumptions, listed in `docs/assumptions.md` and set in `src/config.py`.

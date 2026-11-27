# Data folder

| Folder | What | In git? |
|---|---|---|
| `raw/` | The three original M5 files (about 325 MB). Created by `python src/download_data.py`. | No (too big; re-downloadable) |
| `processed/` | Tidy files this project builds from raw (about 340 KB total): weekly sales for 150 SKUs, SKU list, baseline forecasts. | Yes (small, and lets people open the project without downloading 325 MB) |

## Source and licence note
* Original: Kaggle competition "M5 Forecasting - Accuracy" (University of Nicosia / Walmart data), https://www.kaggle.com/competitions/m5-forecasting-accuracy
* Download used here: public Hugging Face mirror https://huggingface.co/datasets/kashif/M5 (no login). We could not compare against Kaggle directly (login needed). The sales file's SHA-256 matches the Git-LFS fingerprint published by the mirror, and shapes match the M5 documentation (30,490 series x 1,941 days). See `src/download_data.py`.
* The Kaggle competition rules limit the data to research / competition / non-commercial use and restrict redistribution. This repo therefore does NOT commit the raw files. Committing the small derived tables of a 150-SKU subset for a portfolio is a judgement call: re-read the rules at the Kaggle link before making the repo public, and if in doubt, also git-ignore `data/processed/` and let people regenerate it.
* The data is real Walmart data from 2011-2016, anonymised at SKU level (item ids like FOODS_3_090). It has NO costs, lead times, or inventory levels. Those are assumptions (see `src/config.py` and `docs/assumptions.md`).

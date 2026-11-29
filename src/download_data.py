"""
download_data.py - get the 3 M5 files this project needs into data/raw/ and check them.

The data is NOT included in this repository (the Kaggle competition rules do not allow
redistribution). Two ways to get it:

  1. Official (recommended): sign in to Kaggle, open
     https://www.kaggle.com/competitions/m5-forecasting-accuracy/data , accept the competition
     rules, download calendar.csv, sales_train_evaluation.csv and sell_prices.csv, and put them in
     data/raw/. Then run this script: it only checks the fingerprints and downloads nothing.
  2. Convenience: if a file is missing, this script downloads it from the public Hugging Face
     mirror https://huggingface.co/datasets/kashif/M5 (no login). That mirror has no dataset card
     or licence of its own; the Kaggle rules still apply to the data.

The SHA-256 fingerprints below are the files this project was built from (downloaded 2026-11-26
from the mirror; the sales file matches the mirror's published Git-LFS fingerprint and the
shapes match the M5 documentation: 30,490 series x 1,941 days). A file that is present but has a
different fingerprint is reported and left untouched, never overwritten.

Run:  python src/download_data.py        (~325 MB if it has to download)
"""
import hashlib
import urllib.request
import config as cfg

BASE = "https://huggingface.co/datasets/kashif/M5/resolve/main/"
FILES = {  # file name -> SHA-256 of the copy used to produce the published results
    "calendar.csv": "d12b5914ef03e66649adf5dd9e996e6602251c22b7a6af8f1f7e3aa12f8860f5",
    "sales_train_evaluation.csv": "4b4a47c44c38380d2a9168216fea8c9ff2f31b1ddb772f8a0995952a038b8aa0",
    "sell_prices.csv": "9da3ad1f8b8ccacdbdc70612191dd375ec24a4ac6625c24b75b3bc60b0bed2ef",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    cfg.RAW.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        dest = cfg.RAW / name
        if dest.exists():
            if sha256(dest) == expected:
                print(f"OK (fingerprint matches): {name}")
            else:
                print(f"NOTE: {name} is present but its fingerprint differs from the one recorded here. "
                      "It was left as is; results may differ slightly from the published numbers.")
            continue
        print(f"Downloading {name} from the Hugging Face mirror ...")
        urllib.request.urlretrieve(BASE + name, dest)
        status = "OK" if sha256(dest) == expected else "WARNING: fingerprint differs from the one recorded here"
        print(f"  {status}")


if __name__ == "__main__":
    main()

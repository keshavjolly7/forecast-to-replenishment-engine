"""
download_data.py - fetch the 3 M5 files this project needs into data/raw/.

Source: public mirror on Hugging Face (no login needed): https://huggingface.co/datasets/kashif/M5
Original: Kaggle "M5 Forecasting - Accuracy" competition (https://www.kaggle.com/competitions/m5-forecasting-accuracy),
          run by the University of Nicosia (MOFC) with Walmart data. We could not compare against Kaggle directly
          (it needs a login), but the sales file's SHA-256 matches the Git-LFS fingerprint published by
          the mirror, and the file shapes match the M5 documentation (30,490 series x 1,941 days).
Files already present with the right fingerprint are skipped, so it is safe to re-run.

Run:  python src/download_data.py        (~325 MB, a few minutes)
"""
import hashlib
import urllib.request
import config as cfg

BASE = "https://huggingface.co/datasets/kashif/M5/resolve/main/"
FILES = {  # file name -> SHA-256 recorded when we downloaded it on 2026-11-26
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
        if dest.exists() and sha256(dest) == expected:
            print(f"OK (already downloaded): {name}")
            continue
        print(f"Downloading {name} ...")
        urllib.request.urlretrieve(BASE + name, dest)
        status = "OK" if sha256(dest) == expected else "WARNING: fingerprint differs from the one we recorded"
        print(f"  {status}")


if __name__ == "__main__":
    main()

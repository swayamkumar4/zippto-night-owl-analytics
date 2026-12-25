
import sys
import shutil
import zipfile
import subprocess

from pathlib import Path
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent.parent

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

DATASET_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/"
    "1797833337810-zippto_night_owl_v1.1.zip"
)

ZIP_PATH = ROOT / "data" / "zippto_dataset.zip"

REQUIRED_RAW_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json"
]

REQUIRED_PROCESSED_FILES = [
    "orders_with_economics.parquet",
    "store_nights.parquet"
]


def raw_data_exists():

    return all(
        (RAW / file).is_file()
        for file in REQUIRED_RAW_FILES
    )


def processed_data_exists():

    return all(
        (PROCESSED / file).is_file()
        and (PROCESSED / file).stat().st_size > 0
        for file in REQUIRED_PROCESSED_FILES
    )


def download_dataset():

    print("Downloading official Zippto dataset...")

    RAW.mkdir(parents=True, exist_ok=True)

    try:

        with urlopen(
            DATASET_URL,
            timeout=120
        ) as response:

            with open(ZIP_PATH, "wb") as output:

                shutil.copyfileobj(response, output)

        print("Dataset downloaded successfully.")

        with zipfile.ZipFile(ZIP_PATH, "r") as archive:

            extracted = set()

            for member in archive.infolist():

                if member.is_dir():
                    continue

                filename = Path(member.filename).name

                if filename not in REQUIRED_RAW_FILES:
                    continue

                if filename in extracted:

                    raise ValueError(
                        f"Duplicate archive file: {filename}"
                    )

                destination = RAW / filename

                with archive.open(member) as source:

                    with open(destination, "wb") as target:

                        shutil.copyfileobj(source, target)

                extracted.add(filename)

                print(f"Extracted: {filename}")

        if not raw_data_exists():

            raise FileNotFoundError(
                "Required dataset files are missing."
            )

    finally:

        ZIP_PATH.unlink(missing_ok=True)


def run_script(filename):

    script = ROOT / "src" / filename

    print(f"\nRunning {filename}...")

    subprocess.run(
        [sys.executable, str(script)],
        cwd=ROOT,
        check=True
    )

    print(f"Completed: {filename}")


def prepare_data():

    RAW.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)

    if processed_data_exists():

        print("Required processed datasets already exist.")
        print("Data preparation skipped.")

        return

    if not raw_data_exists():

        download_dataset()

    else:

        print("Raw dataset already exists.")

    pipeline = [
        "data_cleaning.py",
        "data_validation.py",
        "unit_economics.py"
    ]

    for filename in pipeline:

        run_script(filename)

    if not processed_data_exists():

        raise RuntimeError(
            "Data preparation failed. "
            "Required processed files were not generated."
        )

    print("\nData preparation completed successfully.")


if __name__ == "__main__":

    prepare_data()

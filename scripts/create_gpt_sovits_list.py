from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
METADATA_CSV = ROOT / "data" / "metadata" / "metadata.csv"
OUTPUT_LIST = ROOT / "data" / "metadata" / "gpt_sovits.list"


def main() -> None:
    rows: list[str] = []
    with METADATA_CSV.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            audio = row["audio"].strip()
            text = row["text"].strip().replace("|", "，")
            wav_path = (PROCESSED_DIR / audio).resolve()
            if not wav_path.exists():
                raise FileNotFoundError(wav_path)
            rows.append(f"{wav_path}|me|zh|{text}")

    OUTPUT_LIST.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_LIST.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} rows to {OUTPUT_LIST}")


if __name__ == "__main__":
    main()


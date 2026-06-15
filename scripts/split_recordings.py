from __future__ import annotations

import argparse
import csv
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
METADATA_DIR = ROOT / "data" / "metadata"
TEXT_FILE = ROOT / "docs" / "recording_texts_zh.md"


@dataclass
class Segment:
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def load_texts() -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    pattern = re.compile(r"^(\d{4})\s+(.+)$")
    for line in TEXT_FILE.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line.strip())
        if match:
            rows.append((match.group(1), match.group(2)))
    return rows


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wav:
        return wav.getnframes() / float(wav.getframerate())


def detect_speech_segments(path: Path, silence_db: int, min_silence: float) -> list[Segment]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(path),
        "-af",
        f"silencedetect=noise={silence_db}dB:d={min_silence}",
        "-f",
        "null",
        "NUL",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    output = result.stderr.splitlines()
    duration = wav_duration(path)
    silences: list[tuple[float, float]] = []
    current_start: float | None = None
    start_re = re.compile(r"silence_start:\s*([0-9.]+)")
    end_re = re.compile(r"silence_end:\s*([0-9.]+)")
    for line in output:
        start_match = start_re.search(line)
        if start_match:
            current_start = float(start_match.group(1))
            continue
        end_match = end_re.search(line)
        if end_match and current_start is not None:
            silences.append((current_start, float(end_match.group(1))))
            current_start = None
    if current_start is not None:
        silences.append((current_start, duration))

    segments: list[Segment] = []
    cursor = 0.0
    for silence_start, silence_end in silences:
        if silence_start > cursor:
            segments.append(Segment(cursor, silence_start))
        cursor = max(cursor, silence_end)
    if cursor < duration:
        segments.append(Segment(cursor, duration))

    cleaned: list[Segment] = []
    for seg in segments:
        start = max(0.0, seg.start - 0.12)
        end = min(duration, seg.end + 0.18)
        if end - start >= 0.6:
            cleaned.append(Segment(start, end))
    return cleaned


def choose_segments(path: Path, expected: int = 10) -> tuple[list[Segment], str]:
    per_file_params = {
        "0001.wav": (-28, 0.60),
        "0002.wav": (-22, 0.80),
        "0003.wav": (-22, 0.80),
        "0004.wav": (-30, 0.60),
        "0005.wav": (-26, 0.60),
        "0006.wav": (-30, 0.60),
        "0007.wav": (-28, 0.45),
        "0008.wav": (-32, 0.40),
        "0009.wav": (-28, 0.60),
        "0010.wav": (-22, 0.80),
        "0011.wav": (-30, 0.60),
        "0012.wav": (-30, 0.45),
    }
    if path.name in per_file_params:
        silence_db, min_silence = per_file_params[path.name]
        label = f"{silence_db}dB/{min_silence:.2f}s"
        return detect_speech_segments(path, silence_db, min_silence), label

    attempts = [
        (-32, 0.35),
        (-32, 0.30),
        (-30, 0.45),
        (-30, 0.40),
        (-28, 0.45),
        (-28, 0.40),
        (-24, 0.45),
        (-35, 0.45),
        (-35, 0.35),
        (-38, 0.35),
        (-40, 0.30),
        (-42, 0.25),
        (-45, 0.20),
    ]
    candidates: list[tuple[int, list[Segment], str]] = []
    for silence_db, min_silence in attempts:
        segments = detect_speech_segments(path, silence_db, min_silence)
        label = f"{silence_db}dB/{min_silence:.2f}s"
        candidates.append((abs(len(segments) - expected), segments, label))
        if len(segments) == expected:
            return segments, label
    candidates.sort(key=lambda item: item[0])
    return candidates[0][1], candidates[0][2]


def run_ffmpeg_cut(source: Path, target: Path, start: float, duration: float) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{start:.3f}",
        "-i",
        str(source),
        "-t",
        f"{duration:.3f}",
        "-ac",
        "1",
        "-ar",
        "44100",
        "-vn",
        str(target),
    ]
    subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write split wav files")
    args = parser.parse_args()

    texts = load_texts()
    raw_files = sorted(RAW_DIR.glob("*.wav"))
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    metadata_rows: list[tuple[str, str]] = []
    report_rows: list[dict[str, str]] = []
    text_index = 0

    for group_index, source in enumerate(raw_files, start=1):
        segments, method = choose_segments(source, expected=10)
        for item_index, segment in enumerate(segments, start=1):
            text_id, text = texts[text_index] if text_index < len(texts) else ("", "")
            filename = f"{text_id or group_index:0>4}.wav"
            target = PROCESSED_DIR / filename
            if args.apply and text_id:
                run_ffmpeg_cut(source, target, segment.start, segment.duration)
            if text_id:
                metadata_rows.append((filename, text))
            report_rows.append(
                {
                    "source": source.name,
                    "target": filename,
                    "segment": str(item_index),
                    "start": f"{segment.start:.3f}",
                    "end": f"{segment.end:.3f}",
                    "duration": f"{segment.duration:.3f}",
                    "text_id": text_id,
                    "method": method,
                }
            )
            text_index += 1

    mode = "APPLY" if args.apply else "DRY RUN"
    print(f"{mode}: raw_files={len(raw_files)}, metadata_rows={len(metadata_rows)}, segments={len(report_rows)}")
    for source in raw_files:
        source_rows = [row for row in report_rows if row["source"] == source.name]
        durations = ", ".join(row["duration"] for row in source_rows)
        method = source_rows[0]["method"] if source_rows else ""
        print(f"{source.name}: {len(source_rows)} segments via {method} [{durations}]")

    if args.apply:
        metadata_path = METADATA_DIR / "metadata.csv"
        with metadata_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["audio", "text"])
            writer.writerows(metadata_rows)

        report_path = METADATA_DIR / "split_report.csv"
        with report_path.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["source", "target", "segment", "start", "end", "duration", "text_id", "method"],
            )
            writer.writeheader()
            writer.writerows(report_rows)


if __name__ == "__main__":
    main()

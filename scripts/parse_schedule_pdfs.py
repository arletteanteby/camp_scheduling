#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


DAY_PATTERN = re.compile(r"^(MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY)\b", re.IGNORECASE)
TIME_PATTERN = re.compile(r"\b\d{1,2}:\d{2}-\d{1,2}:\d{2}\b")
TIME_ROW_START_PATTERN = re.compile(r"^\d{1,2}:\d{2}-\d{1,2}:\d{2}\b")
GROUP_PATTERN = re.compile(
    r"(?P<group>[A-Za-z0-9/.\-]+)\s+(?P<gender>girls|boys)-(?P<size>\d+)\s+(?P<schedule>.+)$",
    re.IGNORECASE,
)
STATUS_ONLY_PATTERN = re.compile(
    r"(?P<group>[A-Za-z0-9/.\-]+)\s+(?P<status>TRIP|OVERNIGHT)\s*(?P<rest>.*)$",
    re.IGNORECASE,
)
WORD_PATTERN = re.compile(r"[A-Za-z0-9]+")


@dataclass
class ParsedGroupLine:
    group_code: str
    gender: str | None
    size: int | None
    schedule_text: str
    preface_text: str


def normalize_spaces(value: str) -> str:
    return " ".join(value.split())


def infer_day_from_filename(pdf_path: Path) -> str | None:
    upper_name = pdf_path.stem.upper()
    for day_name in ("MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"):
        if day_name in upper_name:
            return day_name.title()
    return None


def extract_pdf_text(pdf_path: Path) -> str:
    swift_code = (
        "import Foundation; import PDFKit; "
        "let p = CommandLine.arguments[1]; "
        "let u = URL(fileURLWithPath: p); "
        "guard let d = PDFDocument(url: u) else { "
        "fputs(\"Failed to open PDF\\n\", stderr); exit(1) }; "
        "for i in 0..<d.pageCount { "
        "if let pg = d.page(at: i) { print(pg.string ?? \"\") } }"
    )
    cmd = [
        "swift",
        "-e",
        swift_code,
        str(pdf_path),
    ]
    result = subprocess.run(
        cmd,
        check=True,
        text=True,
        capture_output=True,
        env={**os.environ, "CLANG_MODULE_CACHE_PATH": "/tmp/clang-module-cache"},
    )
    return result.stdout


def parse_group_line(line: str) -> ParsedGroupLine | None:
    match = GROUP_PATTERN.match(line)
    preface = ""
    if match is None:
        match = GROUP_PATTERN.search(line)
        if match is not None and match.start() > 0:
            preface = line[: match.start()].strip()
    if match is not None:
        return ParsedGroupLine(
            group_code=match.group("group"),
            gender=match.group("gender").lower(),
            size=int(match.group("size")),
            schedule_text=match.group("schedule").strip(),
            preface_text=preface,
        )

    status_match = STATUS_ONLY_PATTERN.match(line)
    preface = ""
    if status_match is None:
        status_match = STATUS_ONLY_PATTERN.search(line)
        if status_match is not None and status_match.start() > 0:
            preface = line[: status_match.start()].strip()
    if status_match is not None:
        status = status_match.group("status").upper()
        rest = status_match.group("rest").strip()
        schedule_text = status if not rest else f"{status} {rest}"
        return ParsedGroupLine(
            group_code=status_match.group("group"),
            gender=None,
            size=None,
            schedule_text=schedule_text,
            preface_text=preface,
        )

    return None


def detect_status(sequence_text: str, expected_slots: int) -> tuple[str | None, int]:
    words = [w.upper() for w in WORD_PATTERN.findall(sequence_text)]
    if not words:
        return None, 0

    trip_count = sum(1 for w in words if w == "TRIP")
    overnight_count = sum(1 for w in words if w == "OVERNIGHT")
    threshold = max(2, expected_slots - 1) if expected_slots > 0 else 2

    if trip_count >= overnight_count and trip_count >= threshold:
        return "TRIP", trip_count
    if overnight_count > trip_count and overnight_count >= threshold:
        return "OVERNIGHT", overnight_count
    return None, 0


def group_division(group_code: str) -> str:
    if group_code.upper().startswith("K"):
        return "K"
    if group_code.lower().startswith("6th-9th"):
        return "6-9"
    match = re.match(r"^(\d+)", group_code)
    if match:
        return match.group(1)
    return "other"


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_outputs(source_dir: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = source_dir / "extracted_raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    pdf_paths = sorted(source_dir.glob("*.pdf"))
    if not pdf_paths:
        raise FileNotFoundError(f"No PDF files found in {source_dir}")

    header_rows: list[dict] = []
    schedule_rows: list[dict] = []
    orphan_rows: list[dict] = []

    for pdf_path in pdf_paths:
        default_day = infer_day_from_filename(pdf_path)
        extracted_text = extract_pdf_text(pdf_path)
        raw_text_path = raw_dir / f"{pdf_path.stem}.txt"
        raw_text_path.write_text(extracted_text, encoding="utf-8")

        lines = [normalize_spaces(line) for line in extracted_text.splitlines()]
        current_day = default_day
        current_timeslots: list[str] = []
        section_index = 0
        last_record_idx: int | None = None

        for line_num, line in enumerate(lines, start=1):
            if not line:
                continue

            day_match = DAY_PATTERN.match(line)
            times = TIME_PATTERN.findall(line)
            if day_match and times:
                current_day = day_match.group(1).title()
                current_timeslots = times
                section_index += 1
                header_rows.append(
                    {
                        "source_pdf": pdf_path.name,
                        "source_line": line_num,
                        "day": current_day,
                        "section_index": section_index,
                        "timeslot_count": len(current_timeslots),
                        "timeslots": "; ".join(current_timeslots),
                        "header_text": line,
                    }
                )
                last_record_idx = None
                continue

            if TIME_ROW_START_PATTERN.match(line) and times:
                section_index += 1
                current_timeslots = times
                header_rows.append(
                    {
                        "source_pdf": pdf_path.name,
                        "source_line": line_num,
                        "day": current_day,
                        "section_index": section_index,
                        "timeslot_count": len(current_timeslots),
                        "timeslots": "; ".join(current_timeslots),
                        "header_text": line,
                    }
                )
                last_record_idx = None
                continue

            parsed = parse_group_line(line)
            if parsed is not None:
                if parsed.preface_text and last_record_idx is not None:
                    schedule_rows[last_record_idx]["continuation_lines"].append(parsed.preface_text)
                schedule_rows.append(
                    {
                        "source_pdf": pdf_path.name,
                        "source_line": line_num,
                        "day": current_day,
                        "section_index": section_index,
                        "timeslots": list(current_timeslots),
                        "group_code": parsed.group_code,
                        "gender": parsed.gender,
                        "size": parsed.size,
                        "schedule_text": parsed.schedule_text,
                        "continuation_lines": [],
                    }
                )
                last_record_idx = len(schedule_rows) - 1
                continue

            if last_record_idx is not None:
                schedule_rows[last_record_idx]["continuation_lines"].append(line)
            else:
                orphan_rows.append(
                    {
                        "source_pdf": pdf_path.name,
                        "source_line": line_num,
                        "day": current_day,
                        "section_index": section_index,
                        "text": line,
                    }
                )

    unigram_counter: Counter[str] = Counter()
    bigram_counter: Counter[str] = Counter()
    by_day_counter: Counter[str] = Counter()
    by_gender_counter: Counter[str] = Counter()
    by_division_counter: Counter[str] = Counter()
    status_counter: Counter[str] = Counter()
    sizes_by_division: dict[str, list[int]] = defaultdict(list)

    enriched_rows: list[dict] = []
    for row in schedule_rows:
        continuation_text = " | ".join(row["continuation_lines"])
        sequence_text = normalize_spaces(
            f'{row["schedule_text"]} {continuation_text}'.strip()
        )
        timeslot_count = len(row["timeslots"])
        status, status_count = detect_status(sequence_text, timeslot_count)
        status_coverage = round(status_count / timeslot_count, 3) if timeslot_count else None

        division = group_division(row["group_code"])
        by_day_counter[str(row["day"])] += 1
        by_division_counter[division] += 1
        if row["gender"]:
            by_gender_counter[row["gender"]] += 1
        if row["size"] is not None:
            sizes_by_division[division].append(int(row["size"]))
        if status:
            status_counter[status] += 1

        if status is None:
            tokens = [tok.lower() for tok in WORD_PATTERN.findall(sequence_text)]
            for token in tokens:
                if token.isdigit():
                    continue
                unigram_counter[token] += 1
            for first, second in zip(tokens, tokens[1:]):
                if first.isdigit() or second.isdigit():
                    continue
                bigram_counter[f"{first} {second}"] += 1

        enriched_rows.append(
            {
                "source_pdf": row["source_pdf"],
                "source_line": row["source_line"],
                "day": row["day"],
                "section_index": row["section_index"],
                "timeslot_count": timeslot_count,
                "timeslots": "; ".join(row["timeslots"]),
                "group_code": row["group_code"],
                "division": division,
                "gender": row["gender"] or "",
                "size": row["size"] if row["size"] is not None else "",
                "schedule_text": row["schedule_text"],
                "continuation_text": continuation_text,
                "combined_text": sequence_text,
                "detected_status": status or "",
                "status_coverage": status_coverage if status_coverage is not None else "",
            }
        )

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_dir": str(source_dir),
        "source_pdfs": [path.name for path in sorted(pdf_paths)],
        "rows": {
            "timeslot_headers": len(header_rows),
            "group_schedules": len(enriched_rows),
            "orphan_lines": len(orphan_rows),
        },
        "distribution": {
            "groups_by_day": dict(by_day_counter),
            "groups_by_gender": dict(by_gender_counter),
            "groups_by_division": dict(by_division_counter),
            "detected_status_rows": dict(status_counter),
        },
        "size_stats_by_division": {
            division: {
                "count": len(values),
                "avg": round(sum(values) / len(values), 2),
                "min": min(values),
                "max": max(values),
            }
            for division, values in sorted(sizes_by_division.items())
            if values
        },
        "top_unigrams_non_status_rows": [
            {"term": term, "count": count}
            for term, count in unigram_counter.most_common(50)
        ],
        "top_bigrams_non_status_rows": [
            {"term": term, "count": count}
            for term, count in bigram_counter.most_common(50)
        ],
    }

    write_csv(
        out_dir / "timeslot_headers.csv",
        header_rows,
        [
            "source_pdf",
            "source_line",
            "day",
            "section_index",
            "timeslot_count",
            "timeslots",
            "header_text",
        ],
    )
    write_csv(
        out_dir / "group_schedules.csv",
        enriched_rows,
        [
            "source_pdf",
            "source_line",
            "day",
            "section_index",
            "timeslot_count",
            "timeslots",
            "group_code",
            "division",
            "gender",
            "size",
            "schedule_text",
            "continuation_text",
            "combined_text",
            "detected_status",
            "status_coverage",
        ],
    )
    write_jsonl(out_dir / "group_schedules.jsonl", enriched_rows)
    write_jsonl(out_dir / "orphan_lines.jsonl", orphan_rows)
    (out_dir / "pattern_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract schedule PDFs into structured CSV/JSON for model training."
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path("source_data"),
        help="Directory containing PDF files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("source_data/structured"),
        help="Directory where structured outputs are written.",
    )
    args = parser.parse_args()
    build_outputs(args.source_dir, args.output_dir)
    print(f"Structured outputs written to: {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()

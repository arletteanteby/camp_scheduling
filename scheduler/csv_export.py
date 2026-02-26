import csv
from pathlib import Path
from typing import Mapping, Sequence

DEFAULT_DAY_ORDER = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4}


def write_schedule_grid(
    out_path: Path,
    rows: Sequence[dict],
    group_by_name: Mapping[int, str],
    timeslot_meta: Mapping[int, dict],
    day_order: Mapping[str, int] | None = None,
) -> None:
    day_order = day_order or DEFAULT_DAY_ORDER
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sorted_timeslot_ids = sorted(
        timeslot_meta.keys(),
        key=lambda ts_id: (
            day_order.get(timeslot_meta[ts_id]["day"], 99),
            timeslot_meta[ts_id]["block_index"],
        ),
    )

    timeslot_label = {}
    for ts_id in sorted_timeslot_ids:
        ts = timeslot_meta[ts_id]
        day = ts["day"] or "UNK"
        start = ts["start_time"] or "NA"
        end = ts["end_time"] or "NA"
        timeslot_label[ts_id] = f"{day}_{start}-{end}"

    fieldnames = ["group_name"] + [timeslot_label[ts_id] for ts_id in sorted_timeslot_ids]

    by_group_and_slot = {}
    for row in rows:
        by_group_and_slot[(row["group_id"], row["timeslot_id"])] = (
            f'{row["activity_name"]} @ {row["location_name"]}'
        )

    grid_rows = []
    sorted_groups = sorted(group_by_name.items(), key=lambda item: item[1])
    for group_id, group_name in sorted_groups:
        out_row = {"group_name": group_name}
        for ts_id in sorted_timeslot_ids:
            out_row[timeslot_label[ts_id]] = by_group_and_slot.get((group_id, ts_id), "")
        grid_rows.append(out_row)

    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(grid_rows)

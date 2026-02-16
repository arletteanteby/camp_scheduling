import argparse
import csv
import sqlite3
from collections import defaultdict
from pathlib import Path

from ortools.sat.python import cp_model

DB_PATH = Path("data/camp.db")
DEFAULT_CSV_OUT = Path("data/schedule_grid.csv")
DAY_ORDER = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4}


def load_data(conn):
    cur = conn.cursor()

    cur.execute("SELECT group_id, name, size, gender_rule FROM group_table;")
    groups = cur.fetchall()
    group_ids = [g[0] for g in groups]
    group_by_name = {g[0]: g[1] for g in groups}
    group_by_size = {g[0]: g[2] for g in groups}
    group_by_gender = {g[0]: g[3] for g in groups}

    cur.execute("SELECT timeslot_id, day, block_index, start_time, end_time FROM timeslot;")
    timeslots = cur.fetchall()
    timeslot_ids = [r[0] for r in timeslots]
    timeslot_meta = {
        r[0]: {
            "day": r[1],
            "block_index": r[2],
            "start_time": r[3],
            "end_time": r[4],
        }
        for r in timeslots
    }

    # COALESCE = offering capacity if override exists, else default activity capacity.
    cur.execute(
        """
        SELECT
            o.offering_id,
            o.timeslot_id,
            COALESCE(o.capacity_override, a.capacity) AS cap,
            a.name AS activity_name,
            l.name AS location_name,
            a.gender_rule,
            a.earliest_start_time,
            a.latest_end_time
        FROM activity_offering o
        JOIN activity a ON a.activity_id = o.activity_id
        JOIN location l ON l.location_id = o.location_id;
        """
    )
    offerings = cur.fetchall()

    offering_timeslot = {}
    offering_capacity = {}
    offering_meta = {}
    offering_rules = {}
    offerings_by_timeslot = defaultdict(list)

    for (
        off_id,
        ts_id,
        cap,
        activity_name,
        location_name,
        activity_gender_rule,
        earliest_start_time,
        latest_end_time,
    ) in offerings:
        offering_timeslot[off_id] = ts_id
        offering_capacity[off_id] = cap
        offerings_by_timeslot[ts_id].append(off_id)
        offering_meta[off_id] = {
            "activity_name": activity_name,
            "location_name": location_name,
        }
        offering_rules[off_id] = {
            "activity_gender_rule": activity_gender_rule,
            "earliest_start_time": earliest_start_time,
            "latest_end_time": latest_end_time,
        }

    return (
        group_ids,
        group_by_name,
        group_by_size,
        group_by_gender,
        timeslot_ids,
        timeslot_meta,
        offering_timeslot,
        offering_capacity,
        offering_meta,
        offering_rules,
        offerings_by_timeslot,
    )


def is_assignment_eligible(
    g_id,
    off_id,
    group_by_gender,
    offering_timeslot,
    timeslot_meta,
    offering_rules,
):
    rule = offering_rules[off_id]

    # Activity gender compatibility
    activity_gender_rule = rule["activity_gender_rule"]
    group_gender = group_by_gender[g_id]
    if activity_gender_rule != "both" and activity_gender_rule != group_gender:
        return False

    # Activity time window
    ts_id = offering_timeslot[off_id]
    ts = timeslot_meta[ts_id]
    start_time = ts["start_time"]
    end_time = ts["end_time"]
    earliest_start_time = rule["earliest_start_time"]
    latest_end_time = rule["latest_end_time"]
    if earliest_start_time is not None:
        if start_time is None or start_time < earliest_start_time:
            return False
    if latest_end_time is not None:
        if end_time is None or end_time > latest_end_time:
            return False

    return True


def build_model(
    group_ids,
    group_by_size,
    group_by_gender,
    timeslot_ids,
    timeslot_meta,
    offering_timeslot,
    offering_capacity,
    offering_rules,
    offerings_by_timeslot,
):
    model = cp_model.CpModel()

    assign = {}
    for ts_id in timeslot_ids:
        for off_id in offerings_by_timeslot[ts_id]:
            for g_id in group_ids:
                if is_assignment_eligible(
                    g_id,
                    off_id,
                    group_by_gender,
                    offering_timeslot,
                    timeslot_meta,
                    offering_rules,
                ):
                    assign[g_id, off_id] = model.NewBoolVar(f"assign_g{g_id}_o{off_id}")

    # Each group is assigned to exactly one offering per timeslot
    for g_id in group_ids:
        for ts_id in timeslot_ids:
            eligible_vars = [
                assign[g_id, off_id]
                for off_id in offerings_by_timeslot[ts_id]
                if (g_id, off_id) in assign
            ]
            if not eligible_vars:
                ts = timeslot_meta[ts_id]
                raise ValueError(
                    f"No eligible offerings for group {g_id} in timeslot {ts_id} "
                    f"({ts['day']} block {ts['block_index']} {ts['start_time']}-{ts['end_time']})."
                )
            model.Add(sum(eligible_vars) == 1)

    # Offering capacity constraint
    for off_id, cap in offering_capacity.items():
        assigned_load_terms = [
            assign[g_id, off_id] * group_by_size[g_id]
            for g_id in group_ids
            if (g_id, off_id) in assign
        ]
        if assigned_load_terms:
            model.Add(sum(assigned_load_terms) <= cap)

    return model, assign


def extract_solution_rows(
    solver,
    assign,
    group_by_name,
    offering_timeslot,
    offering_meta,
    timeslot_meta,
):
    rows = []
    for (g_id, off_id), var in assign.items():
        if solver.Value(var) != 1:
            continue
        ts_id = offering_timeslot[off_id]
        ts = timeslot_meta[ts_id]
        meta = offering_meta[off_id]
        rows.append(
            {
                "group_id": g_id,
                "group_name": group_by_name[g_id],
                "timeslot_id": ts_id,
                "day": ts["day"],
                "block_index": ts["block_index"],
                "start_time": ts["start_time"],
                "end_time": ts["end_time"],
                "activity_name": meta["activity_name"],
                "location_name": meta["location_name"],
            }
        )
    rows.sort(
        key=lambda r: (
            DAY_ORDER.get(r["day"], 99),
            r["block_index"],
            r["group_name"],
        )
    )
    return rows


def write_schedule_grid(
    out_path: Path,
    rows,
    group_by_name,
    timeslot_meta,
):
    out_path.parent.mkdir(parents=True, exist_ok=True)

    sorted_timeslot_ids = sorted(
        timeslot_meta.keys(),
        key=lambda ts_id: (
            DAY_ORDER.get(timeslot_meta[ts_id]["day"], 99),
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


def main():
    parser = argparse.ArgumentParser(description="Solve the camp schedule and export a grid CSV.")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=DB_PATH,
        help="Path to SQLite database.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_CSV_OUT,
        help="Output CSV file path.",
    )
    args = parser.parse_args()

    if not args.db_path.exists():
        raise FileNotFoundError(f"Database not found: {args.db_path}")

    conn = sqlite3.connect(args.db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        (
            group_ids,
            group_by_name,
            group_by_size,
            group_by_gender,
            timeslot_ids,
            timeslot_meta,
            offering_timeslot,
            offering_capacity,
            offering_meta,
            offering_rules,
            offerings_by_timeslot,
        ) = load_data(conn)
    finally:
        conn.close()

    model, assign = build_model(
        group_ids,
        group_by_size,
        group_by_gender,
        timeslot_ids,
        timeslot_meta,
        offering_timeslot,
        offering_capacity,
        offering_rules,
        offerings_by_timeslot,
    )

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        rows = extract_solution_rows(
            solver,
            assign,
            group_by_name,
            offering_timeslot,
            offering_meta,
            timeslot_meta,
        )
        write_schedule_grid(
            out_path=args.out,
            rows=rows,
            group_by_name=group_by_name,
            timeslot_meta=timeslot_meta,
        )
        print(f"Wrote grid schedule CSV to {args.out.resolve()}")
    else:
        print("No solution found.")


if __name__ == "__main__":
    main()

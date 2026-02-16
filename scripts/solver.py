import sqlite3
from pathlib import Path
from collections import defaultdict
from ortools.sat.python import cp_model

DB_PATH = Path("data/camp.db")

def load_data(conn):
    cur = conn.cursor()
    cur.execute("SELECT group_id, size, gender_rule FROM group_table;")
    groups = cur.fetchall()
    group_ids = [g[0] for g in groups]
    group_by_size = {g[0]: g[1] for g in groups}
    group_by_gender = {g[0]: g[2] for g in groups}

    cur.execute("SELECT timeslot_id, start_time, end_time FROM timeslot;")
    timeslots = cur.fetchall()
    timeslot_ids = [r[0] for r in timeslots]
    timeslot_start = {r[0]: r[1] for r in timeslots}
    timeslot_end = {r[0]: r[2] for r in timeslots}

    # COALESCE = offering capacity if override exists, else default activity capacity.
    cur.execute(
        """
        SELECT
            o.offering_id,
            o.timeslot_id,
            o.activity_id,
            COALESCE(o.capacity_override, a.capacity) AS cap,
            a.gender_rule,
            a.earliest_start_time,
            a.latest_end_time
        FROM activity_offering o
        JOIN activity a ON a.activity_id = o.activity_id;
        """
    )
    offerings = cur.fetchall()

    offering_timeslot = {}
    offering_activity = {}
    offering_capacity = {}
    offering_rules = {}

    offerings_by_timeslot = defaultdict(list)

    for (off_id, ts_id,act_id,cap,activity_gender_rule,earliest_start_time,latest_end_time,) in offerings:
        offering_timeslot[off_id] = ts_id
        offering_activity[off_id] = act_id
        offering_capacity[off_id] = cap
        offerings_by_timeslot[ts_id].append(off_id)
        offering_rules[off_id] = {
            "activity_gender_rule": activity_gender_rule,
            "earliest_start_time": earliest_start_time,
            "latest_end_time": latest_end_time,
        }

    return (
        group_ids,
        group_by_size,
        group_by_gender,
        timeslot_ids,
        timeslot_start,
        timeslot_end,
        offering_timeslot,
        offering_activity,
        offering_capacity,
        offering_rules,
        offerings_by_timeslot,
    )


def is_assignment_eligible(
    g_id,
    off_id,
    group_by_gender,
    offering_timeslot,
    timeslot_start,
    timeslot_end,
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
    start_time = timeslot_start.get(ts_id)
    end_time = timeslot_end.get(ts_id)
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
    timeslot_start,
    timeslot_end,
    offering_timeslot,
    offering_activity,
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
                    timeslot_start,
                    timeslot_end,
                    offering_rules,
                ):
                    assign[g_id, off_id] = model.NewBoolVar(f"assign_g{g_id}_o{off_id}")

    # Each group is assigned to exactly one offering per timeslot
    for g_id in group_ids:
        for ts_id in timeslot_ids:
            eligible_vars = [assign[g_id, off_id] for off_id in offerings_by_timeslot[ts_id] if (g_id, off_id) in assign]
            if not eligible_vars:
                raise ValueError(
                    f"No eligible offerings for group {g_id} in timeslot {ts_id} "
                    f"(start={timeslot_start.get(ts_id)}, end={timeslot_end.get(ts_id)})."
                )
            model.Add(sum(eligible_vars) == 1)

    # Offering capacity constraint
    for off_id, cap in offering_capacity.items():
        assigned_load_terms = [ assign[g_id, off_id] * group_by_size[g_id] for g_id in group_ids if (g_id, off_id) in assign]
        if assigned_load_terms:
            model.Add(sum(assigned_load_terms) <= cap)

    return model, assign


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run scripts/init_db.py first.")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        (
            group_ids,
            group_by_size,
            group_by_gender,
            timeslot_ids,
            timeslot_start,
            timeslot_end,
            offering_timeslot,
            offering_activity,
            offering_capacity,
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
        timeslot_start,
        timeslot_end,
        offering_timeslot,
        offering_activity,
        offering_capacity,
        offering_rules,
        offerings_by_timeslot,
    )

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        print("Solution found:")
        for (g_id, off_id), var in assign.items():
            if solver.Value(var) == 1:
                print(
                    f"Group {g_id} assigned to offering {off_id} "
                    f"(timeslot {offering_timeslot[off_id]}, activity {offering_activity[off_id]})"
                )
    else:
        print("No solution found.")


if __name__ == "__main__":
    main()

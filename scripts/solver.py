import sqlite3
from pathlib import Path
from collections import defaultdict
from ortools.sat.python import cp_model

DB_PATH = Path("data/camp.db")

def load_data(conn):
    cur = conn.cursor()
    cur.execute("SELECT group_id, size from group_table;" )
    groups = cur.fetchall() 
    group_ids = [g[0] for g in groups]
    group_by_size = {g[0]: g[1] for g in groups}


    cur.execute("SELECT timeslot_id from timeslot;")
    timeslot_ids = [r[0] for r in cur.fetchall()]

#COALESCE = offering capacity if offering capacity is not null, else default to activity capacity
    cur.execute("""SELECT 
                o.offering_id,
                o.timeslot_id,
                o.activity_id, 
                COALESCE (o.capacity_override, a.capacity) AS cap 
                FROM activity_offering o 
                JOIN activity a ON a.activity_id = o.activity_id;""")
    offerings = cur.fetchall()
    
    offering_timeslot = {}
    offering_activity = {}
    offering_capacity = {}

    offerings_by_timeslot = defaultdict(list)

    for off_id, ts_id, act_id, cap in offerings:
        offering_timeslot[off_id] = ts_id
        offering_activity[off_id] = act_id
        offering_capacity[off_id] = cap
        offerings_by_timeslot[ts_id].append(off_id)

    return (
        group_ids,
        group_by_size,
        timeslot_ids,
        offering_timeslot,
        offering_activity,
        offering_capacity,
        offerings_by_timeslot,
    )

def build_model(group_ids, group_by_size, timeslot_ids, offering_timeslot, offering_activity, offering_capacity, offerings_by_timeslot):
    model = cp_model.CpModel()

    assign = {}
    for ts_id in timeslot_ids:
        for off_id in offerings_by_timeslot[ts_id]:
            for g_id in group_ids:
                assign[g_id, off_id] = model.NewBoolVar(f"assign_g{g_id}_o{off_id}")

    # Each group is assigned to exactly one offering per timeslot
    for g_id in group_ids:
        for ts_id in timeslot_ids:
            model.Add(sum(assign[g_id, off_id] for off_id in offerings_by_timeslot[ts_id]) == 1)

    # Offering capacity constraint
    for off_id, cap in offering_capacity.items():
        model.Add(sum(assign[g_id, off_id] * group_by_size[g_id] for g_id in group_ids) <= cap)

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
            timeslot_ids,
            offering_timeslot,
            offering_activity,
            offering_capacity,
            offerings_by_timeslot,
        ) = load_data(conn)
    finally:
        conn.close()

    model, assign = build_model(
        group_ids,
        group_by_size,
        timeslot_ids,
        offering_timeslot,
        offering_activity,
        offering_capacity,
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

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

    cur.execute("SELECT group_id, activity_id, rank from group_activity_preference;")
    preferences = cur.fetchall()
    preference_score = defaultdict(dict)

    for g_id, act_id, rank in preferences:
        preference_score[g_id][act_id] = max(0, 4 - rank)

    return group_ids, group_by_size, timeslot_ids, offering_timeslot, offering_activity, offering_capacity, offerings_by_timeslot, preference_score

def build_model(group_ids, group_by_size, timeslot_ids, offering_timeslot, offering_activity, offering_capacity, offerings_by_timeslot, preference_score):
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

    offerings_by_activity = defaultdict(list)
    for off_id, act_id in offering_activity.items():
        offerings_by_activity[act_id].append(off_id)

    activity_ids = list(offerings_by_activity.keys())

    acitivity_completion = {}
    for g_id in group_ids:
        for act_id in activity_ids:
            acitivity_completion[g_id, act_id] = model.NewBoolVar(f"complete_g{g_id}_a{act_id}") # if the group completes the activity at least once during the week = 1
            offs = offerings_by_activity[act_id]
            model.Add(sum(assign[(g_id, off_id)] for off_id in offs) >= acitivity_completion[(g_id, act_id)]) # If completion is 1, then the group has to be assigned to at least one offering of that activity
            model.Add(sum(assign[(g_id, off_id)] for off_id in offs) <= len(offs) * acitivity_completion[(g_id, act_id)]) # If completion is 0, then the group cannot be assigned to any offering of that activity
   
    max_per_group = 3 * len(timeslot_ids)
    S = {}
    for g_id in group_ids:
        S[g_id] = model.NewIntVar(0, max_per_group, f"S_g{g_id}")

    terms = []
    for act_id in activity_ids:
        score = preference_score.get(g_id, {}).get(act_id, 0)
        if score:
            terms.append(score * acitivity_completion[(g_id, act_id)])
    

    return model, assign

def main():
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run scripts/init_db.py first.")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        data = load_data(conn)
    finally:
        conn.close()

    model, assign = build_model(*data)

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        print("Solution found:")
        for (g_id, off_id), var in assign.items():
            if solver.Value(var) == 1:
                print(f"Group {g_id} assigned to offering {off_id} (timeslot {data[3][off_id]}, activity {data[4][off_id]})")
    else:
        print("No solution found.")

if __name__ == "__main__":
    main()
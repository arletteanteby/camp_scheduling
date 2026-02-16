import sqlite3
from pathlib import Path
import random

DB_PATH = Path("data/camp.db")

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]

# 9 blocks/day (includes the short break as block 6)
TIMESLOTS = [
    (0, "09:30", "10:10"),
    (1, "10:15", "10:55"),
    (2, "11:00", "11:35"),
    (3, "11:40", "12:15"),
    (4, "12:20", "12:55"),
    (5, "13:00", "13:35"),
    (6, "13:40", "13:50"),
    (7, "13:55", "14:30"),
    (8, "14:35", "15:10"),
]


def seed_timeslots(cur: sqlite3.Cursor) -> None:
    cur.execute("DELETE FROM timeslot;")
    for day in DAYS:
        for block_index, start_time, end_time in TIMESLOTS:
            cur.execute(
                """
                INSERT INTO timeslot(day, block_index, start_time, end_time)
                VALUES (?, ?, ?, ?)
                """,
                (day, block_index, start_time, end_time),
            )

def seed_locations(cur: sqlite3.Cursor) -> None:
    cur.execute("DELETE FROM location;")
    locations = [
        ("Pool", "pool", 35),
        ("Main Gym", "gym", 50),
        ("Aux Gym", "gym", 35),
        ("Turf", "field", 55),
        ("Main Field", "field", 60),
        ("Back Dirt Field", "field", 40),
        ("Playground", "playground", 40),
        ("Playground (Concrete)", "playground", 30),
        ("Indoor Playground (Room 100)", "playground", 30),
        ("Art Building", "art", 30),
        ("Room 101", "classroom", 25),
        ("Room 102", "classroom", 25),
        ("GPA 201", "classroom", 25),
        ("GPA 202", "classroom", 25),
        ("Central Commons", "commons", 40),
        ("Panther Hall", "hall", 40),
        ("Court by Dining Hall", "court", 40),
        ("Parking Lot", "outdoor", 60),
        ("Grass by Pool", "outdoor", 60),
        ("Back of Playground", "outdoor", 60),
        ("Back of Turf", "outdoor", 60),
    ]

    for name, loc_type, cap in locations:
        cur.execute(
            "INSERT INTO location(name, loc_type, capacity) VALUES (?, ?, ?)",
            (name, loc_type, cap),
        )

def seed_activities(cur: sqlite3.Cursor) -> None:
    cur.execute("DELETE FROM activity;")

    # name, category, required_loc_type, capacity, gender_rule, (mon,tue,wed,thu,fri), earliest, latest
    activities = [
        ("Swim", "swim", "pool", 30, "both", (1, 1, 1, 1, 1), None, None),
        ("change/swim", "swim", "pool", 30, "both", (1, 1, 1, 1, 1), None, None),

        # boys-only leagues
        ("Basketball League", "sport", "gym", 45, "boys", (1, 1, 1, 1, 1), None, None),
        ("Football League", "sport", "field", 55, "boys", (1, 1, 1, 1, 1), None, None),

        # other sports both
        ("Basketball Drills", "sport", "gym", 35, "both", (1, 1, 1, 1, 1), None, None),
        ("Basketball (AUX)", "sport", "gym", 35, "both", (1, 1, 1, 1, 1), None, None),
        ("Soccer", "sport", "field", 50, "both", (1, 1, 1, 1, 1), None, None),
        ("Baseball", "sport", "field", 40, "both", (1, 1, 1, 1, 1), None, None),
        ("Tennis", "sport", "outdoor", 30, "both", (1, 1, 1, 1, 1), None, None),
        ("4 Square", "sport", "outdoor", 40, "both", (1, 1, 1, 1, 1), None, None),

        ("Rock Wall", "sport", "playground", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("Indoor Playground", "sport", "playground", 30, "both", (1, 1, 1, 1, 1), None, None),
        ("Playground", "sport", "playground", 40, "both", (1, 1, 1, 1, 1), None, None),

        ("Martial Arts", "sport", "gym", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("Kickboxing", "sport", "gym", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("Gymnastics", "sport", "gym", 25, "both", (1, 1, 1, 1, 1), None, None),

        # ALL arts = girls-only
        ("Arts & Crafts", "art", "art", 25, "girls", (1, 1, 1, 1, 1), None, None),
        ("Art (Canvas)", "art", "art", 25, "girls", (1, 1, 1, 1, 1), None, None),
        ("Art (Ceramics)", "art", "art", 20, "girls", (1, 1, 1, 1, 1), None, None),
        ("Fresh Arts 1", "art", "classroom", 25, "girls", (1, 1, 1, 1, 1), None, None),
        ("Fresh Arts 2", "art", "classroom", 25, "girls", (1, 1, 1, 1, 1), None, None),
        ("Fashion Design", "art", "classroom", 25, "girls", (1, 1, 1, 1, 1), None, None),

        # other indoor both
        ("ICES", "general", "classroom", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("RC Cars", "general", "classroom", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("RC Trucks", "general", "classroom", 25, "both", (1, 1, 1, 1, 1), None, None),
        ("Hit Central", "general", "commons", 40, "both", (1, 1, 1, 1, 1), None, None),

        ("EC 1 Sports", "sport", "field", 40, "both", (1, 1, 1, 1, 1), None, None),
        ("EC 2 Sports", "sport", "field", 40, "both", (1, 1, 1, 1, 1), None, None),

        ("Gardening", "general", "outdoor", 30, "both", (1, 1, 1, 1, 1), None, None),
        ("Surprise Event", "general", "outdoor", 60, "both", (1, 1, 1, 1, 1), None, None),
        ("Special Event", "general", "outdoor", 60, "both", (1, 1, 1, 1, 1), None, None),
        ("Lunch", "meal", "commons", 200, "both", (1, 1, 1, 1, 1), "12:20", "13:35"),
    ]

    for name, category, req_type, cap, gender_rule, days, earliest, latest in activities:
        allow_mon, allow_tue, allow_wed, allow_thu, allow_fri = days
        cur.execute(
            """
            INSERT INTO activity(
                name, category, duration_blocks, min_age, max_age, capacity, required_loc_type, gender_rule,
                allow_mon, allow_tue, allow_wed, allow_thu, allow_fri,
                earliest_start_time, latest_end_time
            )
            VALUES (?, ?, 1, NULL, NULL, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?)
            """,
            (
                name, category, cap, req_type, gender_rule,
                allow_mon, allow_tue, allow_wed, allow_thu, allow_fri,
                earliest, latest,
            ),
        )


def seed_groups(cur: sqlite3.Cursor) -> None:
    cur.execute("DELETE FROM group_table;")

    # name, age_band, size, gender_rule
    groups = [
        ("K2_G", "K", 14, "girls"),
        ("K3_G", "K", 16, "girls"),

        ("1A_G", "1", 19, "girls"),
        ("1A_B", "1", 17, "boys"),
        ("1B_B", "1", 18, "boys"),
        ("1C_B", "1", 15, "boys"),

        ("2A_G", "2", 14, "girls"),
        ("2B_G", "2", 16, "girls"),
        ("2B_B", "2", 12, "boys"),

        ("3B_G", "3", 13, "girls"),
        ("3C_G", "3", 15, "girls"),
        ("3C_B", "3", 19, "boys"),

        ("4B_G", "4", 18, "girls"),
        ("4C_G", "4", 12, "girls"),
        ("4C_B", "4", 12, "boys"),

        ("5A_G", "5", 19, "girls"),
        ("5B_B", "5", 18, "boys"),
        ("5E_B", "5", 13, "boys"),

        ("6A_G", "6", 19, "girls"),
        ("6A_B", "6", 19, "boys"),
        ("6B_B", "6", 17, "boys"),

        ("7A_B", "7", 15, "boys"),
        ("8A_G", "8", 19, "girls"),
        ("9A_B", "9", 19, "boys"),
    ]

    # Each grade has one recurring trip day for all of its groups.
    trip_day_by_age_band = {
        "K": "Mon",
        "1": "Tue",
        "2": "Wed",
        "3": "Thu",
        "4": "Fri",
        "5": "Mon",
        "6": "Tue",
        "7": "Wed",
        "8": "Thu",
        "9": "Fri",
    }

    for name, age_band, size, gender_rule in groups:
        trip_day = trip_day_by_age_band[age_band]
        cur.execute(
            """
            INSERT INTO group_table(name, age_band, size, gender_rule, trip_day, notes)
            VALUES (?, ?, ?, ?, ?, NULL)
            """,
            (name, age_band, size, gender_rule, trip_day),
        )

def seed_group_activity_constraints(cur: sqlite3.Cursor) -> None:
    cur.execute("DELETE FROM group_activity_constraint;")

    cur.execute("SELECT group_id, age_band, gender_rule FROM group_table;")
    groups = cur.fetchall()

    cur.execute("SELECT activity_id FROM activity WHERE name = 'Swim';")
    row = cur.fetchone()
    if row is None:
        raise ValueError("Missing Swim activity while seeding constraints.")
    swim_activity_id = row[0]

    def swim_min_for_age(age_band: str) -> int:
        if age_band == "K":
            return 4
        grade = int(age_band)
        if grade <= 2:
            return 4
        if grade <= 4:
            return 3
        return 2

    for group_id, age_band, gender_rule in groups:
        # Swim constraints by grade band: max is always 5.
        cur.execute(
            """
            INSERT INTO group_activity_constraint(
                group_id, constraint_scope, activity_id, activity_category,
                period, applies_day, min_count, max_count
            )
            VALUES (?, 'activity', ?, NULL, 'week', NULL, ?, 5)
            """,
            (group_id, swim_activity_id, swim_min_for_age(age_band)),
        )

        if gender_rule == "boys":
            # Boys: at least 3 sports each day.
            cur.execute(
                """
                INSERT INTO group_activity_constraint(
                    group_id, constraint_scope, activity_id, activity_category,
                    period, applies_day, min_count, max_count
                )
                VALUES (?, 'category', NULL, 'sport', 'day', 'ALL', 3, NULL)
                """,
                (group_id,),
            )

        if gender_rule == "girls":
            cur.execute(
                """
                INSERT INTO group_activity_constraint(
                    group_id, constraint_scope, activity_id, activity_category,
                    period, applies_day, min_count, max_count
                )
                VALUES (?, 'category', NULL, 'art', 'week', NULL, 3, NULL)
                """,
                (group_id,),
            )


def seed_offerings(cur: sqlite3.Cursor) -> None:
    """
    Offers: for every timeslot x location choose a compatible activity by loc_type.
    (Same as your old approach, just with the new activity/location universe.)
    """
    cur.execute("DELETE FROM activity_offering;")

    cur.execute("SELECT location_id, loc_type FROM location;")
    locations = cur.fetchall()

    cur.execute("SELECT activity_id, required_loc_type FROM activity;")
    activities = cur.fetchall()

    cur.execute("SELECT timeslot_id FROM timeslot;")
    timeslots = [r[0] for r in cur.fetchall()]

    act_by_type: dict[str, list[int]] = {}
    for act_id, t in activities:
        act_by_type.setdefault(t, []).append(act_id)

    rng = random.Random(42)

    for ts_id in timeslots:
        for loc_id, loc_type in locations:
            compatible = act_by_type.get(loc_type, [])
            if not compatible:
                continue
            act_id = rng.choice(compatible)
            cur.execute(
                """
                INSERT INTO activity_offering(activity_id, timeslot_id, location_id, capacity_override)
                VALUES (?, ?, ?, NULL)
                """,
                (act_id, ts_id, loc_id),
            )


# def seed_preferences(cur: sqlite3.Cursor) -> None:
#     cur.execute("DELETE FROM group_activity_preference;")

#     # If you haven't created group_activity_preference in schema yet, just comment this out.
#     cur.execute("SELECT group_id, gender_rule FROM group_table;")
#     groups = cur.fetchall()

#     cur.execute("SELECT activity_id, gender_rule FROM activity;")
#     activities = cur.fetchall()

#     act_ids_for_boys = [a_id for a_id, g in activities if g in ("boys", "both")]
#     act_ids_for_girls = [a_id for a_id, g in activities if g in ("girls", "both")]

#     rng = random.Random(99)
#     for g_id, g_gender in groups:
#         pool = act_ids_for_boys if g_gender == "boys" else act_ids_for_girls
#         k = 3 if len(pool) >= 3 else len(pool)
#         topk = rng.sample(pool, k=k)

#         for rank, act_id in enumerate(topk, start=1):
#             cur.execute(
#                 """
#                 INSERT INTO group_activity_preference(group_id, activity_id, rank)
#                 VALUES (?, ?, ?)
#                 """,
#                 (g_id, act_id, rank),
#             )

def main() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError("Database not found. Run scripts/init_db.py first.")

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        cur = conn.cursor()

        seed_timeslots(cur)
        seed_locations(cur)
        seed_activities(cur)
        seed_groups(cur)
        seed_group_activity_constraints(cur)
        seed_offerings(cur)
        #seed_preferences(cur)

        conn.commit()
        print("Seeded mock data (schedule-based, with trip days and group constraints).")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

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
        ("Pool 1", "pool", 35),
        ("Pool 2", "pool", 35),
        ("Pool 3", "pool", 35),
        ("Pool 4", "pool", 35),
        ("No Location", "none", 200),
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

    # name, category, required_loc_type, capacity, gender_rule, earliest, latest
    activities = [
        ("Swim", "swim", "pool", 30, "both", "10:15", None),
        ("change/snack", "swim", "none", 30, "both", None, "14:30"),

        # boys-only leagues
        ("Basketball League", "sport", "gym", 45, "boys", None, None),
        ("Football League", "sport", "field", 55, "boys", None, None),

        # other sports both
        ("Basketball Drills", "sport", "gym", 35, "both", None, None),
        ("Basketball (AUX)", "sport", "gym", 35, "both", None, None),
        ("Soccer", "sport", "field", 50, "both", None, None),
        ("Baseball", "sport", "field", 40, "both", None, None),
        ("Tennis", "sport", "outdoor", 30, "both", None, None),
        ("4 Square", "sport", "outdoor", 40, "both", None, None),

        ("Rock Wall", "sport", "playground", 25, "both", None, None),
        ("Indoor Playground", "sport", "playground", 30, "both", None, None),
        ("Playground", "sport", "playground", 40, "both", None, None),

        ("Martial Arts", "sport", "gym", 25, "both", None, None),
        ("Kickboxing", "sport", "gym", 25, "both", None, None),
        ("Gymnastics", "sport", "gym", 25, "both", None, None),

        # ALL arts = girls-only
        ("Arts & Crafts", "art", "art", 25, "girls", None, None),
        ("Art (Canvas)", "art", "art", 25, "girls", None, None),
        ("Art (Ceramics)", "art", "art", 20, "girls", None, None),
        ("Fresh Arts 1", "art", "classroom", 25, "girls", None, None),
        ("Fresh Arts 2", "art", "classroom", 25, "girls", None, None),
        ("Fashion Design", "art", "classroom", 25, "girls", None, None),

        # other indoor both
        ("ICES", "general", "classroom", 25, "both", "13:55", "15:10"),
        ("RC Cars", "general", "classroom", 25, "both", None, None),
        ("RC Trucks", "general", "classroom", 25, "both", None, None),
        ("Hit Central", "general", "commons", 40, "both", None, None),

        ("EC 1 Sports", "sport", "field", 40, "both", None, None),
        ("EC 2 Sports", "sport", "field", 40, "both", None, None),

        ("Trip", "general", "outdoor", 400, "both", None, None),
        ("Gardening", "general", "outdoor", 30, "both", None, None),
        ("Surprise Event", "general", "outdoor", 60, "both", None, None),
        ("Special Event", "general", "outdoor", 60, "both", None, None),
        ("Lunch", "meal", "commons", 200, "both", "12:20", "13:35"),
    ]

    for name, category, req_type, cap, gender_rule, earliest, latest in activities:
        cur.execute(
            """
            INSERT INTO activity(
                name, category, duration_blocks, min_age, max_age, capacity, required_loc_type, gender_rule,
                earliest_start_time, latest_end_time
            )
            VALUES (?, ?, 1, NULL, NULL, ?, ?, ?, ?, ?)
            """,
            (
                name, category, cap, req_type, gender_rule,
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

    cur.execute("SELECT group_id, age_band, gender_rule, trip_day FROM group_table;")
    groups = cur.fetchall()

    cur.execute("SELECT activity_id FROM activity WHERE name = 'Swim';")
    row = cur.fetchone()
    if row is None:
        raise ValueError("Missing Swim activity while seeding constraints.")
    swim_activity_id = row[0]

    cur.execute("SELECT activity_id FROM activity WHERE name = 'Lunch';")
    row = cur.fetchone()
    if row is None:
        raise ValueError("Missing Lunch activity while seeding constraints.")
    lunch_activity_id = row[0]

    cur.execute("SELECT activity_id FROM activity WHERE name = 'ICES';")
    row = cur.fetchone()
    if row is None:
        raise ValueError("Missing ICES activity while seeding constraints.")
    ices_activity_id = row[0]

    cur.execute("SELECT activity_id FROM activity WHERE name = 'Trip';")
    row = cur.fetchone()
    if row is None:
        raise ValueError("Missing Trip activity while seeding constraints.")
    trip_activity_id = row[0]

    def swim_min_for_age(age_band: str) -> int:
        if age_band == "K":
            return 4
        grade = int(age_band)
        if grade <= 2:
            return 4
        if grade <= 4:
            return 3
        return 2

    for group_id, age_band, gender_rule, trip_day in groups:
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

        # At most one Swim per day.
        cur.execute(
            """
            INSERT INTO group_activity_constraint(
                group_id, constraint_scope, activity_id, activity_category,
                period, applies_day, min_count, max_count
            )
            VALUES (?, 'activity', ?, NULL, 'day', 'ALL', NULL, 1)
            """,
            (group_id, swim_activity_id),
        )

        # Lunch is required on non-trip days only.
        for day in DAYS:
            min_lunch = 0 if day == trip_day else 1
            max_lunch = 0 if day == trip_day else 1
            cur.execute(
                """
                INSERT INTO group_activity_constraint(
                    group_id, constraint_scope, activity_id, activity_category,
                    period, applies_day, min_count, max_count
                )
                VALUES (?, 'activity', ?, NULL, 'day', ?, ?, ?)
                """,
                (group_id, lunch_activity_id, day, min_lunch, max_lunch),
            )

        # Require exactly one ICES block per day for every group.
        cur.execute(
            """
            INSERT INTO group_activity_constraint(
                group_id, constraint_scope, activity_id, activity_category,
                period, applies_day, min_count, max_count
            )
            VALUES (?, 'activity', ?, NULL, 'day', 'ALL', 1, 1)
            """,
            (group_id, ices_activity_id),
        )

        # On trip day: all non-ICES blocks are Trip; otherwise Trip is not allowed.
        for day in DAYS:
            min_trip = 8 if day == trip_day else 0
            max_trip = 8 if day == trip_day else 0
            cur.execute(
                """
                INSERT INTO group_activity_constraint(
                    group_id, constraint_scope, activity_id, activity_category,
                    period, applies_day, min_count, max_count
                )
                VALUES (?, 'activity', ?, NULL, 'day', ?, ?, ?)
                """,
                (group_id, trip_activity_id, day, min_trip, max_trip),
            )

        if gender_rule == "boys":
            # Boys: at least 3 sports on non-trip days, none required on trip day.
            for day in DAYS:
                min_sport = 0 if day == trip_day else 3
                cur.execute(
                    """
                    INSERT INTO group_activity_constraint(
                        group_id, constraint_scope, activity_id, activity_category,
                        period, applies_day, min_count, max_count
                    )
                    VALUES (?, 'category', NULL, 'sport', 'day', ?, ?, NULL)
                    """,
                    (group_id, day, min_sport),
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
    cur.execute("DELETE FROM activity_offering;")

    cur.execute("SELECT COALESCE(SUM(size), 0) FROM group_table;")
    total_group_size = int(cur.fetchone()[0])

    cur.execute("SELECT location_id, name, loc_type FROM location;")
    location_rows = cur.fetchall()
    locations = [
        {"location_id": row[0], "name": row[1], "loc_type": row[2]}
        for row in location_rows
    ]

    cur.execute("SELECT timeslot_id, day, block_index FROM timeslot;")
    timeslot_rows = cur.fetchall()
    timeslots = [
        {"timeslot_id": row[0], "day": row[1], "block_index": row[2]}
        for row in timeslot_rows
    ]

    cur.execute("SELECT activity_id, name, required_loc_type, capacity FROM activity;")
    activity_rows = cur.fetchall()
    activity_by_id = {
        row[0]: {
            "name": row[1],
            "required_loc_type": row[2],
            "capacity": row[3],
        }
        for row in activity_rows
    }
    activity_id_by_name = {meta["name"]: activity_id for activity_id, meta in activity_by_id.items()}

    act_by_type: dict[str, list[int]] = {}
    for activity_id, meta in activity_by_id.items():
        act_by_type.setdefault(meta["required_loc_type"], []).append(activity_id)

    location_id_by_name = {loc["name"]: loc["location_id"] for loc in locations}
    timeslot_id_by_day_block = {
        (ts["day"], ts["block_index"]): ts["timeslot_id"]
        for ts in timeslots
    }

    lunch_activity_id = activity_id_by_name.get("Lunch")
    if lunch_activity_id is None:
        raise ValueError("Missing Lunch activity while seeding offerings.")
    ices_activity_id = activity_id_by_name.get("ICES")
    if ices_activity_id is None:
        raise ValueError("Missing ICES activity while seeding offerings.")
    trip_activity_id = activity_id_by_name.get("Trip")
    if trip_activity_id is None:
        raise ValueError("Missing Trip activity while seeding offerings.")

    lunch_location_id = location_id_by_name.get("Central Commons")
    if lunch_location_id is None:
        raise ValueError("Missing Central Commons location while seeding offerings.")
    trip_location_id = location_id_by_name.get("Parking Lot")
    if trip_location_id is None:
        raise ValueError("Missing Parking Lot location while seeding offerings.")

    ices_location_names = ["Room 101", "Room 102", "GPA 201", "GPA 202"]
    ices_location_ids = []
    for location_name in ices_location_names:
        loc_id = location_id_by_name.get(location_name)
        if loc_id is None:
            raise ValueError(f"Missing {location_name} location while seeding offerings.")
        ices_location_ids.append(loc_id)

    lunch_blocks = [4, 5]
    ices_blocks = [7, 8]
    reserved_pairs: set[tuple[int, int]] = set()

    ices_capacity_override = max(
        activity_by_id[ices_activity_id]["capacity"],
        (total_group_size + len(ices_location_ids) - 1) // len(ices_location_ids),
    )

    def insert_reserved(
        activity_id: int,
        day: str,
        block_index: int,
        location_id: int,
        capacity_override: int | None = None,
    ) -> None:
        timeslot_id = timeslot_id_by_day_block.get((day, block_index))
        if timeslot_id is None:
            raise ValueError(f"Missing timeslot for {day} block {block_index}.")
        key = (timeslot_id, location_id)
        if key in reserved_pairs:
            raise ValueError(
                f"Duplicate reserved offering for timeslot_id={timeslot_id}, location_id={location_id}."
            )
        reserved_pairs.add(key)
        cur.execute(
            """
            INSERT INTO activity_offering(activity_id, timeslot_id, location_id, capacity_override)
            VALUES (?, ?, ?, ?)
            """,
            (activity_id, timeslot_id, location_id, capacity_override),
        )

    for day in DAYS:
        for block_index in range(8):
            insert_reserved(trip_activity_id, day, block_index, trip_location_id)
        for block_index in lunch_blocks:
            insert_reserved(lunch_activity_id, day, block_index, lunch_location_id)
        for block_index in ices_blocks:
            for location_id in ices_location_ids:
                insert_reserved(
                    ices_activity_id,
                    day,
                    block_index,
                    location_id,
                    capacity_override=ices_capacity_override,
                )

    lunch_daily_capacity = len(lunch_blocks) * activity_by_id[lunch_activity_id]["capacity"]
    if lunch_daily_capacity < total_group_size:
        raise ValueError(
            f"Lunch manual seed capacity too low: {lunch_daily_capacity} < {total_group_size}."
        )

    ices_daily_capacity = len(ices_blocks) * len(ices_location_ids) * ices_capacity_override
    if ices_daily_capacity < total_group_size:
        raise ValueError(
            f"ICES manual seed capacity too low: {ices_daily_capacity} < {total_group_size}."
        )

    rng = random.Random(42)

    excluded_from_random = {"Lunch", "ICES", "Trip"}

    for ts in timeslots:
        ts_id = ts["timeslot_id"]
        for loc in locations:
            loc_id = loc["location_id"]
            key = (ts_id, loc_id)
            if key in reserved_pairs:
                continue

            compatible = act_by_type.get(loc["loc_type"], [])
            if not compatible:
                continue
            filtered = [
                act_id for act_id in compatible
                if activity_by_id[act_id]["name"] not in excluded_from_random
            ]
            pool = filtered if filtered else compatible
            act_id = rng.choice(pool)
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

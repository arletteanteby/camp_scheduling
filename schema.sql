PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS group_activity_preference;
DROP TABLE IF EXISTS schedule_assignment;
DROP TABLE IF EXISTS activity_offering;
DROP TABLE IF EXISTS timeslot;
DROP TABLE IF EXISTS group_table;
DROP TABLE IF EXISTS activity;
DROP TABLE IF EXISTS location;

CREATE TABLE group_table (
  group_id     INTEGER PRIMARY KEY,
  name         TEXT NOT NULL UNIQUE,
  age_band     TEXT NOT NULL,
  size         INTEGER NOT NULL CHECK (size > 0),
  gender_rule  TEXT NOT NULL CHECK (gender_rule IN ('boys','girls')),
  notes        TEXT
);

CREATE TABLE activity (
  activity_id       INTEGER PRIMARY KEY,
  name              TEXT NOT NULL UNIQUE,
  duration_blocks   INTEGER NOT NULL DEFAULT 1 CHECK (duration_blocks > 0),
  min_age           INTEGER,
  max_age           INTEGER,
  capacity          INTEGER NOT NULL CHECK (capacity > 0),
  required_loc_type TEXT NOT NULL,
  gender_rule       TEXT NOT NULL CHECK (gender_rule IN ('boys','girls','both')),

  allow_mon INTEGER NOT NULL DEFAULT 1 CHECK (allow_mon IN (0,1)),
  allow_tue INTEGER NOT NULL DEFAULT 1 CHECK (allow_tue IN (0,1)),
  allow_wed INTEGER NOT NULL DEFAULT 1 CHECK (allow_wed IN (0,1)),
  allow_thu INTEGER NOT NULL DEFAULT 1 CHECK (allow_thu IN (0,1)),
  allow_fri INTEGER NOT NULL DEFAULT 1 CHECK (allow_fri IN (0,1)),

  earliest_start_time TEXT,
  latest_end_time     TEXT
);
CREATE TABLE location (
  location_id   INTEGER PRIMARY KEY,
  name          TEXT NOT NULL UNIQUE,
  loc_type      TEXT NOT NULL,
  capacity      INTEGER NOT NULL CHECK (capacity > 0),
  notes         TEXT
);

CREATE TABLE timeslot (
  timeslot_id   INTEGER PRIMARY KEY,
  day           TEXT NOT NULL,
  block_index   INTEGER NOT NULL CHECK (block_index >= 0),
  start_time    TEXT,
  end_time      TEXT,
  UNIQUE(day, block_index)
);

CREATE TABLE activity_offering (
  offering_id   INTEGER PRIMARY KEY,
  activity_id   INTEGER NOT NULL,
  timeslot_id   INTEGER NOT NULL,
  location_id   INTEGER NOT NULL,
  capacity_override INTEGER CHECK (capacity_override IS NULL OR capacity_override > 0),

  FOREIGN KEY(activity_id) REFERENCES activity(activity_id) ON DELETE CASCADE,
  FOREIGN KEY(timeslot_id) REFERENCES timeslot(timeslot_id) ON DELETE CASCADE,
  FOREIGN KEY(location_id) REFERENCES location(location_id) ON DELETE CASCADE,

  UNIQUE(timeslot_id, location_id)
);

CREATE TABLE schedule_assignment (
  assignment_id INTEGER PRIMARY KEY,
  group_id      INTEGER NOT NULL,
  offering_id   INTEGER NOT NULL,
  timeslot_id   INTEGER NOT NULL,

  FOREIGN KEY(group_id) REFERENCES group_table(group_id) ON DELETE CASCADE,
  FOREIGN KEY(offering_id) REFERENCES activity_offering(offering_id) ON DELETE CASCADE,
  FOREIGN KEY(timeslot_id) REFERENCES timeslot(timeslot_id) ON DELETE CASCADE,

  UNIQUE(group_id, timeslot_id)
);

CREATE TABLE group_activity_preference (
  preference_id INTEGER PRIMARY KEY,
  group_id      INTEGER NOT NULL,
  activity_id   INTEGER NOT NULL,
  rank          INTEGER NOT NULL CHECK (rank >= 1 AND rank <= 5),

  FOREIGN KEY(group_id) REFERENCES group_table(group_id) ON DELETE CASCADE,
  FOREIGN KEY(activity_id) REFERENCES activity(activity_id) ON DELETE CASCADE,

  UNIQUE(group_id, activity_id),
  UNIQUE(group_id, rank)
);

CREATE INDEX idx_offering_timeslot ON activity_offering(timeslot_id);
CREATE INDEX idx_offering_activity ON activity_offering(activity_id);
CREATE INDEX idx_assignment_group ON schedule_assignment(group_id);
CREATE INDEX idx_assignment_offering ON schedule_assignment(offering_id);
CREATE INDEX idx_pref_group ON group_activity_preference(group_id);
CREATE INDEX idx_pref_activity ON group_activity_preference(activity_id);

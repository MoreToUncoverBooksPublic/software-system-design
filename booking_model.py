"""Repeat the Chapter 6 booking example in local SQLite.

Club A and Club B book courts at two sites. Courts 4 and
5 are at site E. Court 9 is at site W. Start times count
minutes after midnight, so 540 is 09:00.
"""
import json
import sqlite3


SETUP = """
PRAGMA foreign_keys = ON;
CREATE TABLE club(id TEXT PRIMARY KEY, name TEXT);
CREATE TABLE court(id INTEGER PRIMARY KEY, site TEXT);
CREATE TABLE booking(id INTEGER PRIMARY KEY,
    club TEXT REFERENCES club,
    court INTEGER REFERENCES court, start INTEGER);
CREATE TABLE video(id TEXT PRIMARY KEY,
    booking INTEGER REFERENCES booking);
CREATE INDEX court_day ON booking(court, start);
CREATE TABLE claim(court INTEGER, start INTEGER,
    booking INTEGER REFERENCES booking,
    PRIMARY KEY(court, start));
INSERT INTO club VALUES('A','Club A'),('B','Club B');
INSERT INTO court VALUES(4,'E'),(5,'E'),(9,'W');
INSERT INTO booking VALUES
    (41,'A',4,540),(42,'B',4,570),(43,'A',5,600),
    (44,'A',4,720),(45,'B',9,550);
INSERT INTO claim SELECT court,start,id FROM booking;
INSERT INTO video VALUES('R1',41),('R2',41);
"""

MORNING = """SELECT id FROM booking
WHERE court=4 AND start>=540 AND start<720
ORDER BY start"""

CLUB_REPORT = """SELECT b.id, v.id FROM club c
JOIN booking b ON b.club=c.id
LEFT JOIN video v ON v.booking=b.id
WHERE c.id='A' ORDER BY b.id, v.id"""

SITE_KEYS = """SELECT c.site, b.start, b.id FROM booking b
JOIN court c ON c.id=b.court
ORDER BY c.site, b.start, b.id"""


def site_range(keys, low, high):
    return [i for site, start, i in keys
            if site == "E" and low <= start < high]


def main():
    db = sqlite3.connect(":memory:")
    db.executescript(SETUP)
    morning = [r[0] for r in db.execute(MORNING)]
    plan = [r[-1] for r in db.execute(
        "EXPLAIN QUERY PLAN " + MORNING)]
    report = list(db.execute(CLUB_REPORT))
    assert morning == [41, 42]
    assert report == [(41, "R1"), (41, "R2"),
                      (43, None), (44, None)]
    refused = None
    try:
        with db:  # one transaction for both rows
            db.execute(
                "INSERT INTO booking VALUES(46,'B',4,540)")
            db.execute(
                "INSERT INTO claim VALUES(4,540,46)")
    except sqlite3.IntegrityError as error:
        refused = str(error)
    left = db.execute("SELECT count(*) FROM booking "
                      "WHERE id=46").fetchone()[0]
    assert refused and left == 0
    keys = list(db.execute(SITE_KEYS))
    whole = site_range(keys, 540, 720)
    split = [site_range(keys, 540, 600),
             site_range(keys, 600, 720)]
    assert whole == split[0] + split[1] == [41, 42, 43]
    print(json.dumps({
        "sqlite": sqlite3.sqlite_version,
        "court_4_morning": morning, "plan": plan,
        "club_a_report": report,
        "booking_46": {"refused": refused,
                       "rows_left": left},
        "site_e_morning": whole,
        "split_at_10_00": split}, indent=2))
    db.close()


if __name__ == "__main__":
    main()

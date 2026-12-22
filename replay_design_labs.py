"""Replay the book's receipt boundary and indexed
calendar query using local SQLite.

Club A and Club B both ask for Court 4 at 9:00.
"""
import json
import math
import platform
import sqlite3
import statistics
import sys
import tempfile
import time
from pathlib import Path


def receipt_history(path, early_reply):
    writer = sqlite3.connect(path)
    other = sqlite3.connect(path)
    try:
        writer.execute(
            "CREATE TABLE claims(court INTEGER, slot "
            "INTEGER, ref TEXT, UNIQUE(court, slot))")
        writer.execute(
            "INSERT INTO claims VALUES (4, 900, 'B-041')")
        replies = []
        if early_reply:
            replies.append("Club B: confirmed B-052")
        writer.commit()
        replies.append("Club A: confirmed B-041")
        try:
            other.execute(
                "INSERT INTO claims VALUES (4, 900, "
                "'B-052')")
            other.commit()
            if not early_reply:
                replies.append("Club B: confirmed B-052")
        except sqlite3.IntegrityError:
            other.rollback()
            if not early_reply:
                replies.append("Club B: slot conflict")
        claims = [r[0] for r in writer.execute(
            "SELECT ref FROM claims")]
        return {"client_messages": replies,
            "committed": claims}
    finally:
        other.close()
        writer.close()


def calendar_reads(db, sql):
    plan = "; ".join(row[-1] for row in db.execute(
        "EXPLAIN QUERY PLAN " + sql, (4, 3000, 3016)))
    elapsed = []
    checksum = 0
    for i in range(320):
        lo = 2300 + (i * 17) % 3500
        start = time.perf_counter_ns()
        rows = list(db.execute(sql, (i % 12, lo, lo + 16)))
        duration = (time.perf_counter_ns() - start) / 1000
        if i >= 20:
            elapsed.append(duration)
            checksum += sum(r[0] for r in rows)
    ordered = sorted(elapsed)
    return {"plan": plan, "samples": len(ordered),
        "p50_us": round(statistics.median(ordered), 1),
            "p95_us": round(ordered[math.ceil(.95 * len(
                ordered)) - 1], 1),
            "p99_us": round(ordered[math.ceil(.99 * len(
                ordered)) - 1], 1), "checksum": checksum}


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        early = receipt_history(root / "early.sqlite", True)
        repaired = receipt_history(root / "repaired.sqlite",
            False)
    assert early["committed"] == repaired["committed"] == [
        "B-041"]
    assert (len([m for m in early[
        "client_messages"] if "confirmed" in m]) == 2)
    assert (len([m for m in repaired[
        "client_messages"] if "confirmed" in m]) == 1)
    db = sqlite3.connect(":memory:")
    try:
        db.execute(
            "CREATE TABLE slots(court INTEGER, start "
            "INTEGER)")
        db.executemany("INSERT INTO slots VALUES (?,?)", ((
            court, slot) for slot in range(
                8000) for court in range(12)))
        sql = (
            "SELECT start FROM slots WHERE court=? AND "
            "start>=? AND start<? ORDER BY start")
        before = calendar_reads(db, sql)
        db.execute(
            "CREATE INDEX slots_by_court_start ON "
            "slots(court,start)")
        after = calendar_reads(db, sql)
        assert before["checksum"] == after[
            "checksum"] and "INDEX" in after["plan"]
        print(json.dumps({"python": sys.version.split()[0],
            "sqlite": sqlite3.sqlite_version,
                          "os": platform.system(),
                            "before_receipt_repair": early,
                          "after_receipt_repair": repaired,
                            "before_index": before,
                          "after_index": after}, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()

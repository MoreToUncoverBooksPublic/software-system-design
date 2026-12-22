"""Test concurrent sign-outs on a disposable PostgreSQL 16+
database.

Set PG_DSN to a test database and install psycopg 3. Creates
and drops its own schema.

"""
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

def run_case(psycopg, dsn, admin, schema, level, guard,
    people):
    admin.execute(f"TRUNCATE {schema}.roster")
    admin.execute(
        f"INSERT INTO {schema}.roster SELECT n FROM " \
        f"generate_series(1,%s) n", (people,))
    gate = Barrier(people)
    def leave(operator):
        with psycopg.connect(dsn, autocommit=True) as conn:
            for attempt in range(12):
                try:
                    with conn.transaction():
                        conn.execute(
                            "SET TRANSACTION ISOLATION " \
                            "LEVEL " + level)
                        # Force the snapshots to overlap
                        # before taking the common lock.

                        count = conn.execute(
                            f"SELECT count(*) FROM " \
                            f"{schema}.roster").fetchone()[
                            0]
                        if attempt == 0:
                            gate.wait(timeout=15)
                        if guard == "lock":
                            conn.execute(
                            f"SELECT rev FROM " \
                            f"{schema}.shift FOR UPDATE")
                        elif guard == "write":
                            conn.execute(
                            f"UPDATE {schema}.shift SET " \
                            f"rev=rev+1")
                        if guard != "none":
                            count = conn.execute(
                            f"SELECT count(*) FROM " \
                            f"{schema}.roster").fetchone()[
                            0]
                        if count > 1:
                            conn.execute(
                            f"DELETE FROM {schema}.roster " \
                            f"WHERE id=%s", (operator,))
                    return
                except psycopg.errors.SerializationFailure:
                    continue
            raise RuntimeError(
                "serialization retry limit reached")
    with ThreadPoolExecutor(people) as pool:
        list(pool.map(leave, range(1, people+1)))
    return admin.execute(
        f"SELECT count(*) FROM {schema}.roster").fetchone()[
            0]

if __name__ == "__main__":
    import psycopg
    dsn = os.environ["PG_DSN"]
    schema = "sd_shift_" + uuid4().hex
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(f"CREATE SCHEMA {schema}")
        try:
            admin.execute(
                f"CREATE TABLE {schema}.shift(rev integer)")
            admin.execute(
                f"INSERT INTO {schema}.shift VALUES (0)")
            admin.execute(
                f"CREATE TABLE {schema}.roster(id integer " \
                f"PRIMARY KEY)")
            for people in (2, 3):
                for level, guard, expected in [
                    ("REPEATABLE READ", "none", 0), (
                        "REPEATABLE READ", "lock", 0),
                    ("READ COMMITTED", "lock", 1), (
                        "REPEATABLE READ", "write", 1),
                    ("SERIALIZABLE", "none", 1)
                ]:
                    remaining = run_case(psycopg, dsn,
                        admin, schema, level, guard, people)
                    print(people, level, guard, remaining)
                    assert remaining == expected
        finally:
            admin.execute(f"DROP SCHEMA {schema} CASCADE")

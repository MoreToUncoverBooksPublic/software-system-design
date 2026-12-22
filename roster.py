import sqlite3
print("SQLite", sqlite3.sqlite_version)
db = sqlite3.connect(":memory:")
db.execute(
    "CREATE TABLE roster(id INTEGER PRIMARY KEY, site " \
    "TEXT, starts INTEGER)")
db.executemany("INSERT INTO roster VALUES (?, 'east', ?)",
               [(61,9), (60,9), (52,8), (51,8), (40,7)])
base = "SELECT id FROM roster WHERE site='east' "
order = " ORDER BY starts DESC, id DESC LIMIT 2"
def ids(sql):
    return [r[0] for r in db.execute(sql)]
cursor = base + "AND (starts,id)<(9,60)" + order
print(ids(base + order))
db.execute("INSERT INTO roster VALUES (70,'east',10)")
print(ids(base + order + " OFFSET 2"))
print(ids(cursor))
db.execute("UPDATE roster SET starts=11 WHERE id=52")
print(ids(cursor))
db.execute("DELETE FROM roster")
db.executemany("INSERT INTO roster VALUES (?,?,?)",
    ((i,'east' if i%3 else 'west',i//4) for i in range(
        4096)))
q = base + "AND (starts,id)<(500,2000)" + order
for indexed in (False, True):
    if indexed:
        db.execute(
            "CREATE INDEX roster_page ON roster(site, " \
            "starts DESC, id DESC)")
    print(list(db.execute("EXPLAIN QUERY PLAN " + q)))
    count = [0]
    def step():
        count[0] += 1
        return 0
    db.set_progress_handler(step, 1)
    rows = ids(q)
    db.set_progress_handler(None, 0)
    print(rows, count[0])

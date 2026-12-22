# Software System Design companion

These five Python files accompany *Software System Design* by Jagan, published by More to Uncover. The running case in the book is a sports center that takes bookings for twelve badminton courts. The center and its people are invented. Four of the programs are also printed in the paperback. `booking_model.py` is only here. Download files individually from the repository or clone the repository to keep them together.

| File | Where in the book | What it does |
| --- | --- | --- |
| [booking_model.py](booking_model.py) | Chapter 6 and Appendix A | Repeats the Chapter 6 booking example: Court 4 in the morning, the report for Club A, the refused booking 46 and the range split at 10:00. |
| [replay_design_labs.py](replay_design_labs.py) | Chapters 8 and 10, Appendix A and runnable listings | Replays the two receipts for Court 4 at 9:00, before and after the repair. Then compares a calendar lookup without and with an index in SQLite. |
| [replay_room_retries.py](replay_room_retries.py) | Chapter 9, Appendix A and runnable listings | Sends the same load to three policies: keep expired work, discard it, and discard it with a retry budget. Prints the ten-second averages in Table 9.3. |
| [roster.py](roster.py) | Chapter 6 and Appendix A | Compares offset and cursor paging after rows change, then reports SQLite's progress callback counts for the two query plans. Here a roster is the center's list of bookings. |
| [replay_shift_isolation.py](replay_shift_isolation.py) | Chapter 8 and runnable listings | Tests first-aiders signing out at the same time, under different isolation levels and guards, on a disposable PostgreSQL database. Here an operator is one first-aider. |

Use Python 3.12 or later. The first four files need only the standard library.

```sh
python booking_model.py
python replay_design_labs.py
python replay_room_retries.py
python roster.py
```

For replay_shift_isolation.py, install psycopg 3 and set the environment variable PG_DSN to a disposable PostgreSQL 16 or later database, for example `dbname=sd_lab` after `createdb sd_lab`. The database account needs permission to create a schema. The script creates and drops its own randomly named schema.

```sh
python -m pip install "psycopg[binary]>=3,<4"
python replay_shift_isolation.py
```

The final number on each line is how many first-aiders remain on duty. For each starting roster, the first two cases should leave zero and the next three should leave one. The sign-out case follows the on-call example in Martin Kleppmann, *Designing Data-Intensive Applications*, first edition (2017), Chapter 7.

## Compare your output with the book

The book's SQLite and retry results come from Linux with CPython 3.13.18 and SQLite 3.55.0. The PostgreSQL test passed on versions 16.2 and 17.12. Calendar timings, query plans and callback counts depend on the computer and the SQLite version. The result checks use booking IDs, row counts and committed outcomes.

To check the exact retry script against the digest in Appendix A, save the raw GitHub file and calculate its SHA-256. The expected digest is c43292f2882908eadba6dbb13676a6cbd6fcfa5f33e53ba3619fc9583c1817b7. Retyping it or changing line endings changes the digest.

## License

The code in this repository is available under the [MIT License](LICENSE), copyright 2026 More to Uncover. The license does not cover the book *Software System Design*, its text, figures or cover, or the names and logos of the book, the series or More to Uncover.

import csv
import random
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from planner import first_gap, load, plan
from run import ROOT, init_db, java_result, save


class TestStudio(unittest.TestCase):
    def setUp(self):
        self.rooms, self.packs, self.orders = load(ROOT / "data")
        self.rows = plan(self.rooms, self.packs, self.orders)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        init_db(self.db, self.rooms, self.packs, self.orders)

    def test_control(self):
        with (ROOT / "tests/expected.csv").open() as stream:
            self.assertEqual(list(csv.reader(stream))[1:], [list(map(str, r)) for r in self.rows])

    def test_before_booking(self):
        self.assertEqual(first_gap([(600, 640)], 580, 20), 580)

    def test_between_bookings(self):
        self.assertEqual(first_gap([(570, 600), (630, 640)], 580, 30), 600)

    def test_short_gap(self):
        self.assertEqual(first_gap([(570, 600), (630, 640)], 580, 31), 640)

    def test_room_reset(self):
        self.assertEqual([r[1] for r in self.rows[2:4]], ["BUSY", "OK"])

    def test_rejection_does_not_book(self):
        self.assertEqual(self.rows[4][1], "LATE")
        self.assertEqual(self.rows[5][-1], 620)

    def test_printer_queue(self):
        self.assertEqual(self.rows[8][-3:], (715, 735, 738))

    def test_digital(self):
        self.assertEqual(self.rows[0][-3:], (590, "", 590))

    def test_closing(self):
        self.assertEqual(self.rows[14][-1], 1200)
        self.assertEqual(self.rows[15][1], "HOURS")

    def test_priority(self):
        pair = list(reversed(self.orders[:2]))
        self.assertEqual([r[1] for r in plan(self.rooms, self.packs, pair)], ["OK", "LATE"])

    def test_invalid_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            for file in (ROOT / "data").glob("*.csv"):
                shutil.copy(file, tmp)
            f = Path(tmp) / "orders.csv"
            f.write_text(f.read_text().replace("Z01,A", "Z01,X"))
            with self.assertRaises(ValueError):
                load(Path(tmp))

    def test_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO decision VALUES ('python','X','BUSY',NULL)")

    def test_deadline(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError, "deadline"):
            self.db.execute("INSERT INTO decision VALUES ('python','Z01','OK',601)")

    def test_overlap_trigger(self):
        save(self.db, "python", self.orders[:1], self.rows[:1])
        self.db.execute("INSERT INTO decision VALUES ('python','Z02','OK',625)")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "overlap"):
            self.db.execute("INSERT INTO operation VALUES ('python','Z02','edit',589,609)")

    def test_independent_query(self):
        save(self.db, "python", self.orders, self.rows)
        query = (ROOT / "sql/analysis.sql").read_text().strip().split(";")[-2]
        self.assertEqual(self.db.execute(query).fetchall(), [])

    @unittest.skipUnless(shutil.which("javac"), "JDK not installed")
    def test_java(self):
        rng = random.Random(42)
        orders = [dict(o, id=f"T{i}", start=rng.randint(540, 1169), due=1200)
                  for i, o in enumerate(self.orders * 6)]
        sample = self.rooms, self.packs, orders
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(plan(*sample), java_result(Path(tmp), *sample))

"""Запуск из корня проекта: python run.py"""
import argparse
import csv
import shutil
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from planner import FIELDS, load, plan

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"


def java_result(work, rooms, packs, orders):
    source, output = work / "jobs.csv", work / "java.csv"
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        for o in orders:
            r, p = rooms[o["room"]], packs[o["pack"]]
            writer.writerow([o["id"], o["room"], o["start"], p["shoot"], r["reset"],
                             p["edit"], o["frames"], o["copies"], o["due"]])
    javac = shutil.which("javac")
    if not javac:
        raise SystemExit("Install JDK 17+ or use --python-only")
    java = Path(javac).resolve().with_name("java.exe" if javac.endswith(".exe") else "java")
    subprocess.run([javac, "-encoding", "UTF-8", "-d", work, ROOT / "java/Main.java"], check=True)
    subprocess.run([java, "-cp", work, "Main", source, output], check=True)
    with output.open(encoding="utf-8") as stream:
        table = list(csv.reader(stream))
    if table[0] != FIELDS:
        raise ValueError("Java: неверная шапка CSV")
    return [tuple(int(v) if i >= 2 and v else v for i, v in enumerate(row))
            for row in table[1:]]


def init_db(db, rooms, packs, orders):
    db.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
    db.executemany("INSERT INTO room VALUES (:id,:name,:reset)", rooms.values())
    db.executemany("INSERT INTO package VALUES (:id,:name,:shoot,:edit)", packs.values())
    db.executemany("INSERT INTO orders VALUES (:id,:room,:pack,:start,:frames,:copies,:due)", orders)


def save(db, engine, orders, rows):
    for o, row in zip(orders, rows, strict=True):
        key, status, end, edit, done, printing, ready = row
        if key != o["id"]:
            raise ValueError("Нарушена очерёдность")
        db.execute("INSERT INTO decision VALUES (?,?,?,?)", (engine, key, status, ready or None))
        if status != "OK":
            continue
        slots = [("room-" + o["room"], o["start"], end), ("edit", edit, done)]
        if printing != "":
            slots.append(("print", printing, ready))
        db.executemany("INSERT INTO operation VALUES (?,?,?,?,?)",
                       [(engine, key, *slot) for slot in slots])


def run(data, python_only=False):
    inputs = load(data)
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD) as tmp:
        work = Path(tmp)
        rows = plan(*inputs)
        with (work / "python.csv").open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows([FIELDS, *rows])
        results = {"python": rows}
        if not python_only:
            results["java"] = java_result(work, *inputs)
            if results["java"] != rows:
                raise ValueError("Решения Python и Java различаются")
            print("Identical decisions:", len(rows))
        with closing(sqlite3.connect(work / "studio.db")) as db, db:
            init_db(db, *inputs)
            for engine, decisions in results.items():
                save(db, engine, inputs[2], decisions)
        for name in ["studio.db", *(k + ".csv" for k in results)]:
            (work / name).replace(BUILD / name)
        if python_only:
            (BUILD / "java.csv").unlink(missing_ok=True)
        print(dict(Counter(row[1] for row in rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data")
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    run(args.data, args.python_only)

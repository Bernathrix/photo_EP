"""Планирование одной смены. Все времена выражены в минутах от полуночи."""
import csv
from bisect import insort

OPEN, CLOSE = 540, 1200
FIELDS = "id,status,room_end,edit_start,edit_end,print_start,ready".split(",")


def read_rows(path, columns, numbers):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns.split(","):
            raise ValueError(f"{path}: неверная шапка CSV")
        rows = {}
        for row in reader:
            if None in row or not all(row.values()) or row["id"] in rows:
                raise ValueError(f"{path}:{reader.line_num}: пропуск или повтор кода")
            for key, value in row.items():
                if key == "name":
                    continue
                if key in numbers.split():
                    if not value.isascii() or not value.isdecimal() or int(value) > 1440:
                        raise ValueError(f"{path}:{reader.line_num}: неверное поле {key}")
                    row[key] = int(value)
                elif not value.isascii() or not value.isalnum():
                    raise ValueError(f"{path}:{reader.line_num}: неверный код")
            rows[row["id"]] = row
        if not rows:
            raise ValueError(f"{path}: нет записей")
        return rows


def load(folder):
    rooms = read_rows(folder / "rooms.csv", "id,name,reset", "reset")
    packs = read_rows(folder / "packages.csv", "id,name,shoot,edit", "shoot edit")
    orders = read_rows(folder / "orders.csv", "id,room,pack,start,frames,copies,due",
                       "start frames copies due")
    if any(not p["shoot"] or not p["edit"] for p in packs.values()):
        raise ValueError("Нулевая длительность")
    for o in orders.values():
        if (o["room"] not in rooms or o["pack"] not in packs or not o["frames"]
                or not o["start"] < o["due"] <= CLOSE):
            raise ValueError(f"Некорректный заказ {o['id']}")
    return rooms, packs, list(orders.values())


def first_gap(slots, start, duration):
    for left, right in slots:
        if start + duration <= left:
            break
        start = max(start, right)
    return start


def schedule(order, room, pack, hall, edits, prints):
    start = order["start"]
    shot = start + pack["shoot"]
    end = shot + room["reset"]
    if start < OPEN or end > CLOSE:
        return ("HOURS",) + ("",) * 5
    if first_gap(hall, start, end - start) != start:
        return ("BUSY",) + ("",) * 5
    minutes = pack["edit"] * order["frames"]
    edit = first_gap(edits, shot, minutes)
    done = edit + minutes
    length = 3 * order["copies"]
    printing = first_gap(prints, done, length) if length else ""
    ready = printing + length if length else done
    if ready > order["due"]:
        return ("LATE",) + ("",) * 5
    # До проверки срока календари остаются неизменными.
    insort(hall, (start, end))
    insort(edits, (edit, done))
    if length:
        insort(prints, (printing, ready))
    return "OK", end, edit, done, printing, ready


def plan(rooms, packs, orders):
    halls = {key: [] for key in rooms}
    edits, prints, rows = [], [], []
    for order in orders:
        room = order["room"]
        answer = schedule(order, rooms[room], packs[order["pack"]],
                          halls[room], edits, prints)
        rows.append((order["id"], *answer))
    return rows

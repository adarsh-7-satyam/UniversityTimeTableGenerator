"""
Reads a filled Room_Data_Template.xlsx and produces rooms.json, then checks
every venue code already used in offerings_2026-27-odd.json against it —
flagging any venue the room sheet doesn't cover (capacity still unknown,
so the CSP-SAT engine can't check room-capacity-vs-section-size for it yet).

Usage: python3 apply_rooms.py path/to/filled_rooms.xlsx
"""
import json
import re
import sys
import openpyxl

OFFERINGS = "/mnt/user-data/outputs/offerings_2026-27-odd.json"
ROOMS_OUT = "/mnt/user-data/outputs/rooms.json"

def collect_venue_codes(offerings):
    codes = set()
    for off in offerings.values():
        for slot_kind in ("lecture", "tutorial", "lab"):
            v = off["venue"].get(slot_kind)
            if not v:
                continue
            entries = v.get("batches", [v]) if isinstance(v, dict) else []
            for e in entries:
                venue = e.get("venue")
                if venue:
                    # one venue cell can be a list like "ED-1 208/209"
                    for part in re.split(r"[,/]", venue):
                        part = part.strip()
                        if part:
                            codes.add(part)
    return codes

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 apply_rooms.py <filled_rooms.xlsx>")
        sys.exit(1)

    wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
    ws = wb["Rooms"]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    col = {name: i for i, name in enumerate(header) if name}

    rooms = {}
    for r in rows[1:]:
        code = r[0]
        if not code:
            continue
        code = str(code).strip()
        rooms[code] = {
            "building": r[1],
            "capacity": r[2],
            "room_type": r[3],
        }

    json.dump(rooms, open(ROOMS_OUT, "w"), indent=2, default=str)

    offerings = json.load(open(OFFERINGS))
    used_codes = collect_venue_codes(offerings)
    known = set(rooms.keys())
    missing = sorted(used_codes - known)

    print("=" * 60)
    print(f"Saved {len(rooms)} room(s) to rooms.json")
    print("=" * 60)
    if missing:
        print(f"\n{len(missing)} venue code(s) appear in the timetable but aren't in your room sheet yet:")
        for m in missing:
            print(f"   - {m}")
        print("\nThese rooms will be treated as 'capacity unknown' until added.")
    else:
        print("\nEvery venue already used in the timetable is covered. Nothing missing.")

if __name__ == "__main__":
    main()

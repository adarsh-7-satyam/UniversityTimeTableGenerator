"""
Rooms, as given directly by Utkarsh (2026-12-05). Hardcoded here since the
whole list was small enough to paste rather than upload.

Builds rooms.json with alias expansion: a slash-joined code like
"ED-1 203/204" is really one bookable space referred to by either half in
the timetable data, so both "ED-1 203" and "ED-1 204" are stored as aliases
pointing at the same room record. Same idea for "L-209 (LH300)" -> alias
"LH300" and the no-space form "L-209".
"""
import json
import re

ROOMS = [
    ("L-101", 150), ("L-102", 150), ("L-103", 120), ("L-104", 120),
    ("L-105", 150), ("L-106", 150), ("L-201", 150), ("L-202", 150),
    ("L-203", 120), ("L-204", 120), ("L-205", 150), ("L-206", 150),
    ("ED-1 203/204", 150), ("ED-2 210/211", 150), ("ED-1 212/213", 120),
    ("ED-2 212/213", 120), ("ED-1 201/202", 120), ("L-207", 120),
    ("L-208", 120), ("L-209 (LH300)", 310), ("SD-1 110/111", 120),
    ("SD-1 208/209", 120), ("SD-1 212/213", 120), ("SD-2 202/203", 120),
    ("SD-2 206/207", 120), ("ED-1 207/208", 120), ("ED-2 201/202", 120),
    ("ED-2 206/207", 120),
]

OUT = "/mnt/user-data/outputs/rooms.json"

def split_slash_aliases(code):
    """'ED-1 203/204' -> ['ED-1 203', 'ED-1 204']"""
    if "/" not in code:
        return [code]
    first, second = code.split("/", 1)
    first = first.strip()
    second = second.strip()
    m = re.match(r"^(.*?)(\d+)$", first)
    if m:
        prefix = m.group(1)
        return [first, f"{prefix}{second}"]
    return [first, second]

def extract_paren_alias(code):
    """'L-209 (LH300)' -> ('L-209', 'LH300')"""
    m = re.match(r"^(.*?)\s*\((.*?)\)\s*$", code)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None, None

def normalize(s):
    """Strip ALL non-alphanumeric chars so 'L-101', 'L 101' and 'L101' match.
    Must stay identical to the normalize() in check_capacity.py."""
    return re.sub(r"[^A-Za-z0-9]", "", s).upper()

def main():
    rooms = {}
    for code, size in ROOMS:
        aliases = set()
        aliases.add(code)

        base, paren = extract_paren_alias(code)
        if base:
            aliases.add(base)
            aliases.add(paren)
            code_for_slash = base
        else:
            code_for_slash = code

        for a in split_slash_aliases(code_for_slash):
            aliases.add(a)

        rooms[code] = {
            "capacity": size,
            "aliases": sorted(aliases),
            "normalized_aliases": sorted({normalize(a) for a in aliases}),
        }

    json.dump(rooms, open(OUT, "w"), indent=2)
    print(f"Wrote {len(rooms)} rooms to {OUT}")

if __name__ == "__main__":
    main()

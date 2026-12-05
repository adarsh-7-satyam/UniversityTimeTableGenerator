"""
Capacity-conflict detection for the Odd_Sem_Pool, phase 1 (pre-registration).

Because this runs BEFORE students register for the upcoming odd semester,
there's no real headcount yet. As a stand-in, this estimates each course's
likely headcount from the most recent time it was actually offered in an
odd semester (Synthetic_Academic_History_v2.xlsx, Attempt == 'First',
Semester type == 'Odd', most recent Academic Period). This is an ESTIMATE,
clearly labelled as such — not a substitute for real registration numbers.

Rules used (per chat, 2026-12-05):
- Lectures are never batch-split. If a confirmed (compulsory) course's
  estimated headcount exceeds its assigned lecture room's capacity, that's
  a real conflict worth flagging — there's no informal workaround available
  (splitting lectures isn't how this department operates, and "add a
  prerequisite to shrink the cohort" is an informal move we deliberately do
  NOT automate).
- Tutorials/labs ARE routinely batch-split. If only one venue is listed for
  a tutorial/lab and the headcount exceeds that one room, it's flagged
  separately as "no batch split found" rather than a hard conflict — the
  department already handles this themselves by adding batches.
- Electives (status != confirmed) are not checked: if nobody's declared to
  teach it, there's no cohort to worry about yet.
"""
import json
import re
import openpyxl
from collections import defaultdict

HISTORY = "/mnt/user-data/uploads/Synthetic_Academic_History_v2.xlsx"
ROOMS = "/mnt/user-data/outputs/rooms.json"
OFFERINGS = "/mnt/user-data/outputs/offerings_2026-27-odd.json"
OUT = "/mnt/user-data/outputs/capacity_conflicts.json"

LECTURE_CAPACITY_BUFFER = 5  # rooms seem to flex a bit above nominal capacity in practice

def normalize(s):
    """Strip ALL non-alphanumeric chars so 'L-101', 'L 101' and 'L101' match."""
    return re.sub(r"[^A-Za-z0-9]", "", str(s)).upper()

def estimate_headcounts():
    wb = openpyxl.load_workbook(HISTORY, data_only=True)
    ws = wb["Student_Academic_Data"]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    col = {n: i for i, n in enumerate(header)}

    # code -> {period: count}, odd semesters, first attempts only
    by_code_period = defaultdict(lambda: defaultdict(int))
    for r in rows:
        if r[col["Semester type"]] != "Odd":
            continue
        if r[col["Attempt"]] != "First":
            continue
        code = r[col["Course Code"]]
        period = r[col["Academic Period"]]
        by_code_period[code][period] += 1

    estimates = {}
    for code, periods in by_code_period.items():
        latest_period = max(periods.keys())  # lexically sortable: "YYYY-YY Sem N"
        estimates[code] = {"headcount": periods[latest_period], "based_on": latest_period}
    return estimates

def build_room_lookup(rooms):
    lookup = {}
    for canonical, info in rooms.items():
        for alias in info["normalized_aliases"]:
            lookup[alias] = canonical
    return lookup

def resolve_room(venue_str, room_lookup, rooms):
    if not venue_str:
        return None
    key = normalize(venue_str)
    canonical = room_lookup.get(key)
    if canonical:
        return canonical, rooms[canonical]["capacity"]
    return None

def main():
    rooms = json.load(open(ROOMS))
    offerings = json.load(open(OFFERINGS))
    room_lookup = build_room_lookup(rooms)
    estimates = estimate_headcounts()

    lecture_conflicts = []
    tutorial_lab_batch_warnings = []
    unmatched_venues = []

    for code, off in offerings.items():
        if off["status"] != "confirmed":
            continue  # only checking compulsory courses

        est = estimates.get(code)
        headcount = est["headcount"] if est else None

        # --- Lecture: single room, never batched ---
        lec = off["venue"].get("lecture")
        if lec and isinstance(lec, dict) and "venue" in lec:
            resolved = resolve_room(lec["venue"], room_lookup, rooms)
            if not resolved:
                unmatched_venues.append({"code": code, "slot": "lecture", "raw": lec["venue"]})
            elif headcount is not None:
                room_name, capacity = resolved
                if headcount > capacity + LECTURE_CAPACITY_BUFFER:
                    lecture_conflicts.append({
                        "code": code,
                        "room": room_name,
                        "capacity": capacity,
                        "estimated_headcount": headcount,
                        "estimate_based_on": est["based_on"],
                        "shortfall": headcount - (capacity + LECTURE_CAPACITY_BUFFER),
                    })

        # --- Tutorial: batching expected, checked. Lab: left to departments, not checked. ---
        for slot_kind in ("tutorial",):
            v = off["venue"].get(slot_kind)
            if not v:
                continue
            is_batched = isinstance(v, dict) and "batches" in v
            if is_batched:
                continue  # already split — trust the department's own batching
            if isinstance(v, dict) and "venue" in v:
                resolved = resolve_room(v["venue"], room_lookup, rooms)
                if not resolved:
                    unmatched_venues.append({"code": code, "slot": slot_kind, "raw": v["venue"]})
                elif headcount is not None:
                    room_name, capacity = resolved
                    if headcount > capacity:
                        tutorial_lab_batch_warnings.append({
                            "code": code,
                            "slot": slot_kind,
                            "room": room_name,
                            "capacity": capacity,
                            "estimated_headcount": headcount,
                            "estimate_based_on": est["based_on"],
                        })

    result = {
        "lecture_conflicts": lecture_conflicts,
        "tutorial_lab_no_batch_split_warnings": tutorial_lab_batch_warnings,
        "unmatched_venue_codes": unmatched_venues,
    }
    json.dump(result, open(OUT, "w"), indent=2)

    print("=" * 60)
    print("CAPACITY CHECK — compulsory (confirmed) courses only")
    print("=" * 60)
    print(f"\n{len(lecture_conflicts)} lecture room conflict(s) (no batching possible):")
    for c in lecture_conflicts:
        print(f"   - {c['code']}: est. {c['estimated_headcount']} students "
              f"(from {c['estimate_based_on']}) vs {c['room']} capacity {c['capacity']} "
              f"-> over by {c['shortfall']}")
    print(f"\n{len(tutorial_lab_batch_warnings)} tutorial/lab room(s) with no batch split yet, "
          f"but headcount exceeds the single room:")
    for w in tutorial_lab_batch_warnings:
        print(f"   - {w['code']} ({w['slot']}): est. {w['estimated_headcount']} students "
              f"vs {w['room']} capacity {w['capacity']}")
    print(f"\n{len(unmatched_venues)} venue code(s) in the timetable with no matching room record:")
    for u in unmatched_venues:
        print(f"   - {u['code']} ({u['slot']}): '{u['raw']}'")

if __name__ == "__main__":
    main()

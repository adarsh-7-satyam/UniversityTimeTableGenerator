"""
Build the normalized JSON backend from the Odd_Sem_Pool sheet.

Design (per chat with Utkarsh, 2026-12-05):
- courses.json      : static curriculum truth, one entry per course code.
- offerings_<period>.json : per-semester instantiation — status/instructor/venue.
    Rule: IC/PL/PC/NC/TC categories ALWAYS run ("confirmed"), regardless of
    whether an instructor is listed yet (compulsory courses are never uncertain).
    PE/LA (elective-style) categories run ONLY if an instructor has been
    declared for them ("declared"); otherwise "not_offered" (pending faculty
    submission for this semester).
- Both files are plain JSON: trivial, unambiguous parsing for the CSP-SAT
  engine, and reliable str_replace/edit targets for an agentic AI editor
  (no indentation-sensitivity like YAML).
"""
import json
import re
import openpyxl
from collections import OrderedDict

SRC = "/mnt/user-data/uploads/Course_Pool_Odd_2026-27_and_Even_Registration_2026-27.xlsx"
OUT_DIR = "/mnt/user-data/outputs"

ALWAYS_RUNS_CATEGORIES = {"IC", "PC", "PL", "NC", "NCN", "TC"}

def split_multi(value):
    """Split compound cell values like 'BTech/MSC' or '3/1' into a list.
    Returns [] for None/NA."""
    if value is None:
        return []
    s = str(value).strip()
    if s.upper() in ("NA", ""):
        return []
    parts = re.split(r"\s*/\s*", s)
    return [p.strip() for p in parts if p.strip()]

def parse_ltp(ltp_str):
    if not ltp_str or "X" in str(ltp_str).upper():
        return None
    try:
        l, t, p = [float(x) for x in str(ltp_str).split("-")]
        return {"l": l, "t": t, "p": p}
    except Exception:
        return None

def parse_credits(val):
    # Some cells are ranges like "1 to 4" or "12 to 15" -> keep as string note,
    # but try to get a numeric value too.
    if val is None:
        return {"value": None, "raw": None}
    if isinstance(val, (int, float)):
        return {"value": val, "raw": val}
    s = str(val).strip()
    m = re.match(r"^(\d+(\.\d+)?)\s*to\s*(\d+(\.\d+)?)$", s, re.IGNORECASE)
    if m:
        return {"value": None, "raw": s, "range": [float(m.group(1)), float(m.group(3))]}
    try:
        return {"value": float(s), "raw": s}
    except ValueError:
        return {"value": None, "raw": s}

def parse_venue(cell):
    """'D/L-103' -> {'slot_code': 'D', 'venue': 'L-103'}.
    Some cells hold multiple batch venues separated by commas; kept as a list."""
    if cell is None:
        return None
    s = str(cell).strip()
    if s.upper() in ("NA", "TBA", ""):
        return {"status": s.upper() if s else "EMPTY"}
    entries = [e.strip() for e in s.split(",") if e.strip()]
    parsed = []
    for e in entries:
        if "/" in e:
            code, venue = e.split("/", 1)
            parsed.append({"slot_code": code.strip(), "venue": venue.strip()})
        else:
            parsed.append({"raw": e})
    return parsed[0] if len(parsed) == 1 else {"batches": parsed}

def derive_code_fields(code):
    """PP(2) + N(1) + L(1) + UU(2) = 6 chars, e.g. CSL252, MEL313.
    UGxxx (interdisciplinary) and any non-conforming code is flagged, not guessed."""
    if not code or len(code) != 6 or not code[4:6].isdigit():
        return {"valid_format": False}
    return {
        "valid_format": True,
        "discipline_prefix": code[0:2],
        "nature": code[2],
        "level_digit": code[3],
    }

def main():
    wb = openpyxl.load_workbook(SRC, data_only=True)
    ws = wb["Odd_Sem_Pool"]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    col = {name: i for i, name in enumerate(header)}

    courses = OrderedDict()
    offerings = OrderedDict()
    flagged_for_review = []

    for r in rows[1:]:
        code = r[col["Course code"]]
        if not code:
            continue
        code = str(code).strip()

        categories = split_multi(r[col["Course category"]])
        programs = split_multi(r[col["Program"]])
        # normalize casing variants seen in source (Btech, MSC, BTech)
        norm_programs = []
        for p in programs:
            pu = p.upper()
            if pu == "BTECH":
                norm_programs.append("BTech")
            elif pu in ("MSC",):
                norm_programs.append("MSc")
            else:
                norm_programs.append(p)

        semesters = split_multi(r[col["Semester"]])

        ltp_parsed = parse_ltp(r[col["L-T-P"]])
        credits_parsed = parse_credits(r[col["Credits"]])

        course_entry = {
            "name": r[col["Course Name"]],
            "ltp": ltp_parsed,
            "credits": credits_parsed,
            "discipline": r[col["Discipline"]],
            "programs": norm_programs,
            "semesters": semesters,
            "categories": categories,
            "code_fields": derive_code_fields(code),
            "placeholder_pending_approval": bool(r[col["Placeholder code (pending approval)"]]),
            "semester_source": r[col["Semester source"]],
        }
        courses[code] = course_entry

        instructor = r[col["Instructor"]]
        has_instructor = instructor is not None and str(instructor).strip() not in ("", "NA")

        always_runs = any(c in ALWAYS_RUNS_CATEGORIES for c in categories)
        if not categories:
            status = "needs_review"  # category missing entirely — don't guess
            flagged_for_review.append({"code": code, "reason": "no category assigned"})
        elif always_runs:
            status = "confirmed"
        else:
            status = "declared" if has_instructor else "not_offered"

        offerings[code] = {
            "status": status,
            "instructor": instructor if has_instructor else None,
            "venue": {
                "lecture": parse_venue(r[col["Lecture Slot / Venue"]]),
                "tutorial": parse_venue(r[col["Tutorial Slot / Venue"]]),
                "lab": parse_venue(r[col["Lab Slot / Venue"]]),
            },
        }

    with open(f"{OUT_DIR}/courses.json", "w") as f:
        json.dump(courses, f, indent=2, default=str)
    with open(f"{OUT_DIR}/offerings_2026-27-odd.json", "w") as f:
        json.dump(offerings, f, indent=2, default=str)
    with open(f"{OUT_DIR}/review_flags.json", "w") as f:
        json.dump(flagged_for_review, f, indent=2)

    # summary
    status_counts = {}
    for v in offerings.values():
        status_counts[v["status"]] = status_counts.get(v["status"], 0) + 1
    print("Courses:", len(courses))
    print("Offering status breakdown:", status_counts)
    print("Flagged for review:", len(flagged_for_review))

if __name__ == "__main__":
    main()

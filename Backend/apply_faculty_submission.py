"""
Takes a filled-in copy of Faculty_Offering_Submission_Template.xlsx and
updates offerings_2026-27-odd.json to match.

Usage:
    python3 apply_faculty_submission.py path/to/filled_sheet.xlsx

This is the ONLY script a non-technical person needs to run. It prints a
plain-English summary of what changed and never touches a compulsory course.
"""
import json
import sys
import openpyxl

OFFERINGS = "/mnt/user-data/outputs/offerings_2026-27-odd.json"

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 apply_faculty_submission.py <filled_sheet.xlsx>")
        sys.exit(1)

    submission_path = sys.argv[1]
    offerings = json.load(open(OFFERINGS))

    wb = openpyxl.load_workbook(submission_path, data_only=True)
    ws = wb["Offer Your Course"]
    rows = list(ws.iter_rows(values_only=True))
    header = rows[0]
    col = {name: i for i, name in enumerate(header)}

    newly_running = []
    now_not_running = []
    unchanged = []
    problems = []

    for r in rows[1:]:
        code = r[col["Course Code"]]
        if not code:
            continue
        yes_no = str(r[col["Are you offering this?"]] or "").strip().lower()
        instructor = r[col["Instructor Name"]]
        instructor = str(instructor).strip() if instructor else ""

        if code not in offerings:
            problems.append(f"'{code}' isn't a recognised course code — skipped.")
            continue
        if offerings[code]["status"] == "confirmed":
            continue  # compulsory, never editable via this sheet

        old_status = offerings[code]["status"]

        if yes_no == "yes":
            if not instructor:
                problems.append(f"'{code}' is marked Yes but has no instructor name — left as-is.")
                continue
            new_status = "declared"
            offerings[code]["instructor"] = instructor
        elif yes_no == "no":
            new_status = "not_offered"
            offerings[code]["instructor"] = None
        else:
            problems.append(f"'{code}' has an unrecognised answer ('{r[col['Are you offering this?']]}') — left as-is.")
            continue

        if new_status != old_status:
            if new_status == "declared":
                newly_running.append((code, instructor))
            else:
                now_not_running.append(code)
        else:
            unchanged.append(code)

        offerings[code]["status"] = new_status

    json.dump(offerings, open(OFFERINGS, "w"), indent=2, default=str)

    print("=" * 60)
    print("DONE — here's what changed:")
    print("=" * 60)
    if newly_running:
        print(f"\n{len(newly_running)} course(s) will now run:")
        for code, instr in newly_running:
            print(f"   - {code}  (taught by {instr})")
    if now_not_running:
        print(f"\n{len(now_not_running)} course(s) will NOT run this semester:")
        for code in now_not_running:
            print(f"   - {code}")
    if problems:
        print(f"\n{len(problems)} row(s) need a second look:")
        for p in problems:
            print(f"   ! {p}")
    if not newly_running and not now_not_running and not problems:
        print("\nNo changes — everything matched what was already on file.")
    print(f"\n{len(unchanged)} course(s) were already set correctly and needed no change.")

if __name__ == "__main__":
    main()

"""
Generates a plain Excel file that a non-technical staff member (or faculty
coordinator) can fill in to declare which elective courses are running this
semester. No JSON, no code — just a spreadsheet with a Yes/No column.

Only elective-type courses (PE / LA) are listed: compulsory courses are never
editable here because they always run regardless of instructor.
"""
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

COURSES = "/mnt/user-data/outputs/courses.json"
OFFERINGS = "/mnt/user-data/outputs/offerings_2026-27-odd.json"
OUT = "/mnt/user-data/outputs/Faculty_Offering_Submission_Template.xlsx"

def main():
    courses = json.load(open(COURSES))
    offerings = json.load(open(OFFERINGS))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Offer Your Course"

    headers = ["Course Code", "Course Name", "Category", "Are you offering this?",
               "Instructor Name", "Expected number of students (optional)"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5597")
        cell.alignment = Alignment(wrap_text=True, vertical="center")

    row_i = 2
    for code, off in offerings.items():
        if off["status"] in ("confirmed", "needs_review"):
            continue  # compulsory (always runs) or category unresolved (admin must fix first, not faculty)
        c = courses[code]
        current_yes_no = "Yes" if off["status"] == "declared" else "No"
        ws.append([
            code,
            c["name"],
            ", ".join(c["categories"]),
            current_yes_no,
            off["instructor"] or "",
            "",
        ])
        row_i += 1

    # Dropdown for the Yes/No column
    dv = DataValidation(type="list", formula1='"Yes,No"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"D2:D{row_i-1}")

    # lock the reference columns so people don't accidentally edit codes/names
    for col in ["A", "B", "C"]:
        for cell in ws[col]:
            cell.protection = openpyxl.styles.Protection(locked=True)

    widths = {"A": 14, "B": 42, "C": 10, "D": 18, "E": 28, "F": 24}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    # Instructions sheet
    ws2 = wb.create_sheet("How to fill this in")
    instructions = [
        "How to use this sheet",
        "",
        "1. Each row is an elective course that could run this semester.",
        "2. In the 'Are you offering this?' column, pick Yes or No from the dropdown.",
        "3. If Yes, write the instructor's name in 'Instructor Name'.",
        "4. 'Expected number of students' is optional — leave blank if unsure.",
        "5. Don't edit the Course Code, Course Name or Category columns.",
        "6. Save the file and send it back. Nothing else needs to change.",
        "",
        "Compulsory courses (Program Core, Institute Core, etc.) are NOT in this",
        "sheet because they always run no matter what — there is nothing to decide.",
    ]
    for line in instructions:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 90
    ws2["A1"].font = Font(bold=True, size=13)

    wb.save(OUT)
    print(f"Wrote {row_i-2} elective rows to {OUT}")

if __name__ == "__main__":
    main()

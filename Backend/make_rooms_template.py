"""
A plain spreadsheet for someone to fill in once room data is available.
Later, update_backend_with_rooms.py reads it and cross-matches venue codes
already present in offerings_2026-27-odd.json (e.g. 'L-103', 'ED-1 203/204').
"""
import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

OUT = "/mnt/user-data/outputs/Room_Data_Template.xlsx"

def main():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rooms"
    headers = ["Room Code (as used in the timetable, e.g. L-103)", "Building",
               "Capacity (seats)", "Room Type"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5597")

    dv = DataValidation(type="list", formula1='"Lecture Hall,Lab,Tutorial Room,Seminar Room,Other"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("D2:D500")

    widths = {"A": 36, "B": 20, "C": 16, "D": 18}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    ws2 = wb.create_sheet("How to fill this in")
    lines = [
        "How to use this sheet",
        "",
        "1. One row per physical room used for classes.",
        "2. Room Code should match exactly how it appears in the existing",
        "   timetable venue codes (e.g. 'L-103', 'ED-1 203', 'SD-1 208').",
        "3. Capacity = number of seats / students it can hold.",
        "4. Room Type: pick from the dropdown.",
        "5. Save and send back — no need to touch anything else.",
    ]
    for line in lines:
        ws2.append([line])
    ws2.column_dimensions["A"].width = 70
    ws2["A1"].font = Font(bold=True, size=13)

    wb.save(OUT)
    print(f"Wrote template to {OUT}")

if __name__ == "__main__":
    main()

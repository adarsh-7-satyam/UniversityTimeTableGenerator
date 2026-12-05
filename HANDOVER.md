# Synthetic Academic History Dataset: Handover

**Purpose.** A synthetic academic record for every student at the institute, from their first semester up to the current 2026-27 even semester. It includes grades, failed courses (F), backlog retakes, and the current-semester backlog demand. The main use is timetable planning: how many students must take backlog courses alongside their core courses in the current semester.

**Main deliverable.** `Synthetic_Academic_History_All_Programs.xlsx`. The older `Synthetic_BTech_Academic_History.xlsx` covers BTech only and is superseded.

**Generator.** `generator/gen_all.py` reproduces the whole file from the input files.

---

## 1. Inputs and what each one is

| File | What it is | How it is used |
|---|---|---|
| `For_claude-1.xlsx` | Handover registration file: 11,464 rows, 2,365 students, current even semester only, no grades | **Base for current semester and for even-semester course templates**. Its student IDs, names and current courses are kept as the current-semester rows. |
| `For_claude.xlsx` (same content as `For_claude_1.xlsx`) | Grade sample: 6,920 rows, one even semester per student, grades A+ to F. Only 2,115 students; 9 of 14 MTech programs | **Reference for the grade distribution** (about 11% F). Not used as data. |
| `Odd_Semester_Course_List.xlsx` | 232 courses (code, name, L-T-P, credits, discipline, program, slot, instructor, remark). **No semester column.** | Source of **odd-semester course codes and credits**. Semester assignment was done by hand (see section 3). |
| `Course_of_study.pdf` | The official curriculum: programs, credit requirements, semester grids for every program | **Authority for semester structure**: which course sits in which semester, elective slots, thesis timing. |
| `List_of_courses_V_2.pdf` | Even-semester course catalog (with semester number) | Cross-check for even-semester courses. |
| Team handover text (the earlier synthetic-data handover) | Team rules: PhD coursework/thesis timing, backlog retake rules, MTech PC inheritance | Used for PhD timing and for retake rules. Not a file in `/uploads`; the rules are restated in section 5. |

**Known input inconsistencies (do not "fix" silently; they are flagged in the file):**

- `For_claude.xlsx` and `For_claude_1.xlsx` are byte-identical. Only one copy is needed.
- The registration file has **75 MSc Year-3 students in Semester 6**, but the Course of Study defines a **two-year MSc (Semesters I–IV)**. See section 6.
- The catalog uses **placeholder codes** `ECL5XX` (two different courses share this code) and `LALxxx`, `LAL3XX`, `LALXXX`, `ECLXXX`, `MELXXX`.
- `Course_of_study.pdf` grids are **scrambled** in text extraction. The course codes sit on the line *above* their names (see section 3).

---

## 2. How the file is built (pipeline)

1. **Read inputs.** Load `For_claude-1.xlsx` (registration) and `Odd_Semester_Course_List.xlsx`.
2. **Assign semester labels.** Academic period for semester `s` of a student in year `Y`:
   `academic year start = 2026 − (Y − ceil(s/2))`, label `"YYYY-YY Sem s"`.
   Example: BTech Year 4 (current Sem 8) started in `2023-24 Sem 1`.
3. **Build the course structure per program and semester:**
   - **Even semesters:** taken from the current registration of each cohort. For a semester `t`, the template is the course list of one student in the cohort whose current semester is `t`.
   - **Odd semesters:** taken from the Course of Study grids (hand-mapped; see section 3).
4. **Select electives.** Each elective slot draws a random course from the discipline's pool, with no repeats within a student (section 4).
5. **Assign grades.** Each course attempt gets a score = student ability + course difficulty + noise. Scores are mapped to grades by rank, so the grade mix matches the sample (about 11% F). Thesis and candidacy rows get no grade.
6. **Apply backlogs.** Each F is retaken two semesters later (same parity), replacing one elective of closest credit in that semester. Retakes fail about 25%.
7. **Ongoing backlogs.** If the retake falls in the current semester, the matching current elective is removed from the student's current rows and a "Retake (ongoing)" row is added.
8. **Flag outliers.** Two students fail an entire graded semester (flagged).
9. **Write the workbook** with summary tabs.

---

## 3. The odd-semester mapping (the "glitch" you must understand)

In `Course_of_study.pdf`, the semester grid prints the **course codes on the line above their course names**. For example, the codes `MEP102 EEL101 PHP102/CYP102 MAL101 ECL101 BML101 LAN103` sit above the names "Digital fabrication, Basic Electrical Engineering, …" which is Semester II. Reading the codes *below* the names put every odd-semester course one row off.

Rule used: **the codes belong to the names line below them.** After applying this rule, the odd semester lists are:

- **BTech, Semester I (common):** CSL100, MAL100, CYL100, PHL101, CYL101, CYP011, PHP011, NCN100.
- **BTech, Semester III and V, VII** per discipline: see `gen_all.py`, dictionary `BT_ODD_PC` and `BT_ODD_SLOTS`.
- **MSc:** Semester I and III per program (`MSC_ODD`).
- **MTech:** Semester I core per program (`MTECH_I`); Semester III is thesis plus 50% elective.

Check these dictionaries first if anything looks wrong. They are the most manual part of the work.

---

## 4. Elective pools and selection rules

- **PE (program elective):** 500/600-level courses whose code starts with the discipline's own family prefix (for example CSL for CSE, EEL for EE). Taken from the odd list and the registration.
- **OE (open elective):** 500/600-level courses from **other** families. MSc and MTech and PhD may take OE only from this list.
- **LA (liberal arts):**
  - BTech: `LAL[0-3]xx` (level 300 or below), excluding `LAL100` and `LAL101` (these are fixed core).
  - PhD: `LAL6xx` and `LAL7xx`.
  - MSc and MTech: no LA slots.
- **Rule:** no student takes the same course twice in one semester, and no elective is repeated from a core course.
- **Elective choice is random** within the pool. Some pools are small (for example, BTech EE PE pool has 7 courses), so the same electives repeat across students.

---

## 5. Decisions made (and why)

| Decision | Reason | Where to change |
|---|---|---|
| Grades mapped by rank to the sample grade mix | Keeps the F rate realistic (~11%) without hard-coding scores | `assign()` in `gen_all.py`, `BASE` list |
| Retake at the next same-parity semester (s+2) | Courses are offered in one pool (odd or even) only; the handover says this is the real world pattern | `retakes` loop |
| Retake replaces one elective of closest credit | Students with a backlog take core plus backlog instead of electives (handover rule) | `dropped` logic |
| Failed electives are never dropped | Otherwise a failed course would lose its own retake record (bug found and fixed) | `el` filter requires `grade != 'F'` |
| Retake F rate fixed at 25% | Real repeat attempts are harder than first attempts | `assign(..., retake=True)` |
| Two whole-semester outliers | Requested by the team: 1–2 flagged students for repeating a whole sem/year | `outs` |
| Academic period = `2026-27 Sem s` label | Matches the registration file's label scheme | `period()` |
| PhD: coursework in Year 1, PE + candidacy/thesis in Year 2, thesis in Year 3 (handover rule) | The Course of Study gives no PhD semester grid | `template_even` for PhD (uses registration cohorts) |
| Thesis and candidacy rows not graded | They are pass/complete, not letter-graded | `if a['type']!='TC'` checks |
| Current semester rows have no grade | The semester is ongoing | `grade=None` |

---

## 6. Open issues (raise these with the team before using the data for anything final)

1. **MSc Year-3 students (75).** The Course of Study defines a two-year MSc (Semesters I–IV). The registration puts these students in Semester 6. Their history for Semester 5 is missing and is flagged. Decide whether the program is 2 or 3 years.
2. **MTech elective and core accuracy.** Semester I core codes come from the grids, but the elective slot counts are approximate. Semester III "PE/OE/Thesis" is simulated as 50% elective, 50% thesis.
3. **Placeholder course codes.** `ECL5XX` is used for two different courses, so a student who takes both appears twice in one semester (17 cases). Also `LALxxx`, `LAL3XX`, `LALXXX`, `ECLXXX`, `MELXXX`. Replace with real codes.
4. **BTech odd-semester elective credits** are approximate (taken from grid summaries).
5. **Odd list has no semester column.** The semester assignment is ours (section 3). Ask the registrar to confirm.
6. **Reproducibility.** Seeds are set, but elective and grade draws can change between runs because some sets are iterated in arbitrary order. Re-running can change counts slightly (for example retake totals moved from 2,633 to 2,792 between runs). Fix by sorting sets before sampling (search for `set(` in `gen_all.py`), then regenerate and record the numbers.
7. **Pool sizes.** Some PE pools are very small, so electives repeat. Real timetables would have larger pools.

---

## 7. Workbook guide (`Synthetic_Academic_History_All_Programs.xlsx`)

| Sheet | Contents | Use for |
|---|---|---|
| `Student_Academic_Data` | One row per student per course attempt (56,809 rows). Columns: ID No., Degree, discipline, Year, Student Name, Academic Period, Course Code, Course Name, Cred Reg, Grade, Course_type, Repl_Cour, Repl_Sem, Attempt, Flag. | Main dataset |
| `Course_F_Summary` | Per degree and course: first attempts, F count, F rate %, retake attempts, F on retake, ongoing backlog registrations | Course difficulty and demand |
| `Timetable_Backlog_Demand` | Students taking each course as a backlog in the current semester, by degree and discipline | **Timetabling** |
| `Backlog_Students` | Each backlog attempt: failed course, failed sem, retake sem, status | Student-level backlog tracking |
| `Outliers` | Students who failed a whole semester (flagged) | Review |
| `Notes` | Rules as written in the file | Quick reference |

**Attempt values:** `First` (original attempt), `Retake` (backlog repeat, graded), `Retake (ongoing)` (backlog in the current semester, not yet graded), `Current` (current semester course, not yet graded).

**Course_type values:** `PC` (program core), `PE`, `OE`, `LA`, `TC` (thesis/candidacy).

---

## 8. Validation checks already run

- Every retake matches an earlier F for the same student and course, exactly two semesters earlier (2,792 retakes, 0 unmatched).
- No student has the same course twice in the same semester, except the `ECL5XX` placeholder (17 cases, see section 6).
- Grade mix is close to the sample (first attempts): F 11.7%.
- All 2,365 students are present, with counts 1,260 BTech, 225 MSc, 700 MTech, 180 PhD.

Re-run these checks after any change.

---

## 9. How to regenerate

```
python3 generator/gen_all.py
```

Requires `openpyxl` and `numpy`. Input files must be in `/mnt/user-data/uploads/` (see section 1). Output is written to `/mnt/user-data/outputs/Synthetic_Academic_History_All_Programs.xlsx`.

Change parameters in `gen_all.py`:
- Grade mix: `BASE`
- Retake F rate: `assign(..., retake=True)`
- Number of outliers: `random.sample(cands, 2)`
- Elective pools: `pools`
- Odd-semester mapping: `BT_ODD_PC`, `BT_ODD_SLOTS`, `MSC_ODD`, `MTECH_I`

---

## 10. Glossary

- **PC**: program core (compulsory course).
- **PE / OE / LA**: program elective, open elective, liberal arts.
- **TC**: thesis / candidacy.
- **Backlog / retake**: a course failed earlier and taken again at the next offering of the same semester parity.
- **Odd / even pool**: courses offered only in odd or only in even semesters.
- **Outlier**: a student who failed a whole semester; flagged for review.

---

## 11. Changelog: v2 (current)

**Resolved items from the earlier open-issues list**
1. MSc is 2 years (sem 1–4). The 75 Year-3 MSc students are removed (`generator/gen_v2.py`, student filter).
2. Electives are chosen by **credit total** from the grid slots in `Course_of_study.pdf` (the per-semester credit tables), not by course count. "Grids" means these semester tables plus the category credit requirements. Actual electives drawn depend on the courses offered in that parity.
3. Placeholder codes (`ECL5XX`, `LAL3XX`, `LALxxx`, `MAL6XX`) are keyed by **course name** and excluded from elective pools until approved.
4. Odd-semester list: `Odd_Semester_Course_List_V3.xlsx` used (it has a Semester column; 96 rows still have no semester).
5. Final-year students (BTech Year 4, MSc Year 2, MTech Year 2): when a failed course has no offering left before graduation, an **NPTEL substitute** is added in the upcoming even semester. Other years retake normally.

**Timeline change**
- Current semester is **2026-27 Odd**. Graded history runs backward from there.
- The **2026-27 Even** semester is the upcoming registration (`For_claude-1.xlsx`), plus backlog retakes and NPTEL substitutes.

**New files**
- `Course_Pool_Odd_2026-27_and_Even_Registration_2026-27.xlsx`: sheet `Odd_Sem_Pool` (V3 layout), sheet `Even_2026-27_Registration` (timetable input: students per course, per degree/discipline/year, incl. backlog and NPTEL), sheet `Notes`.
- `Synthetic_Academic_History_v2.xlsx`: history dataset (replaces the older all-programs file).

**Open items still to confirm**
- Credit slot totals for MTech and PhD semesters and for some BTech odd semesters are approximate.
- The MTech semester III "PE/OE/Thesis" is still modelled as 50% elective.
- 96 odd-list rows have no semester; these are not in the odd pool used for electives.

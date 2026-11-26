# CampusFlow — Automated College Timetable & Resource Scheduling System

A runnable Flask + SQLite web application with a Sunstone-inspired academic operations dashboard.

## Requirements
- Python 3.9+
- Internet connection only for initial pip installation (Flask)

## Run on Windows
1. Extract `CampusFlow_Timetable_App.zip`.
2. Open the extracted folder in VS Code.
3. Open Terminal in that folder.
4. Run:
   ```bash
   py -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
5. Open `http://127.0.0.1:5000` in Chrome/Edge.

If `py` does not work, use `python` instead.

## Run on macOS/Linux
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Then visit `http://127.0.0.1:5000`.

## Demo credentials
No login is required in this classroom demo build. The dashboard opens directly with sample data.

## Included
- Faculty, subject, batch, room and time-slot management (add/delete)
- Sample CSE data preloaded on first run
- Automatic weekly timetable generation
- Backtracking constraint solver
- Faculty, room and batch overlap prevention
- Manual time/room changes with conflict validation and rollback
- CSV export (opens in Excel)
- Responsive dashboard layout

## DSA implementation
- Constraint satisfaction: every class has legal candidate time/room placements.
- Backtracking: recursively tries placements and reverses failed assignments.
- Greedy/MRV heuristic: most-constrained class is scheduled first.
- Graph-coloring interpretation: conflicting class nodes cannot occupy the same time colour.
- Constraint checks: faculty, room and batch are exclusive within a time slot.

## Important notes / extension points
- This is a local demo application, not a public hosted service.
- Faculty unavailability accepts comma-separated day names (e.g. `Monday,Friday`) or exact values such as `Tuesday 09:00`.
- Timetable export is CSV, which opens in Excel. PDF/XLSX export, role-based authentication, multi-hour blocks and cloud deployment can be added as next-stage features.
- The included generator uses a single-period duration per session in this starter build.

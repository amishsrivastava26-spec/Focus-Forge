# Focus Forge

Focus Forge is a beginner study tracker made with Python, Flask, SQLite, and a webcam.

## What it does

1. A student registers and logs in.
2. The student chooses a subject and a session length.
3. The webcam checks for a face and open eyes. Focus time counts while the face is visible and the eyes are open.
4. The timer pauses when the face is missing or the eyes are closed. An alarm sounds after a long absence or prolonged eye closure.
5. The session is saved to the database for the logged-in student.
6. The dashboard shows total focus time, total session time, average focus time, focus percentage, subject totals, and daily, weekly, monthly, yearly, and lifetime averages.
7. Choose a daily, weekly, monthly, yearly, subject, or focus-distribution graph. Flask creates each dashboard graph with Matplotlib using the student's saved sessions. Pandas calculates the dashboard totals and averages.
8. Choose Pomodoro Timer to run a study countdown without the webcam. The selected study time counts as focus time, and the dashboard shows the chosen break countdown after the study block.

The selected session length means **focused minutes**. If the student leaves the camera or closes their eyes, the timer pauses until focus resumes. The student can also stop a session from the dashboard or press Q in the webcam window.

## Run the project

1. Install Python on your computer.
2. Open PowerShell in the Focus Forge folder.
3. Install the project packages:

   ```powershell
   pip install -r requirements.txt
   ```

4. Start the app:

   ```powershell
   python app.py
   ```

5. Open http://127.0.0.1:5000, register, and log in.
6. Allow webcam access when you start a focus session.

## Main files

- `app.py` contains the Flask pages, login flow, dashboard, Matplotlib graph route, and start/stop controls.
- `session_manager.py` runs webcam focus sessions, timer-only Pomodoro sessions, face and eye checks, and audio alerts.
- `database.py` creates the sessions table and saves session results.
- `focus_data.py` uses Pandas to calculate focus totals, averages, focus percentage, and subject totals.
- `focus_graphs.py` creates the Matplotlib graphs shown in the dashboard.
- `templates/` contains the HTML pages.
- `static/` contains the dashboard styling and browser JavaScript.
- `focus.db` stores study sessions. `information.db` stores student accounts.
- `learning_files_backup/` keeps backup copies of earlier learning files.

The project uses a simple fixed Flask key for a local classroom demonstration. The webcam and alarm should be checked on the computer used for the demo.

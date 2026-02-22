# SKY VIEW Demo

**Hack(H)er413 2026 project**

A single dashboard to see all projects and every staff’s status and assignments. Advance time by slots, track morale and progress, and assign or reassign staff to task groups within each project.

---

## 🎯 Hackathon Theme

This project demo addresses **Centralized Availability & Task Reassignment Hub**:

- **Centralized**: One Dashboard lists all projects; the Staff panel on the right shows each person’s status and assignment (project —> task group).
- **Availability**: Operator status (working / available / exhausted), morale, and schedule (work / rest / external) are visible.
- **Task Reassignment**: Each task group supports direct assign/reassign; the UI warns when someone is already in another project so managers can reassign quickly.

---

## 💡 Inspiration

- **Oxygen Not Included**: Time-slot schedules.
- **Arknights**: Operators have skills (six dimensions), get assigned to facilities (task groups), and you see at a glance who is in which project/task.

---

## ✨ Features

| Feature | Description |
|--------|-------------|
| **Dashboard** | Lists all projects (name, priority, # task groups, remaining work). Click «View project» to open one. |
| **Projects & tasks** | Create projects (empty at first), add task groups, add sub-tasks to groups, rename task groups and sub-tasks. |
| **Progress & ETA** | Each task group shows completion %, remaining work, estimated work days, and output per slot. |
| **Assignment rules** | A staff member can belong to only one project and at most 2 task groups within it; others already in another project are not selectable (with an on-screen note). |
| **Timetable** | 8 slots per task group (work / rest / external). Only work slots produce output and drain morale. |
| **Time control** | Advance 1 slot / Reset demo. When morale hits 0, forced rest until recovery to 50%. |
| **Staff** | Hexagon skill chart, morale, status, assignment (project — task group), tags. Create and edit staff. |

---

## 🚀 How Judges Can Run It

### Option 1: Open online (recommended)

After deploying to **Streamlit Community Cloud**, judges can use the app in the browser with no installation.

1. **Push** this repo to GitHub (if you haven’t already).
2. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Select this repository. Set **Main file** to `app.py` and **Branch** to `main` or `master`.
4. Click **Deploy** and wait for the build. You’ll get a link like `https://xxx.streamlit.app`.
5. Put that link in the «Try it online» section below and **paste it in your submission** so judges can open it directly.

**Suggested text for your submission:**  
> Live demo: [Your Streamlit link]  
> Judges can open it in the browser; no local setup required.

### Option 2: Run locally

If judges prefer to run it locally, run these commands **from the project root** (the folder that contains `app.py` and `requirements.txt`).

If the folder already exists (e.g. you’re already in the project), skip the clone and `cd` steps.

```bash
# Clone the repo (skip if you already have the project)
git clone https://github.com/mag-sleeper/Hack-H-er413_2026.git
cd Hack-H-er413_2026

# Use python3 on macOS/Linux if `python` is not available
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies (must run from project root)
pip install -r requirements.txt

# Run the app
streamlit run app.py
```

**On Windows** (run from the project root in **Command Prompt** or **PowerShell**):

```cmd
git clone https://github.com/mag-sleeper/Hack-H-er413_2026.git
cd Hack-H-er413_2026

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

In **PowerShell**, if you see an execution policy error when running `venv\Scripts\activate`, run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, then run `venv\Scripts\Activate.ps1` to activate.

The app will open at `http://localhost:8501`; if it doesn’t, open that URL in your browser.

**Troubleshooting:** If `python` or `pip` is not found, use `python3` and `pip3` (or `python3 -m pip install -r requirements.txt`). On Windows you can also try `py -m venv venv` and `py -m pip install -r requirements.txt`. Ensure you are in the project directory so `requirements.txt` exists.

---

## Try it online

> After deploying, add your Streamlit link here, e.g.:  
> **https://your-app-name.streamlit.app**

---

## 📁 Tech stack & structure

- **Framework**: Streamlit  
- **Dependencies**: see `requirements.txt` (streamlit, plotly)

| File | Purpose |
|------|---------|
| `app.py` | Main entry: Dashboard / single-project view, sidebar, assignment and rename |
| `core.py` | Data models, morale/output, progress & ETA, project/task-group rules |
| `schedule_editor.py` | Timetable (work/rest/external), assignment and slots |
| `timetable.py` | Time axis, Advance / Reset |
| `staff_info.py` | Staff cards, hexagon skill chart, edit form |
| `create_project.py` / `create_staff.py` | Create project, create staff |

---

## 📄 License

Hackathon project; for demo and judging only.

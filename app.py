"""
Project Colony — main entry.
ONI-style progress + Arknights-style staffing.
Run: streamlit run app.py
"""
import streamlit as st
from core import (
    init_state,
    calc_workgroup_output,
    calc_workgroup_progress_metrics,
    get_workgroup_remaining,
    get_workgroup_initial,
    count_workgroups_for_employee,
    assignable_to_project,
    get_projects_for_employee,
)
import timetable
import create_staff
import create_project
import staff_info
import schedule_editor

st.set_page_config(page_title="Project Colony", layout="wide")
init_state()

sim = st.session_state.simulation
projects = st.session_state.projects
workgroups = st.session_state.workgroups
tasks = st.session_state.tasks
employees = st.session_state.employees

# Ensure every project has a priority (default 1)
for pid, p in projects.items():
    if "priority" not in p:
        p["priority"] = 1

# Project list: by priority (1 highest at top), same priority → new projects next (by order)
project_ids_sorted = sorted(
    projects.keys(),
    key=lambda pid: (projects[pid].get("priority", 1), projects[pid].get("order", 0)),
)
project_id = sim.get("project_id") or ""
if project_id and project_id not in projects:
    project_id = ""
    sim["project_id"] = ""
wg_ids = projects[project_id]["workgroup_ids"] if project_id else []

# Current project options (used by sidebar and for syncing)
DASHBOARD_LABEL = "— Dashboard —"
options_values = [""] + project_ids_sorted
options_labels = [DASHBOARD_LABEL] + [f"{projects[pid]['name']} (P{projects[pid].get('priority', 1)})" for pid in project_ids_sorted]
idx = options_values.index(project_id) if project_id in options_values else 0
# Only sync sidebar when we just switched via "View project" (so dropdown choice is not overwritten)
if st.session_state.pop("_view_project_switch", None) is not None:
    st.session_state.sidebar_project_select = options_labels[idx]

# ----- Sidebar: time control + project switcher + create project + create staff -----
with st.sidebar:
    st.markdown("""
    <style>
    [data-testid="stSidebar"] { min-width: 22rem; }
    [data-testid="stSidebar"] .stForm label { font-size: 0.9rem; }
    </style>
    """, unsafe_allow_html=True)
    timetable.render_sidebar_time_control()
    # Current project: "Dashboard" + all created projects; click to switch view
    chosen_label = st.selectbox(
        "Current project",
        options=options_labels,
        index=idx,
        key="sidebar_project_select",
    )
    chosen_pid = "" if chosen_label == DASHBOARD_LABEL else options_values[options_labels.index(chosen_label)]
    if chosen_pid != project_id:
        sim["project_id"] = chosen_pid
        st.rerun()
    # Set priority for current project (only when a project is selected)
    if project_id:
        prio = projects[project_id].get("priority", 1)
        new_prio = st.selectbox(
            "Project priority",
            [1, 2, 3],
            index=[1, 2, 3].index(prio) if prio in (1, 2, 3) else 0,
            format_func=lambda x: {1: "1 — High", 2: "2 — Medium", 3: "3 — Low"}[x],
            key="sidebar_project_priority",
        )
        if new_prio != prio:
            projects[project_id]["priority"] = new_prio
            st.rerun()
    create_project.render_create_project_form()
    create_staff.render_create_staff_form()

# ----- Main: title -----
st.title(f"🚀 SKYVIEW Demo")

# ----- Layout: left = project progress or dashboard; right = Staff list -----
main_col, staff_col = st.columns([2, 1])

with main_col:
    if not project_id:
        # ----- Dashboard: list all projects, click to switch -----
        st.subheader("📊 Dashboard")
        st.caption("Select a project below to view its progress, or choose a project from the sidebar.")
        for pid in project_ids_sorted:
            p = projects[pid]
            wg_ids_p = p.get("workgroup_ids", [])
            total_remaining = sum(get_workgroup_remaining(wg_id) for wg_id in wg_ids_p)
            with st.container(border=True):
                st.write(f"**{p['name']}** (P{p.get('priority', 1)}) · {len(wg_ids_p)} workgroup(s)")
                st.caption(f"Remaining work: {total_remaining:.0f}")
                if st.button("View project", key=f"dashboard_view_{pid}", use_container_width=True):
                    sim["project_id"] = pid
                    st.session_state._view_project_switch = True
                    st.rerun()
        schedule_editor.render_notifications()
        timetable.render_timeline()
    else:
        # ----- Single project view (ONI-style progress) -----
        current_project = projects[project_id]
        st.subheader(f"📊 {current_project['name']} — Project Progress")
        schedule_editor.render_drawing_tools()

        # New project with no workgroups: blank task interface + Add task
        if not wg_ids:
            st.info("No tasks in this project yet. Add a task to get started.")
            if st.button("➕ Add task", key="add_wg_to_project"):
                _default_schedule = ["work", "work", "work", "work", "work", "work", "rest", "rest"]
                n = len(current_project["workgroup_ids"])
                wg_id = f"{project_id}_wg{n}"
                wg_name = f"Task {n + 1}"
                workgroups[wg_id] = {
                    "id": wg_id,
                    "name": wg_name,
                    "project_id": project_id,
                    "priority": current_project.get("priority", 1),
                    "task_ids": [],
                    "assigned_employee_ids": [],
                    "schedule": _default_schedule.copy(),
                    "today_activity": [None] * 8,
                }
                current_project["workgroup_ids"].append(wg_id)
                st.success(f"Added {wg_name}.")
                st.rerun()
            schedule_editor.render_notifications()
            timetable.render_timeline()
        else:
            # Warn if any staff are in other projects (cannot assign them here)
            _in_other = [eid for eid in employees if get_projects_for_employee(eid) and project_id not in get_projects_for_employee(eid)]
            if _in_other:
                _names = ", ".join(_in_other)
                st.warning(f"⚠️ The following staff are already in another project and cannot be assigned here: **{_names}**")

            # Ensure every workgroup has priority (default 1)
            for wg_id in wg_ids:
                if "priority" not in workgroups[wg_id]:
                    workgroups[wg_id]["priority"] = 1
            # Order: by priority (1 first), same priority → next = later in wg_ids; then incomplete first, completed last
            def _wg_sort_key(wid):
                return (workgroups[wid].get("priority", 1), wg_ids.index(wid) if wid in wg_ids else 0)
            wg_ids_incomplete = []
            wg_ids_completed = []
            for wg_id in wg_ids:
                remaining = get_workgroup_remaining(wg_id)
                m = calc_workgroup_progress_metrics(wg_id)
                has_tasks = m.get("initial_work", 0) > 0
                if has_tasks and (remaining <= 0 or m["completion_pct"] >= 100):
                    wg_ids_completed.append(wg_id)
                else:
                    wg_ids_incomplete.append(wg_id)
            wg_ids_incomplete.sort(key=_wg_sort_key)
            wg_ids_completed.sort(key=_wg_sort_key)
            wg_ids_ordered = wg_ids_incomplete + wg_ids_completed

            for wg_id in wg_ids_ordered:
                wg = workgroups[wg_id]
                m = calc_workgroup_progress_metrics(wg_id)
                progress = min(1.0, m["completion_pct"] / 100.0)
                # Only "complete" when there were tasks and they're done; new project with no tasks is not complete
                is_complete = (m["remaining_work"] <= 0 and m.get("initial_work", 0) > 0) or m["completion_pct"] >= 100
                prio = wg.get("priority", 1)

                with st.container(border=True):
                    # Task group title + rename (compact)
                    title_col, rename_col = st.columns([5, 1])
                    with title_col:
                        st.write(f"**{wg['name']}** (P{prio}) " + ("🔥 synergy" if m["synergy"] > 1 else ""))
                    with rename_col:
                        with st.popover("✏️"):
                            c1, c2 = st.columns([2, 1])
                            with c1:
                                new_wg_name = st.text_input("Name", value=wg["name"], key=f"wg_rename_{wg_id}", label_visibility="collapsed", placeholder="New name")
                            with c2:
                                if st.button("OK", key=f"wg_rename_btn_{wg_id}"):
                                    if (new_wg_name or "").strip():
                                        workgroups[wg_id]["name"] = new_wg_name.strip()
                                        st.rerun()
                    st.progress(progress)
                    if is_complete:
                        st.success("🎉 **Project complete!**")
                    else:
                        eta_note = f"**{m['eta_days']:.1f} work days left** ({m['work_slots_per_day']} work slots/day)" if m.get("eta_days", float("inf")) != float("inf") else "ETA: —"
                        st.caption(
                            f"**Completion: {m['completion_pct']:.1f}%** · "
                            f"Remaining: {m['remaining_work']:.0f} · "
                            f"{eta_note} (excludes staff in forced rest)"
                        )
                        st.caption(f"Output per work slot: {m.get('output_per_work_slot', m.get('output_per_hour', 0)):.1f} → **Progress per slot: +{m['progress_increase_per_hour_pct']:.2f}%**")

                    wg_tasks = [tasks[tid] for tid in wg["task_ids"]]
                    with st.expander("📋 Task priorities", expanded=False):
                        if not wg_tasks:
                            st.caption("No tasks yet. Add one below.")
                        for t in wg_tasks:
                            r1, r2 = st.columns([2, 1])
                            with r1:
                                p = st.selectbox(f"{t['name']} priority", [1, 2, 3], index=t["priority"] - 1, key=f"prio_{t['id']}")
                                st.session_state.tasks[t["id"]]["priority"] = p
                            with r2:
                                with st.popover("✏️"):
                                    c1, c2 = st.columns([2, 1])
                                    with c1:
                                        new_tname = st.text_input("Name", value=t["name"], key=f"task_rename_{t['id']}", label_visibility="collapsed", placeholder="New name")
                                    with c2:
                                        if st.button("OK", key=f"task_rename_btn_{t['id']}"):
                                            if (new_tname or "").strip():
                                                tasks[t["id"]]["name"] = new_tname.strip()
                                                st.rerun()
                            st.caption(f"  • {t['name']}: {t['remaining_work']:.0f} left")
                        # Add task (sub-task) to this workgroup
                        with st.form(f"add_task_{wg_id}"):
                            tname = st.text_input("Task name", placeholder="e.g. Login UI", key=f"newtask_name_{wg_id}")
                            trem = st.number_input("Remaining work", min_value=1, value=100, key=f"newtask_rem_{wg_id}")
                            if st.form_submit_button("➕ Add task"):
                                if (tname or "").strip():
                                    tid = f"{wg_id}_t{len(wg['task_ids'])}"
                                    tasks[tid] = {"id": tid, "workgroup_id": wg_id, "name": tname.strip(), "priority": 1, "remaining_work": float(trem), "initial_work": float(trem)}
                                    wg["task_ids"].append(tid)
                                    st.success(f"Added «{tname.strip()}».")
                                    st.rerun()
                                else:
                                    st.warning("Enter a task name.")

                    # Staff: only from this project or unassigned; same staff cannot be in two different projects
                    staff_in_other_projects = [eid for eid in employees if get_projects_for_employee(eid) and project_id not in get_projects_for_employee(eid)]
                    if staff_in_other_projects:
                        st.caption(f"⚠️ Cannot assign here (already in another project): {', '.join(staff_in_other_projects)}")
                    def assignable(eid):
                        if employees[eid]["status"] == "exhausted":
                            return False
                        if not assignable_to_project(eid, project_id):
                            return False
                        n = count_workgroups_for_employee(eid)
                        return n < 2 or eid in wg["assigned_employee_ids"]
                    available = [eid for eid in employees if assignable(eid)]
                    options = list(available) + [e for e in wg["assigned_employee_ids"] if e not in available and assignable_to_project(e, project_id)]
                    new_assignment = st.multiselect(
                        f"Assign to **{wg['name']}** (max 2 groups per staff; same project only)",
                        options,
                        default=wg["assigned_employee_ids"],
                        key=f"assign_{wg_id}",
                    )
                    def within_limit(eid):
                        if not assignable_to_project(eid, project_id):
                            return False
                        others = sum(1 for wid, w in workgroups.items() if wid != wg_id and eid in w["assigned_employee_ids"])
                        return eid in wg["assigned_employee_ids"] or others < 2
                    workgroups[wg_id]["assigned_employee_ids"] = [e for e in new_assignment if within_limit(e)]

                with st.expander("📅 Timetable", expanded=False):
                    schedule_editor.render_timetable_row_for_workgroup(wg_id, workgroups, wg_ids, employees)

            if st.button("➕ Add task", key="add_wg_to_project_2"):
                _default_schedule = ["work", "work", "work", "work", "work", "work", "rest", "rest"]
                n = len(current_project["workgroup_ids"])
                wg_id_new = f"{project_id}_wg{n}"
                wg_name_new = f"Task {n + 1}"
                workgroups[wg_id_new] = {
                    "id": wg_id_new,
                    "name": wg_name_new,
                    "project_id": project_id,
                    "priority": current_project.get("priority", 1),
                    "task_ids": [],
                    "assigned_employee_ids": [],
                    "schedule": _default_schedule.copy(),
                    "today_activity": [None] * 8,
                }
                current_project["workgroup_ids"].append(wg_id_new)
                st.success(f"Added {wg_name_new}.")
                st.rerun()

            schedule_editor.render_notifications()

            timetable.render_timeline()

with staff_col:
    staff_info.render_staff_panel(employees)

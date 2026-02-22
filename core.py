"""
Project Colony — shared data models and simulation engine.
Used by app.py and other UI modules.
"""
import streamlit as st

# Staff can work in at most 2 workgroups; drain doubles when in 2. Forced rest at morale 0 until recovery to 50%.
MAX_WORKGROUPS_PER_STAFF = 2
MORALE_RESUME_WORK = 50  # Resume work only when morale >= 50 after forced rest
MORALE_RECOVERY_PER_REST_SLOT = 20  # Recover 20% per hour when in a rest/external slot


def load_demo_scenario():
    """Demo: 1 project, 3 workgroups, 5 tasks, 4 employees."""
    projects = {
        "ship_launch": {"id": "ship_launch", "name": "BIG PROJECT", "workgroup_ids": ["frontend", "backend", "qa"], "priority": 1, "order": 0},
    }
    # schedule: 8 slots = 8 work hours
    _default_schedule = ["work", "work", "work", "work", "work", "work", "rest", "rest"]
    workgroups = {
        "frontend": {"id": "frontend", "name": "Task A", "project_id": "ship_launch", "priority": 1, "task_ids": ["t1", "t2"], "assigned_employee_ids": ["Amiya", "Exusiai"], "schedule": _default_schedule.copy(), "today_activity": [None] * 8},
        "backend":  {"id": "backend",  "name": "Task B", "project_id": "ship_launch", "priority": 2, "task_ids": ["t3"], "assigned_employee_ids": ["Texas"], "schedule": _default_schedule.copy(), "today_activity": [None] * 8},
        "qa":       {"id": "qa",       "name": "Task C", "project_id": "ship_launch", "priority": 3, "task_ids": ["t4", "t5"], "assigned_employee_ids": [], "schedule": _default_schedule.copy(), "today_activity": [None] * 8},
    }
    tasks = {
        "t1": {"id": "t1", "workgroup_id": "frontend", "name": "Login UI",     "priority": 2, "remaining_work": 200.0, "initial_work": 200.0},
        "t2": {"id": "t2", "workgroup_id": "frontend", "name": "Dashboard",    "priority": 1, "remaining_work": 150.0, "initial_work": 150.0},
        "t3": {"id": "t3", "workgroup_id": "backend",  "name": "API Auth",    "priority": 3, "remaining_work": 300.0, "initial_work": 300.0},
        "t4": {"id": "t4", "workgroup_id": "qa",       "name": "E2E Tests",   "priority": 1, "remaining_work": 100.0, "initial_work": 100.0},
        "t5": {"id": "t5", "workgroup_id": "qa",       "name": "Bug Triage",  "priority": 2, "remaining_work": 120.0, "initial_work": 120.0},
    }
    # Six programmer skills for hexagon: frontend, backend, full_stack, hardware, leadership, efficiency
    employees = {
        "Amiya":   {"id": "Amiya",   "name": "Amiya",   "skills_bonus": {"frontend": 0.5, "backend": 0.2, "full_stack": 0.3, "hardware": 0.0, "leadership": 0.4, "efficiency": 0.3}, "morale": 100.0, "drain": 10, "recovery": 15, "tags": ["Leader", "Tech"], "status": "working"},
        "Exusiai": {"id": "Exusiai", "name": "Exusiai", "skills_bonus": {"frontend": 0.3, "backend": 0.0, "full_stack": 0.2, "hardware": 0.0, "leadership": 0.0, "efficiency": 0.5}, "morale": 80.0,  "drain": 10, "recovery": 15, "tags": ["Fast"], "status": "working"},
        "Texas":   {"id": "Texas",   "name": "Texas",   "skills_bonus": {"frontend": 0.0, "backend": 0.4, "full_stack": 0.2, "hardware": 0.1, "leadership": 0.0, "efficiency": 0.3}, "morale": 90.0,  "drain": 10, "recovery": 15, "tags": ["Fast", "Social"], "status": "working"},
        "Kaltsit": {"id": "Kaltsit", "name": "Kaltsit", "skills_bonus": {"frontend": 0.2, "backend": 0.5, "full_stack": 0.4, "hardware": 0.2, "leadership": 0.3, "efficiency": 0.2}, "morale": 30.0,  "drain": 10, "recovery": 15, "tags": ["Tech"], "status": "available"},
    }
    simulation = {"current_hour": 0, "project_id": "ship_launch", "last_events": []}
    return projects, workgroups, tasks, employees, simulation


def init_state():
    if "projects" not in st.session_state:
        p, w, t, e, s = load_demo_scenario()
        st.session_state.projects = p
        st.session_state.workgroups = w
        st.session_state.tasks = t
        st.session_state.employees = e
        st.session_state.simulation = s
    if "selected_staff" not in st.session_state:
        st.session_state.selected_staff = None
    if "notifications" not in st.session_state:
        st.session_state.notifications = []  # { "type", "wg", "staff", "message" } for "email" to staff


def get_workgroup_domain(wg_id):
    """Map workgroup id to skill key for output; QA workgroup uses full_stack."""
    return {"frontend": "frontend", "backend": "backend", "qa": "full_stack"}.get(wg_id, "frontend")


def count_workgroups_for_employee(eid):
    """Number of workgroups this employee is assigned to (for max-2 and double-drain logic)."""
    return sum(1 for wg in st.session_state.workgroups.values() if eid in wg["assigned_employee_ids"])


def get_projects_for_employee(eid):
    """Set of project_ids this employee is assigned to (via any workgroup)."""
    workgroups = st.session_state.workgroups
    return {wg["project_id"] for wg in workgroups.values() if wg.get("project_id") and eid in wg.get("assigned_employee_ids", [])}


def assignable_to_project(eid, project_id):
    """True if employee can be assigned to this project: either in no project or only in this project."""
    projects = get_projects_for_employee(eid)
    return not projects or (len(projects) == 1 and project_id in projects)


def _can_work(emp):
    """Staff can work until morale hits 0; only then forced rest (exhausted). Resume work when morale >= 50."""
    return emp.get("status") != "exhausted"


def calc_workgroup_output(wg_id):
    wg = st.session_state.workgroups[wg_id]
    tasks = st.session_state.tasks
    emps = st.session_state.employees
    domain = get_workgroup_domain(wg_id)
    assigned = [e for e in wg["assigned_employee_ids"] if _can_work(emps[e])]

    wg_tasks = [tasks[tid] for tid in wg["task_ids"]]
    if not wg_tasks:
        return 0.0, 0.0, 1.0, 1.0
    avg_prio = sum(t["priority"] for t in wg_tasks) / len(wg_tasks)
    base_output = 10 * avg_prio

    def _skill(e, d):
        sb = emps[e]["skills_bonus"]
        if d == "full_stack" and "full_stack" not in sb and "qa" in sb:
            return sb["qa"]
        return sb.get(d, 0)
    skill_bonus_sum = sum(_skill(e, domain) for e in assigned)
    all_tags = []
    for e in assigned:
        all_tags.extend(emps[e]["tags"])
    synergy = 1.2 if any(all_tags.count(t) >= 2 for t in set(all_tags)) else 1.0
    if not assigned:
        fatigue = 1.0
    else:
        avg_morale = sum(emps[e]["morale"] for e in assigned) / len(assigned)
        fatigue = 0.5 + 0.5 * (avg_morale / 100.0)

    total_output = base_output * (1 + skill_bonus_sum) * synergy * fatigue
    total_remaining = sum(tasks[tid]["remaining_work"] for tid in wg["task_ids"])
    eta = total_remaining / total_output if total_output > 0 else float("inf")
    return total_output, eta, synergy, fatigue


def get_workgroup_remaining(wg_id):
    wg = st.session_state.workgroups[wg_id]
    return sum(st.session_state.tasks[tid]["remaining_work"] for tid in wg["task_ids"])


def get_workgroup_initial(wg_id):
    wg = st.session_state.workgroups[wg_id]
    return sum(st.session_state.tasks[tid]["initial_work"] for tid in wg["task_ids"])


def get_workgroup_schedule(wg_id):
    """Return schedule list (work/rest/external). 8 slots = work day. Ensure it exists and is length 8."""
    wg = st.session_state.workgroups[wg_id]
    if "schedule" not in wg or not wg["schedule"]:
        wg["schedule"] = ["work", "work", "work", "work", "work", "work", "rest", "rest"]
    s = wg["schedule"]
    if len(s) != 8:
        wg["schedule"] = (s + ["rest"] * 8)[:8]
    return wg["schedule"]


def calc_workgroup_progress_metrics(wg_id):
    """
    Progress metrics. When schedule exists: only work slots produce output;
    ETA uses effective output per day (output_per_work_slot * work_slots_per_day).
    Reassign or schedule change triggers recalculation on next rerun.
    """
    output_per_work_slot, _, synergy, fatigue = calc_workgroup_output(wg_id)
    total_remaining = get_workgroup_remaining(wg_id)
    total_initial = get_workgroup_initial(wg_id)
    schedule = get_workgroup_schedule(wg_id)
    work_slots_per_day = sum(1 for s in schedule if s == "work")
    slots_per_day = len(schedule)

    if total_initial and total_initial > 0:
        completion_pct = max(0.0, (1.0 - total_remaining / total_initial) * 100.0)
    else:
        completion_pct = 0.0

    if work_slots_per_day > 0 and output_per_work_slot > 0:
        effective_output_per_day = output_per_work_slot * work_slots_per_day
        eta_work_slots = total_remaining / output_per_work_slot
        eta_days = total_remaining / effective_output_per_day
        progress_per_work_slot_pct = (output_per_work_slot / total_initial) * 100.0
    else:
        effective_output_per_day = 0.0
        eta_work_slots = float("inf")
        eta_days = float("inf")
        progress_per_work_slot_pct = 0.0

    return {
        "output_per_work_slot": output_per_work_slot,
        "eta_hours": eta_work_slots,
        "eta_days": eta_days,
        "synergy": synergy,
        "fatigue": fatigue,
        "completion_pct": completion_pct,
        "progress_increase_per_hour_pct": progress_per_work_slot_pct,
        "remaining_work": total_remaining,
        "initial_work": total_initial,
        "work_slots_per_day": work_slots_per_day,
        "slots_per_day": slots_per_day,
        "effective_output_per_day": effective_output_per_day,
    }


def advance_one_hour():
    """Advance one time slot.
    - Work slot: produce output and drain morale (down to 0); only when morale hits 0 → forced rest.
    - Rest/external slot: no drain; morale +20% per hour. Never reduce morale during rest.
    Staff in 2 workgroups have double drain when working.
    """
    sim = st.session_state.simulation
    wgs = st.session_state.workgroups
    tasks = st.session_state.tasks
    emps = st.session_state.employees

    slot_idx = sim["current_hour"] % 8
    # Per workgroup: slot type this slot (work / rest / external)
    slot_type_by_wg = {}
    for wg_id, wg in wgs.items():
        schedule = get_workgroup_schedule(wg_id)
        slot_type_by_wg[wg_id] = schedule[slot_idx] if slot_idx < len(schedule) else "rest"

    # Staff in rest slot = every group they're in has rest or external this slot (no work → +20%)
    # Staff in work slot = at least one group has work → drain (can go to 0)
    in_rest_slot = set()
    work_count_this_slot = {}
    events = []

    for eid in emps:
        has_work = False
        work_count = 0
        for wg_id, wg in wgs.items():
            if eid not in wg["assigned_employee_ids"]:
                continue
            slot_t = slot_type_by_wg[wg_id]
            if slot_t == "work":
                has_work = True
                if _can_work(emps[eid]):
                    work_count = min(MAX_WORKGROUPS_PER_STAFF, work_count + 1)
        if not has_work:
            in_rest_slot.add(eid)
        if work_count > 0:
            work_count_this_slot[eid] = work_count

    # 1) Work slots: produce output and drain morale (down to 0). Rest slots: never drain.
    for wg_id, wg in wgs.items():
        if slot_type_by_wg[wg_id] != "work":
            continue
        assigned = [e for e in wg["assigned_employee_ids"] if _can_work(emps[e])]
        if not assigned:
            continue
        output, _, _, _ = calc_workgroup_output(wg_id)
        total_remaining = sum(tasks[tid]["remaining_work"] for tid in wg["task_ids"])
        if total_remaining > 0 and output > 0:
            deduct = min(output, total_remaining)
            left = deduct
            for tid in sorted(wg["task_ids"], key=lambda x: -tasks[x]["priority"]):
                if left <= 0:
                    break
                r = tasks[tid]["remaining_work"]
                take = min(left, r)
                tasks[tid]["remaining_work"] -= take
                left -= take
            events.append(f"{wg['name']}: -{deduct:.0f} work")

    # 2) Drain morale only when actually in a work slot (can go to 0; only then forced rest)
    for eid, count in work_count_this_slot.items():
        e = emps[eid]
        drain = e["drain"] * count
        e["morale"] = max(0, e["morale"] - drain)
        if e["morale"] == 0:
            e["status"] = "exhausted"
        events.append(f"{eid}: -{drain} morale")

    # 3) Rest/external slot only: +20% morale (never reduce during rest)
    for eid in in_rest_slot:
        e = emps[eid]
        e["morale"] = min(100, e["morale"] + MORALE_RECOVERY_PER_REST_SLOT)
    for eid, e in emps.items():
        if e["morale"] >= MORALE_RESUME_WORK and e["status"] == "exhausted":
            e["status"] = "available"

    # When a workgroup completes (remaining work = 0), staff exit the project
    for wg_id, wg in wgs.items():
        if get_workgroup_remaining(wg_id) <= 0 and wg.get("assigned_employee_ids"):
            released = list(wg["assigned_employee_ids"])
            wg["assigned_employee_ids"] = []
            if released:
                events.append(f"{wg['name']}: project complete — {', '.join(released)} left")

    for wg_id, wg in wgs.items():
        schedule = get_workgroup_schedule(wg_id)
        slot_idx = sim["current_hour"] % len(schedule)
        slot_type = schedule[slot_idx] if slot_idx < len(schedule) else "rest"
        if "today_activity" not in wg or len(wg["today_activity"]) != len(schedule):
            wg["today_activity"] = [None] * len(schedule)
        wg["today_activity"][slot_idx] = slot_type

    sim["current_hour"] += 1
    sim["last_events"] = (sim.get("last_events") or [])[-9:] + events

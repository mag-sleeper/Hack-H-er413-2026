"""
Schedule editor: ONI-style timetable editor.
Drawing tools: click a type, then click a cell to set it. 8 slots = 8 work hours, red pointer moves with time.
"""
import streamlit as st
from core import get_workgroup_schedule, count_workgroups_for_employee, assignable_to_project

SLOT_TYPES = [
    ("external", "On external duty", "#74b9ff"),
    ("work", "Work time", "#e67e22"),
    ("rest", "Rest time", "#7bed9f"),
]
SLOT_TYPE_MAP = {t[0]: (t[1], t[2]) for t in SLOT_TYPES}
SLOT_CHAR = {"work": "W", "rest": "R", "external": "E"}
SLOTS_PER_DAY = 8  # 8 work slots per day
SLOT_TIME_LABELS = [f"{8 + i}:00" for i in range(SLOTS_PER_DAY)]  # 9:00–16:00


def _ensure_notifications():
    if "notifications" not in st.session_state:
        st.session_state.notifications = []


def _notify_schedule_update(wg_name, assigned_names):
    _ensure_notifications()
    msg = f"Schedule updated: {wg_name}. Notified: {', '.join(assigned_names) if assigned_names else '(no staff assigned)'}."
    st.session_state.notifications.append({
        "type": "schedule_update", "wg": wg_name, "staff": list(assigned_names), "message": msg,
    })
    while len(st.session_state.notifications) > 50:
        st.session_state.notifications.pop(0)


def _ensure_schedule_tool():
    if "schedule_tool" not in st.session_state:
        st.session_state.schedule_tool = "work"


def _render_drawing_tools():
    """Drawing tools: click a type, then click a cell to set it."""
    _ensure_schedule_tool()
    if st.session_state.schedule_tool not in [t[0] for t in SLOT_TYPES]:
        st.session_state.schedule_tool = "work"
    st.markdown("**Drawing tools:** Click a type below, then click a cell in the timetable to set it.")
    cols = st.columns(3)
    for i, (slot_id, label, color) in enumerate(SLOT_TYPES):
        with cols[i]:
            selected = st.session_state.schedule_tool == slot_id
            if st.button(
                label,
                key=f"tool_{slot_id}",
                use_container_width=True,
            ):
                st.session_state.schedule_tool = slot_id
                st.rerun()
            # Highlight selected tool with border
            if selected:
                st.markdown(
                    f'<div style="margin-top:4px; height:20px; background:{color}; border-radius:2px; border:3px solid #e74c3c;"></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div style="margin-top:4px; height:20px; background:{color}; border-radius:2px; border:1px solid #333;"></div>',
                    unsafe_allow_html=True,
                )
    st.markdown("---")


def _render_one_schedule_row(wg_id, wg_name, schedule, current_slot, assigned_names, employees, wg_ids, workgroups, show_assign=True):
    """One workgroup row: time labels → red pointer → 8 colored clickable slots. Optionally omit assign/move block."""
    st.caption("8 work slots per day")

    # Time labels above the pointer (9:00–16:00)
    time_cols = st.columns(SLOTS_PER_DAY)
    for i in range(SLOTS_PER_DAY):
        with time_cols[i]:
            st.markdown(
                f'<div style="text-align:center; font-size:12px; color:#333; margin-bottom:2px;">{SLOT_TIME_LABELS[i]}</div>',
                unsafe_allow_html=True,
            )

    # Red triangle pointer (moves with time)
    pointer_cols = st.columns(SLOTS_PER_DAY)
    for i in range(SLOTS_PER_DAY):
        with pointer_cols[i]:
            if i == current_slot:
                st.markdown(
                    '<div style="width:0;height:0;margin:0 auto;border-left:8px solid transparent;border-right:8px solid transparent;border-bottom:12px solid #e74c3c;"></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row of 8 slots: marker + button + colored overlay
    tool = st.session_state.get("schedule_tool", "work")
    css_parts = []
    for i in range(SLOTS_PER_DAY):
        slot_type = schedule[i] if i < len(schedule) else "rest"
        _, color = SLOT_TYPE_MAP.get(slot_type, ("?", "#999"))
        is_current = i == current_slot
        marker_id = f"slot-{wg_id}-{i}".replace(" ", "_").replace("'", "")
        overlay_id = f"overlay-{marker_id}"
        # Column relative; overlay behind button; button on top to receive clicks
        css_parts.append(f"div:has(#{marker_id}) {{ position: relative; }}")
        css_parts.append(
            f"#{overlay_id} {{ position: absolute; top: 0; left: 0; right: 0; height: 38px; "
            f"background-color: {color}; border-radius: 4px; border: 2px solid {'#e74c3c' if is_current else '#555'}; "
            f"z-index: 0; pointer-events: none; }}"
        )
        css_parts.append(f"div:has(#{marker_id}) .stButton > button {{ position: relative; z-index: 1; color: {'#fff' if slot_type == 'work' else '#111'} !important; }}")
    st.markdown(f"<style>{' '.join(css_parts)}</style>", unsafe_allow_html=True)

    cols = st.columns(SLOTS_PER_DAY)
    for i in range(SLOTS_PER_DAY):
        with cols[i]:
            slot_type = schedule[i] if i < len(schedule) else "rest"
            marker_id = f"slot-{wg_id}-{i}".replace(" ", "_").replace("'", "")
            overlay_id = f"overlay-{marker_id}"
            st.markdown(f'<div id="{marker_id}" style="height:0;overflow:hidden;margin:0;padding:0;"></div>', unsafe_allow_html=True)
            if st.button(
                SLOT_CHAR.get(slot_type, "R"),
                key=f"slot_{wg_id}_{i}",
                use_container_width=True,
            ):
                schedule[i] = tool
                _notify_schedule_update(wg_name, assigned_names)
                st.rerun()
            # Colored overlay for the slot
            st.markdown(f'<div id="{overlay_id}"></div>', unsafe_allow_html=True)

    # Spacer so caption does not overlap the colored blocks
    st.markdown('<div style="min-height: 28px; margin-top: 8px;"></div>', unsafe_allow_html=True)
    st.caption("Rest/external slots recover morale; only work slots produce output and consume morale.")

    if not show_assign:
        return
    # Staff assignment + Move (max 2 workgroups per staff; same project only)
    project_id = workgroups[wg_id].get("project_id", "")
    def assignable(eid):
        if employees[eid]["status"] == "exhausted":
            return False
        if not assignable_to_project(eid, project_id):
            return False
        n = count_workgroups_for_employee(eid)
        return n < 2 or eid in workgroups[wg_id]["assigned_employee_ids"]
    available = [eid for eid in employees if assignable(eid)]
    assign_col, move_col = st.columns([2, 1])
    with assign_col:
        current = [e for e in workgroups[wg_id]["assigned_employee_ids"] if e in available]
        new_assignment = st.multiselect(
            f"Assign staff — {wg_name} (max 2 groups, same project only)",
            available,
            default=current,
            key=f"schedule_assign_{wg_id}",
        )
        def within_limit(eid):
            if not assignable_to_project(eid, project_id):
                return False
            others = sum(1 for wid, w in workgroups.items() if wid != wg_id and eid in w["assigned_employee_ids"])
            return eid in workgroups[wg_id]["assigned_employee_ids"] or others < 2
        workgroups[wg_id]["assigned_employee_ids"] = [e for e in new_assignment if within_limit(e)]
    with move_col:
        if st.session_state.get("move_from_wg") == wg_id:
            target_options = [x for x in wg_ids if x != wg_id]
            if target_options:
                move_target = st.selectbox("Move to project", target_options, key=f"move_target_{wg_id}")
                if st.button("Confirm move", key=f"confirm_move_{wg_id}"):
                    for eid in list(workgroups[wg_id]["assigned_employee_ids"]):
                        if eid not in workgroups[move_target]["assigned_employee_ids"]:
                            workgroups[move_target]["assigned_employee_ids"].append(eid)
                    workgroups[wg_id]["assigned_employee_ids"] = []
                    st.session_state.move_from_wg = None
                    st.rerun()
            if st.button("Cancel", key=f"cancel_move_{wg_id}"):
                st.session_state.move_from_wg = None
                st.rerun()
        else:
            if st.button("Move staff...", key=f"move_btn_{wg_id}"):
                st.session_state.move_from_wg = wg_id
                st.rerun()


def render_drawing_tools():
    """Drawing tools (click type then click cell). Call once per page when timetables are embedded in cards."""
    _ensure_schedule_tool()
    _render_drawing_tools()


def render_timetable_row_for_workgroup(wg_id, workgroups, wg_ids, employees):
    """Render only the 8-slot timetable row for one workgroup (no assign/move; use when embedded in project card)."""
    sim = st.session_state.simulation
    current_slot = sim["current_hour"] % SLOTS_PER_DAY
    wg = workgroups[wg_id]
    schedule = get_workgroup_schedule(wg_id)
    _render_one_schedule_row(
        wg_id, wg["name"], schedule, current_slot,
        wg["assigned_employee_ids"], employees, wg_ids, workgroups,
        show_assign=False,
    )


def render_schedule_editor(workgroups, wg_ids, employees):
    """ONI-style: drawing tools → timetable (8 slots + red pointer) → staff assignment (standalone block)."""
    st.subheader("Timetable editor")
    _ensure_schedule_tool()
    _render_drawing_tools()

    sim = st.session_state.simulation
    current_slot = sim["current_hour"] % SLOTS_PER_DAY

    for wg_id in wg_ids:
        wg = workgroups[wg_id]
        schedule = get_workgroup_schedule(wg_id)
        with st.container(border=True):
            _render_one_schedule_row(
                wg_id, wg["name"], schedule, current_slot,
                wg["assigned_employee_ids"], employees, wg_ids, workgroups,
                show_assign=True,
            )


def render_notifications():
    _ensure_notifications()
    if not st.session_state.notifications:
        return
    st.subheader("📧 Notifications (staff updated)")
    for n in reversed(st.session_state.notifications[-10:]):
        st.caption(f"• {n['message']}")

"""
Staff info: staff list panel, hexagon ability chart, and edit form.
"""
import streamlit as st
import plotly.graph_objects as go


# Six programmer dimensions for hexagon ability chart (standard)
RADAR_DIMS = ["Frontend", "Backend", "Full stack", "Hardware", "Leadership", "Efficiency"]
RADAR_KEYS = ["frontend", "backend", "full_stack", "hardware", "leadership", "efficiency"]


def morale_emoji(morale):
    """Emoji by morale: >=80 happy, 50–80 less happy, 30–50 neutral, <30 sad, 0 forced rest."""
    if morale <= 0:
        return "😵"  # forced rest
    if morale < 30:
        return "😟"
    if morale < 50:
        return "😐"
    if morale < 80:
        return "🙂"
    return "😊"


def employee_radar_values(e):
    """Six dimensions for hexagon ability chart (0–100 scale)."""
    sb = e.get("skills_bonus", {})
    return [sb.get(k, 0) * 100 for k in RADAR_KEYS]


def render_employee_radar(eid, e):
    """Plot hexagon ability chart for one staff."""
    v = list(employee_radar_values(e))
    dims = RADAR_DIMS
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=v + [v[0]],
        theta=dims + [dims[0]],
        fill="toself",
        name=e.get("name", eid),
        line=dict(color="rgb(99, 110, 250)"),
        fillcolor="rgba(99, 110, 250, 0.4)",
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        title=f"{e.get('name', eid)} — Hexagon ability chart",
        height=380,
        margin=dict(t=50, b=30, l=30, r=30),
    )
    st.plotly_chart(fig, use_container_width=True)


def _project_task_labels_for_staff(eid):
    """Return list of 'Project — Task' strings for each workgroup this staff is in."""
    workgroups = st.session_state.get("workgroups", {})
    projects = st.session_state.get("projects", {})
    labels = []
    for wg in workgroups.values():
        if eid not in wg.get("assigned_employee_ids", []):
            continue
        pid = wg.get("project_id", "")
        p_name = projects.get(pid, {}).get("name", "?") if pid else "?"
        labels.append(f"{p_name} — {wg.get('name', '?')}")
    return labels


def _render_edit_form(eid, e):
    """Edit form for one staff (skills + tags). Used inline below staff card."""
    with st.form(f"edit_staff_{eid}"):
        st.write("**Edit information**")
        sb = e["skills_bonus"]
        c1, c2 = st.columns(2)
        with c1:
            new_f = st.slider("Frontend", 0.0, 1.0, float(sb.get("frontend", 0)), 0.1, key=f"ef_f_{eid}")
            new_b = st.slider("Backend", 0.0, 1.0, float(sb.get("backend", 0)), 0.1, key=f"ef_b_{eid}")
            new_fs = st.slider("Full stack", 0.0, 1.0, float(sb.get("full_stack", 0)), 0.1, key=f"ef_fs_{eid}")
        with c2:
            new_hw = st.slider("Hardware", 0.0, 1.0, float(sb.get("hardware", 0)), 0.1, key=f"ef_hw_{eid}")
            new_lead = st.slider("Leadership", 0.0, 1.0, float(sb.get("leadership", 0)), 0.1, key=f"ef_lead_{eid}")
            new_eff = st.slider("Efficiency", 0.0, 1.0, float(sb.get("efficiency", 0)), 0.1, key=f"ef_eff_{eid}")
        new_tags = st.text_input("Tags (comma-separated)", value=", ".join(e["tags"]), key=f"ef_t_{eid}")
        submitted_save = st.form_submit_button("Save")
        submitted_close = st.form_submit_button("Close")
        if submitted_save:
            st.session_state.employees[eid]["skills_bonus"] = {
                "frontend": new_f, "backend": new_b, "full_stack": new_fs,
                "hardware": new_hw, "leadership": new_lead, "efficiency": new_eff,
            }
            st.session_state.employees[eid]["tags"] = [t.strip() for t in new_tags.split(",") if t.strip()] or ["General"]
            st.success("Saved")
            st.rerun()
        if submitted_close:
            st.session_state.selected_staff = None
            st.rerun()


def render_staff_panel(employees):
    """Right column: staff cards; clicking 'View/Edit Ability Chart' expands chart + form below that staff."""
    st.subheader("📋 Staff")
    for eid, e in employees.items():
        m = e.get("morale", 100)
        emoji = morale_emoji(m)
        color = "green" if m > 50 else "orange" if m > 0 else "red"
        status_label = "forced rest" if e["status"] == "exhausted" and m < 50 else e["status"]
        labels = _project_task_labels_for_staff(eid)
        wg_line = f" · In: {', '.join(labels)}" if labels else " · In: —"
        st.markdown(
            f"""
            <div style="padding:10px; border-radius:10px; border:1px solid #ddd; margin-bottom:10px; font-size:0.88em">
                <b>{e['name']}</b> {emoji} <span style="color:{color}">[{status_label}]</span><span style="white-space:nowrap">{wg_line}</span><br>
                <small>Tags: {', '.join(e['tags'])} · Morale {m:.0f}%</small>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(m / 100.0)
        if st.button("View ability chart / Edit", key=f"view_{eid}", use_container_width=True):
            st.session_state.selected_staff = eid
            st.rerun()

        # Expand hexagon chart + edit form directly below this staff when selected
        if st.session_state.get("selected_staff") == eid:
            with st.container(border=True):
                st.caption(f"📐 {e['name']} — Ability chart")
                render_employee_radar(eid, e)
                _render_edit_form(eid, e)


def render_staff_profile():
    """Below main: selected staff hexagon chart + edit form."""
    if not st.session_state.get("selected_staff"):
        return
    eid = st.session_state.selected_staff
    if eid not in st.session_state.employees:
        st.session_state.selected_staff = None
        st.rerun()
        return
    e = st.session_state.employees[eid]
    st.divider()
    st.subheader(f"📐 {e['name']} — Ability and edit")

    chart_col, form_col = st.columns([1, 1])
    with chart_col:
        render_employee_radar(eid, e)
    with form_col:
        with st.form(f"edit_staff_{eid}"):
            st.write("**Edit information**")
            sb = e["skills_bonus"]
            c1, c2 = st.columns(2)
            with c1:
                new_f = st.slider("Frontend", 0.0, 1.0, float(sb.get("frontend", 0)), 0.1, key=f"ef_f_{eid}")
                new_b = st.slider("Backend", 0.0, 1.0, float(sb.get("backend", 0)), 0.1, key=f"ef_b_{eid}")
                new_fs = st.slider("Full stack", 0.0, 1.0, float(sb.get("full_stack", 0)), 0.1, key=f"ef_fs_{eid}")
            with c2:
                new_hw = st.slider("Hardware", 0.0, 1.0, float(sb.get("hardware", 0)), 0.1, key=f"ef_hw_{eid}")
                new_lead = st.slider("Leadership", 0.0, 1.0, float(sb.get("leadership", 0)), 0.1, key=f"ef_lead_{eid}")
                new_eff = st.slider("Efficiency", 0.0, 1.0, float(sb.get("efficiency", 0)), 0.1, key=f"ef_eff_{eid}")
            new_tags = st.text_input("Tags (comma-separated)", value=", ".join(e["tags"]), key=f"ef_t_{eid}")
            submitted_save = st.form_submit_button("Save")
            submitted_close = st.form_submit_button("Close")
            if submitted_save:
                st.session_state.employees[eid]["skills_bonus"] = {
                    "frontend": new_f, "backend": new_b, "full_stack": new_fs,
                    "hardware": new_hw, "leadership": new_lead, "efficiency": new_eff,
                }
                st.session_state.employees[eid]["tags"] = [t.strip() for t in new_tags.split(",") if t.strip()] or ["General"]
                st.success("Saved")
                st.rerun()
            if submitted_close:
                st.session_state.selected_staff = None
                st.rerun()

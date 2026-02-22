"""
Create project: sidebar form to add new projects.
"""
import streamlit as st
import re


def _slug(name):
    """Unique URL-style id from name."""
    s = re.sub(r"[^\w\s-]", "", (name or "").strip().lower())
    s = re.sub(r"[-\s]+", "_", s).strip("_") or "project"
    return s


def render_create_project_form():
    """Sidebar block: Create project form only visible when user expands the section."""
    st.divider()
    with st.expander("➕ Create project", expanded=False):
        with st.form("add_project_form", clear_on_submit=True):
            new_name = st.text_input("Project name", placeholder="e.g. New Product")
            new_priority = st.selectbox(
                "Priority",
                options=[1, 2, 3],
                index=0,
                format_func=lambda x: {1: "1 — High", 2: "2 — Medium", 3: "3 — Low"}[x],
                key="new_project_priority",
            )
            if st.form_submit_button("Create project"):
                name = (new_name or "").strip()
                if not name:
                    st.warning("Enter a project name.")
                else:
                    projects = st.session_state.projects
                    base_id = _slug(name)
                    pid = base_id
                    n = 1
                    while pid in projects:
                        pid = f"{base_id}_{n}"
                        n += 1
                    # Same priority → new project appears after existing (higher order)
                    next_order = max((p.get("order", 0) for p in projects.values()), default=0) + 1
                    # New project starts with no workgroups (blank task interface; user adds via "Add task")
                    projects[pid] = {"id": pid, "name": name, "workgroup_ids": [], "priority": new_priority, "order": next_order}
                    st.success(f"Created project «{name}». Add tasks below, then switch via 'Current project' to view it.")
                    st.rerun()

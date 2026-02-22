"""
Create staff: sidebar form to add new employees.
"""
import streamlit as st


def render_create_staff_form():
    """Sidebar block: Add staff form only visible when user expands the section."""
    st.divider()
    with st.expander("➕ Add staff", expanded=False):
        with st.form("add_staff_form", clear_on_submit=True):
            new_name = st.text_input("Name", placeholder="e.g. Lappland")
            st.caption("Skills (0–1, hexagon ability chart)")
            c1, c2, c3 = st.columns(3)
            with c1:
                skill_f = st.number_input("Frontend", 0.0, 1.0, 0.2, 0.1, key="new_skill_f")
            with c2:
                skill_b = st.number_input("Backend", 0.0, 1.0, 0.2, 0.1, key="new_skill_b")
            with c3:
                skill_fs = st.number_input("Full stack", 0.0, 1.0, 0.1, 0.1, key="new_skill_fs")
            d1, d2, d3 = st.columns(3)
            with d1:
                skill_hw = st.number_input("Hardware", 0.0, 1.0, 0.0, 0.1, key="new_skill_hw")
            with d2:
                skill_lead = st.number_input("Leadership", 0.0, 1.0, 0.0, 0.1, key="new_skill_lead")
            with d3:
                skill_eff = st.number_input("Efficiency", 0.0, 1.0, 0.2, 0.1, key="new_skill_eff")
            new_tags = st.text_input("Tags (comma-separated)", placeholder="Tech, Fast", key="new_tags")
            if st.form_submit_button("Create staff"):
                name = (new_name or "").strip()
                if name:
                    if name in st.session_state.employees:
                        st.error(f"Staff '{name}' already exists.")
                    else:
                        tags = [t.strip() for t in (new_tags or "").split(",") if t.strip()]
                        # Morale defaults to 100 each day; drain/recovery used internally only
                        st.session_state.employees[name] = {
                            "id": name, "name": name,
                            "skills_bonus": {
                                "frontend": skill_f, "backend": skill_b, "full_stack": skill_fs,
                                "hardware": skill_hw, "leadership": skill_lead, "efficiency": skill_eff,
                            },
                            "morale": 100.0, "drain": 10, "recovery": 15,
                            "tags": tags if tags else ["General"], "status": "available",
                        }
                        st.success(f"Added {name}.")
                        st.rerun()
                else:
                    st.warning("Enter a name.")

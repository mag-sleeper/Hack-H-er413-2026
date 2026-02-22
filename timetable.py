"""
Timetable: time control (advance 1 slot) and timeline / last-slot events.
Schedule grid and slot editing live in schedule_editor.py.
"""
import streamlit as st
from core import advance_one_hour


def render_sidebar_time_control():
    """Sidebar block: current hour, Advance 1 hour, Reset demo."""
    sim = st.session_state.simulation
    st.header("⏰ Time control")
    st.caption(f"Current slot **{sim['current_hour']}**")
    if st.button("⏩ Advance 1 slot", use_container_width=True):
        advance_one_hour()
        st.rerun()
    if st.button("🔄 Reset demo", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()


def render_timeline():
    """Main area: Last hour events (timeline-like view)."""
    sim = st.session_state.simulation
    if sim.get("last_events"):
        st.subheader("📜 Last slot")
        for ev in sim["last_events"][-5:]:
            st.caption(f"• {ev}")

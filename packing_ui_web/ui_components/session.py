import streamlit as st
from state import BatchManager


def init_session():
    if "manager" not in st.session_state:
        st.session_state.manager = BatchManager()
    if "canvas_version" not in st.session_state:
        st.session_state.canvas_version = 0
    if "highlight_ids" not in st.session_state:
        st.session_state.highlight_ids = []
    if "current_plate_idx" not in st.session_state:
        st.session_state.current_plate_idx = 0
    return st.session_state.manager


def bump_canvas_version():
    st.session_state.canvas_version += 1


def clamp_part(p, plate_w, plate_h):
    max_x = max(0.0, plate_w - p.pack_w())
    max_y = max(0.0, plate_h - p.pack_h())
    p.x = max(0.0, min(p.x, max_x))
    p.y = max(0.0, min(p.y, max_y))


def has_overlap(parts) -> bool:
    eps = 0.1
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            p1, p2 = parts[i], parts[j]
            if not (
                p1.x + p1.pack_w() <= p2.x + eps or
                p2.x + p2.pack_w() <= p1.x + eps or
                p1.y + p1.pack_h() <= p2.y + eps or
                p2.y + p2.pack_h() <= p1.y + eps
            ):
                return True
    return False
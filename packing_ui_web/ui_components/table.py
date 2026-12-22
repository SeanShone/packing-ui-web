import pandas as pd
import streamlit as st

from ui_components.session import bump_canvas_version


def render_table(batch, plate_idx, plate_parts):
    st.write("**零件清单**")
    df = pd.DataFrame([
        {"ID": p.id, "X": p.x, "Y": p.y,
         "宽": p.pack_w(), "高": p.pack_h(), "旋转": p.rotation}
        for p in plate_parts
    ])
    st.dataframe(df, use_container_width=True, height=260)

    st.write("**高亮零件**")
    valid = [p.id for p in plate_parts]
    hl_key = f"hl_{batch.name}_{plate_idx}"
    default_hl = [i for i in st.session_state.highlight_ids if i in valid]

    def _on_hl():
        st.session_state.highlight_ids = st.session_state.get(hl_key, [])
        bump_canvas_version()

    st.multiselect("选择要高亮的 ID", valid, default=default_hl,
                   key=hl_key, on_change=_on_hl)

    st.write("**转移零件**")
    move_ids = st.multiselect(
        "选择要转移的零件", valid,
        key=f"move_{batch.name}_{plate_idx}_{st.session_state.canvas_version}",
    )
    if move_ids:
        others = [i for i in range(batch.plate_count) if i != plate_idx]
        if not others:
            st.warning("没有其它板")
        else:
            target = st.selectbox(
                "目标打印板", others,
                format_func=lambda i: f"打印板 {i+1}",
                key=f"target_{batch.name}_{plate_idx}_{st.session_state.canvas_version}",
            )
            if st.button("确认转移", key="transfer_btn"):
                for p in [p for p in plate_parts if p.id in move_ids]:
                    plate_parts.remove(p)
                    p.x, p.y = 0.0, 0.0
                    batch.plates[target].append(p)
                st.session_state.highlight_ids = []
                bump_canvas_version()
                st.rerun()
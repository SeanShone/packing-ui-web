from copy import deepcopy
import streamlit as st

from algorithms import pack_parts
from ui_components.session import bump_canvas_version, clamp_part


def render_operations(batch, plate_idx, plate_parts):
    algorithm = st.selectbox(
        "排版算法",
        ["vch_ri", "vch_sp"],
        format_func=lambda x: {
            "vch_ri": "VCH-RI（分层+替换+加塞）",
            "vch_sp": "VCH-SP（空间集填充）",
        }[x],
        key="op_algo",
    )
    c1, c2, c3, c4, c5 = st.columns(5)

    if c1.button("增板", key="op_add"):
        batch.add_plate()
        bump_canvas_version()
        st.rerun()

    if c2.button("删板", key="op_del"):
        if batch.plate_count > 1:
            rescued = batch.remove_plate(plate_idx)
            for p in rescued:
                p.x, p.y = 0.0, 0.0
            batch.plates[0].extend(rescued)
            st.session_state.highlight_ids = []
            st.session_state.current_plate_idx = 0
            bump_canvas_version()
            st.rerun()
        else:
            st.warning("不能删最后一块板")

    if c3.button("排版本板", key="op_pack_one"):
        with st.spinner(f"正在用 {algorithm} 排版本板..."):
            new_plates = pack_parts(deepcopy(plate_parts),
                                    batch.plate_w, batch.plate_h,
                                    algorithm=algorithm)
        batch.plates[plate_idx] = new_plates[0]
        for extra in new_plates[1:]:
            batch.plates.append(extra)
        bump_canvas_version()
        st.rerun()

    if c4.button("全部重排", key="op_pack_all"):
        with st.spinner(f"正在用 {algorithm} 全部重排..."):
            new_plates = pack_parts(deepcopy(batch.all_parts()),
                                    batch.plate_w, batch.plate_h,
                                    algorithm=algorithm)
        batch.plates = new_plates or [[]]
        st.session_state.highlight_ids = []
        st.session_state.current_plate_idx = 0
        bump_canvas_version()
        st.rerun()

    if c5.button("应用约束", key="op_apply"):
        for p in plate_parts:
            clamp_part(p, batch.plate_w, batch.plate_h)
        bump_canvas_version()
        st.rerun()
import streamlit as st
from streamlit_drawable_canvas import st_canvas

from ui_components.session import has_overlap


def render_canvas(batch, plate_idx, plate_parts):
    st.write("**拖拽微调**")

    version = st.session_state.canvas_version
    canvas_key = f"canvas_{batch.name}_{plate_idx}_v{version}"

    hl = set(st.session_state.highlight_ids)
    objects = []

    for p in plate_parts:
        is_hl = p.id in hl
        objects.append({
            "type": "rect",
            "left": p.x,
            "top": p.y,
            "width": p.pack_w(),
            "height": p.pack_h(),
            "fill": "rgba(255,120,120,0.6)" if is_hl else "rgba(153,204,255,0.7)",
            "stroke": "#ff0000" if is_hl else "#333",
            "strokeWidth": 4 if is_hl else 1,
            "name": p.id,
        })

    result = st_canvas(
        fill_color="rgba(255, 165, 0, 0.3)",
        stroke_width=1,
        stroke_color="#333",
        background_color="#f5f5f5",
        height=int(batch.plate_h),
        width=int(batch.plate_w),
        drawing_mode="transform",
        initial_drawing={"version": "4.4.0", "objects": objects},
        key=canvas_key,
    )

    if result.json_data is not None:
        part_map = {p.id: p for p in plate_parts}
        for obj in result.json_data.get("objects", []):
            if obj.get("type") != "rect":
                continue
            pid = obj.get("name")
            if pid in part_map:
                p = part_map[pid]
                p.x = round(obj["left"], 1)
                p.y = round(obj["top"], 1)

    if has_overlap(plate_parts):
        st.warning("存在重叠，点『应用约束』修正")
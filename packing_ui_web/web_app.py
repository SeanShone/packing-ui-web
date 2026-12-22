import streamlit as st

from ui_components.session import init_session
from ui_components.sidebar import render_sidebar
from ui_components.operations import render_operations
from ui_components.canvas import render_canvas
from ui_components.table import render_table
from ui_components.export import render_export

st.set_page_config(page_title="3D打印拼板工作台", layout="wide")

manager = init_session()
render_sidebar(manager)

if manager.is_empty():
    st.info("请先在左侧导入零件文件，或上传排产数据表")
    st.stop()

batch = manager.current_batch()
st.subheader(f"批次：{batch.name}  |  共 {batch.plate_count} 块板")

if st.session_state.current_plate_idx >= batch.plate_count:
    st.session_state.current_plate_idx = 0

col_plate, col_ops = st.columns([2, 4])
with col_plate:
    plate_idx = st.selectbox(
        "当前查看的打印板",
        options=list(range(batch.plate_count)),
        index=st.session_state.current_plate_idx,
        format_func=lambda i: f"打印板 {i+1}",
    )
    st.session_state.current_plate_idx = plate_idx

plate_parts = batch.plates[plate_idx]

with col_ops:
    render_operations(batch, plate_idx, plate_parts)

st.divider()
col_canvas, col_table = st.columns([5, 4])
with col_canvas:
    render_canvas(batch, plate_idx, plate_parts)
with col_table:
    render_table(batch, plate_idx, plate_parts)

st.divider()
render_export(batch)
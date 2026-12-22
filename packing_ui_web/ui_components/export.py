import json
import streamlit as st


def render_export(batch):
    if st.button("生成导出文件", key="export_btn"):
        result = []
        for idx, parts in enumerate(batch.plates):
            for p in parts:
                result.append({
                    "plate": idx + 1, "id": p.id,
                    "x": p.x, "y": p.y,
                    "w": p.pack_w(), "h": p.pack_h(),
                    "rotation": p.rotation,
                })
        st.session_state.export_json = json.dumps(result, ensure_ascii=False, indent=2)
    if "export_json" in st.session_state:
        st.download_button(
            "下载排版结果 JSON",
            st.session_state.export_json,
            file_name=f"{batch.name}_layout.json",
            mime="application/json",
        )
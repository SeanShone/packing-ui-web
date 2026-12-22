import os
import tempfile
import streamlit as st

from models import Batch
from algorithms import pack_parts
from data_io import load_parts
from parsers.production_data import (
    load_devices, load_orders,
    filter_orders_for_device, orders_to_parts,
)
from ui_components.session import bump_canvas_version


def _save(uploaded) -> str:
    suf = os.path.splitext(uploaded.name)[1]
    tmp = os.path.join(tempfile.mkdtemp(), f"upload{suf}")
    with open(tmp, "wb") as f:
        f.write(uploaded.getbuffer())
    return tmp


def render_sidebar(manager):
    with st.sidebar:
        st.header("订单与批次")

        algorithm = st.selectbox(
            "排版算法",
            ["vch_ri", "vch_sp"],
            format_func=lambda x: {
                "vch_ri": "VCH-RI（分层+替换+加塞）",
                "vch_sp": "VCH-SP（空间集填充）",
            }[x],
            key="sidebar_algo",
        )

        # ---------- 通用零件文件 ----------
        uploaded = st.file_uploader(
            "导入零件文件 (CSV/JSON/XLSX)",
            type=["csv", "json", "xlsx"],
            key="parts_up",
        )

        if uploaded is not None:
            default_name = os.path.splitext(uploaded.name)[0]
            batch_name = st.text_input(
                "批次名称", value=default_name, key="parts_bn"
            )

            if st.button("解析并生成排版", key="parts_go"):
                if manager.get_batch(batch_name):
                    st.error("批次名已存在")
                else:
                    tmp = None
                    try:
                        tmp = _save(uploaded)
                        parts = load_parts(tmp)
                        if parts:
                            plates = pack_parts(
                                parts, 500, 500, algorithm=algorithm
                            )
                            batch = Batch(
                                name=batch_name,
                                plates=plates or [[]],
                            )
                            manager.add_batch(batch)
                            manager.set_current(batch_name)
                            st.session_state.highlight_ids = []
                            st.session_state.current_plate_idx = 0
                            bump_canvas_version()
                        st.rerun()
                    except Exception as e:
                        st.error(f"失败：{e}")
                    finally:
                        if tmp and os.path.exists(tmp):
                            os.remove(tmp)

        # ---------- 排产数据表 ----------
        st.divider()
        st.header("排产数据表")

        xlsx = st.file_uploader(
            "上传排产数据表 .xlsx",
            type=["xlsx"],
            key="xlsx_up",
        )

        if xlsx is not None:
            tmp = None
            try:
                tmp = _save(xlsx)
                devices = load_devices(tmp)

                if not devices:
                    st.warning("没有可用设备")
                else:
                    dev_id = st.selectbox(
                        "选择设备",
                        [d.device_id for d in devices],
                        key="dev_sel",
                    )
                    device = next(d for d in devices if d.device_id == dev_id)

                    st.caption(
                        f"平台：{device.plate_w:g} × {device.plate_h:g} mm"
                    )

                    if st.button("按该设备生成拼版", key="xlsx_go"):
                        orders = load_orders(tmp)
                        usable = filter_orders_for_device(orders, device)
                        parts, oversized = orders_to_parts(
                            usable,
                            max_size=max(device.plate_w, device.plate_h),
                        )

                        if not parts:
                            st.warning("没有可排零件")
                        else:
                            base = f"{device.device_id}"
                            name, i = base, 1
                            while manager.get_batch(name) is not None:
                                i += 1
                                name = f"{base}_{i}"

                            plates = pack_parts(
                                parts,
                                device.plate_w,
                                device.plate_h,
                                algorithm=algorithm,
                            )
                            batch = Batch(
                                name=name,
                                plate_w=device.plate_w,
                                plate_h=device.plate_h,
                                plates=plates or [[]],
                            )
                            manager.add_batch(batch)
                            manager.set_current(name)

                            st.session_state.highlight_ids = []
                            st.session_state.current_plate_idx = 0
                            bump_canvas_version()

                            if oversized:
                                st.warning(
                                    f"有 {len(oversized)} 件超出平台已跳过："
                                    + ", ".join(
                                        f"{it.order_id}-{it.part_no}"
                                        for it in oversized[:5]
                                    )
                                )
                            st.rerun()
            except Exception as e:
                st.error(f"解析失败：{e}")
            finally:
                if tmp and os.path.exists(tmp):
                    os.remove(tmp)

        # ---------- 批次切换 ----------
        if not manager.is_empty():
            st.divider()
            names = manager.batch_names()
            cur = manager.current_batch().name
            sel = st.selectbox(
                "当前批次", names, index=names.index(cur), key="batch_sel"
            )
            if sel != cur:
                manager.set_current(sel)
                st.session_state.highlight_ids = []
                st.session_state.current_plate_idx = 0
                bump_canvas_version()
                st.rerun()

            batch = manager.current_batch()
            st.divider()
            st.header("平台尺寸")
            c1, c2 = st.columns(2)
            nw = c1.number_input(
                "宽 (mm)", value=batch.plate_w, min_value=10.0, step=50.0
            )
            nh = c2.number_input(
                "高 (mm)", value=batch.plate_h, min_value=10.0, step=50.0
            )
            if nw != batch.plate_w or nh != batch.plate_h:
                batch.plate_w, batch.plate_h = nw, nh
                bump_canvas_version()
                st.rerun()
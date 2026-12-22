"""
3 个数字 → 矩形，取前两个
2 个数字 → 圆柱 → 外接正方形
"""

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pandas as pd


# 尺寸
def parse_dimension(text) -> Optional[Tuple[float, float, str]]:
    """
    返回 (w, h, shape)
    shape: "rect" 或 "circle"
    """
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return None

    s = str(text).strip()
    if not s:
        return None

    # 去括号备注，如 "(一组)"
    s = re.sub(r"[（(][^）)]*[）)]", "", s)
    # 去直径前缀 Ø/ø/D/d/O/o
    s = re.sub(r"^[ØøDdOo]\s*", "", s)

    nums = re.findall(r"\d+(?:\.\d+)?", s)
    if len(nums) < 2:
        return None

    if len(nums) >= 3:
        return float(nums[0]), float(nums[1]), "rect"
    else:
        d = float(nums[0])
        return d, d, "circle"


# 设备
@dataclass
class DevicePlate:
    device_id: str
    plate_w: float
    plate_h: float


def load_devices(xlsx_path: str) -> List[DevicePlate]:
    df = pd.read_excel(xlsx_path, sheet_name="设备")
    df.columns = [str(c).strip() for c in df.columns]

    # 过滤异常设备
    if "设备异常" in df.columns:
        df = df[df["设备异常"].astype(str).str.strip() != "是"]

    devices = []
    for _, row in df.iterrows():
        devices.append(DevicePlate(
            device_id=str(row["设备 ID"]).strip(),
            plate_w=float(row["设备平台尺寸长"]),
            plate_h=float(row["设备平台尺寸宽"]),
        ))
    return devices


# 订单
@dataclass
class OrderItem:
    order_id: str
    part_no: str
    w: float
    h: float
    qty: int


def load_orders(xlsx_path: str, aggregate_duplicates: bool = True) -> List[OrderItem]:
    df = pd.read_excel(xlsx_path, sheet_name="订单")
    df.columns = [str(c).strip() for c in df.columns]

    items = []
    for _, row in df.iterrows():
        raw_size = row.get("工件尺寸（长×宽×高）")
        dims = parse_dimension(raw_size)
        if dims is None:
            continue

        w, h, _ = dims  # shape 也一起返回，但本轮不强制用

        try:
            qty = int(float(row.get("数量", 1) or 1))
        except (ValueError, TypeError):
            qty = 1

        if qty <= 0:
            continue

        items.append(OrderItem(
            order_id=str(row.get("订单 ID", "")).strip(),
            part_no=str(row.get("工件编号", "")).strip(),
            w=w,
            h=h,
            qty=qty,
        ))

    if aggregate_duplicates:
        merged = {}
        for it in items:
            key = (it.order_id, it.part_no, it.w, it.h)
            if key in merged:
                merged[key].qty += it.qty
            else:
                merged[key] = it
        return list(merged.values())

    return items


def filter_orders_for_device(orders: List[OrderItem],
                             device: DevicePlate) -> List[OrderItem]:
    result = []
    for it in orders:
        fit = (
            (it.w <= device.plate_w and it.h <= device.plate_h) or
            (it.h <= device.plate_w and it.w <= device.plate_h)
        )
        if fit:
            result.append(it)
    return result


def orders_to_parts(items: List[OrderItem], max_size: float = 400.0):
    """
    订单展开成 Part 列表
    超 max_size 的件单独返回
    """
    from models import Part

    parts = []
    oversized = []
    for it in items:
        if it.w > max_size or it.h > max_size:
            oversized.append(it)
            continue
        for i in range(1, it.qty + 1):
            parts.append(Part(
                id=f"{it.order_id}-{it.part_no}-{i}",
                w=it.w,
                h=it.h,
            ))
    return parts, oversized
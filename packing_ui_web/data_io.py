import csv
import json
from pathlib import Path
from models import Part


def load_parts(path):
    p = Path(path)
    suf = p.suffix.lower()
    if suf == ".csv":
        return _from_csv(p)
    if suf == ".json":
        return _from_json(p)
    if suf in (".xlsx", ".xls"):
        return _from_excel(p)
    raise ValueError(f"不支持的文件类型：{suf}")


def _from_csv(path):
    parts = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 为空")
        fm = {n.lower().strip(): n for n in reader.fieldnames}
        for req in ("id", "width", "height"):
            if req not in fm:
                raise ValueError(f"CSV 缺列：{req}")
        for ln, row in enumerate(reader, start=2):
            rid = row.get(fm["id"], "")
            if not rid or not str(rid).strip():
                continue
            try:
                pid = str(rid).strip()
                w = float(row[fm["width"]])
                h = float(row[fm["height"]])
            except (ValueError, TypeError) as e:
                raise ValueError(f"第 {ln} 行格式错误：{e}")
            if w <= 0 or h <= 0:
                raise ValueError(f"第 {ln} 行尺寸需为正")
            parts.append(Part(id=pid, w=w, h=h))
    return parts


def _from_json(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("JSON 顶层必须为数组")
    parts = []
    for i, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"第 {i} 条非对象")
        rid = item.get("id", f"J{i}")
        rw = item.get("width", item.get("w"))
        rh = item.get("height", item.get("h"))
        if rw is None or rh is None:
            raise ValueError(f"第 {i} 条缺尺寸")
        w, h = float(rw), float(rh)
        if w <= 0 or h <= 0:
            raise ValueError(f"第 {i} 条尺寸需为正")
        parts.append(Part(id=str(rid).strip(), w=w, h=h))
    return parts


def _from_excel(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise RuntimeError("解析 Excel 需要 openpyxl：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel 为空")
    header = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    for req in ("id", "width", "height"):
        if req not in header:
            raise ValueError(f"Excel 首行缺列：{req}")
    idx_id, idx_w, idx_h = header.index("id"), header.index("width"), header.index("height")
    parts = []
    for ln, row in enumerate(rows[1:], start=2):
        if row[idx_id] is None:
            continue
        pid = str(row[idx_id]).strip()
        w, h = float(row[idx_w]), float(row[idx_h])
        if w <= 0 or h <= 0:
            raise ValueError(f"第 {ln} 行尺寸需为正")
        parts.append(Part(id=pid, w=w, h=h))
    return parts
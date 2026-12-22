"""
VCH-RI（论文第三章）与 VCH-SP（论文第四章）
统一入口：pack_parts(parts, plate_w, plate_h, algorithm="vch_ri")
"""

from models import Part


def pack_parts(parts, plate_w, plate_h, algorithm="vch_ri"):
    if not parts:
        return []
    for p in parts:
        p.x, p.y, p.rotation = 0.0, 0.0, 0
    if algorithm == "vch_ri":
        return pack_vch_ri(parts, plate_w, plate_h)
    if algorithm == "vch_sp":
        return pack_vch_sp(parts, plate_w, plate_h)
    raise ValueError(f"Unknown algorithm: {algorithm}")


def _overlap(x, y, w, h, placements):
    eps = 0.1
    for pl in placements:
        if not (
            x + w <= pl["x"] + eps
            or pl["x"] + pl["w"] <= x + eps
            or y + h <= pl["y"] + eps
            or pl["y"] + pl["h"] <= y + eps
        ):
            return True
    return False


def _copy_parts(parts):
    return [Part(id=p.id, w=p.w, h=p.h) for p in parts]


# ============================================================
# VCH-RI
# ============================================================
def _initial_value_ri(part, plate_w, plate_h, lam=1.2):
    max_side = max(plate_w, plate_h)
    if part.w > 0.5 * max_side and part.h > 0.5 * max_side:
        rho = 2.0
    elif part.w > 0.5 * max_side or part.h > 0.5 * max_side:
        rho = 1.5
    else:
        rho = 1.0
    area = part.w * part.h
    shape_ratio = min(part.w, part.h) / max(part.w, part.h)
    return rho * (area ** lam) * shape_ratio


def _build_blocks_ri(parts, plate_h):
    by_width = {}
    for p in parts:
        by_width.setdefault(round(p.w, 1), []).append(p)
    blocks, used_ids = [], set()
    for plist in by_width.values():
        if len(plist) < 2:
            continue
        plist.sort(key=lambda p: -p.h)
        cur = None
        for p in plist:
            if cur is None:
                cur = {"items": [p], "w": p.w, "h": p.h}
            elif cur["h"] + p.h <= plate_h:
                cur["items"].append(p)
                cur["h"] += p.h
            else:
                if len(cur["items"]) >= 2:
                    blocks.append(cur)
                    used_ids.update(it.id for it in cur["items"])
                cur = {"items": [p], "w": p.w, "h": p.h}
        if cur and len(cur["items"]) >= 2:
            blocks.append(cur)
            used_ids.update(it.id for it in cur["items"])
    result = [{"items": b["items"], "w": b["w"], "h": b["h"], "is_block": True}
              for b in blocks]
    for p in parts:
        if p.id not in used_ids:
            result.append({"items": [p], "w": p.w, "h": p.h, "is_block": False})
    return result


def _build_layers_ri(blocks, plate_w):
    blocks_sorted = sorted(blocks, key=lambda b: -b["h"])
    layers, cur, used_w, cur_h = [], [], 0.0, 0.0
    for b in blocks_sorted:
        if b["w"] > plate_w:
            continue
        if used_w + b["w"] <= plate_w:
            cur.append(b)
            used_w += b["w"]
            cur_h = max(cur_h, b["h"])
        else:
            if cur:
                layers.append({"blocks": cur, "used_w": used_w, "height": cur_h})
            cur, used_w, cur_h = [b], b["w"], b["h"]
    if cur:
        layers.append({"blocks": cur, "used_w": used_w, "height": cur_h})
    return layers


def _bin_pack_layers_ri(layers, plate_w, plate_h):
    layers_sorted = sorted(layers, key=lambda l: -l["height"])
    bins = []
    for layer in layers_sorted:
        for b in bins:
            if b["used_h"] + layer["height"] <= plate_h:
                b["layers"].append(layer)
                b["used_h"] += layer["height"]
                break
        else:
            bins.append({"layers": [layer], "used_h": layer["height"]})
    for b in bins:
        placements, y = [], 0.0
        for layer in b["layers"]:
            x = 0.0
            for block in layer["blocks"]:
                if block["is_block"]:
                    by = y
                    for item in block["items"]:
                        placements.append({"id": item.id, "part": item,
                                           "x": x, "y": by,
                                           "w": item.w, "h": item.h, "rotation": 0})
                        by += item.h
                else:
                    item = block["items"][0]
                    placements.append({"id": item.id, "part": item,
                                       "x": x, "y": y,
                                       "w": item.w, "h": item.h, "rotation": 0})
                x += block["w"]
            y += layer["height"]
        b["placements"] = placements
        area = sum(pl["w"] * pl["h"] for pl in placements)
        b["utilization"] = area / (plate_w * plate_h)
    return bins


def _select_best_bin_ri(bins, values, phi=4):
    best, best_v = None, -1.0
    for b in bins:
        if not b["placements"]:
            continue
        total_v = sum(values.get(pl["id"], 0) for pl in b["placements"])
        avg_v = total_v / len(b["placements"])
        v = avg_v * (b["utilization"] ** phi)
        if v > best_v:
            best_v, best = v, b
    return best


def _replace_in_bin_ri(bin_data, remaining, values, plate_w, plate_h):
    placements = bin_data["placements"]
    candidates = sorted(remaining.values(), key=lambda p: -values.get(p.id, 0))
    for new_part in candidates:
        if new_part.id not in remaining:
            continue
        new_v = values.get(new_part.id, 0)
        for rot, (nw, nh) in [(0, (new_part.w, new_part.h)),
                              (90, (new_part.h, new_part.w))]:
            if nw > plate_w or nh > plate_h:
                continue
            done = False
            for i, pl in enumerate(placements):
                if nw <= pl["w"] and nh <= pl["h"] and new_v > values.get(pl["id"], 0):
                    old_id, old_part = pl["id"], pl["part"]
                    placements[i] = {"id": new_part.id, "part": new_part,
                                     "x": pl["x"], "y": pl["y"],
                                     "w": nw, "h": nh, "rotation": rot}
                    remaining.pop(new_part.id, None)
                    remaining[old_id] = old_part
                    done = True
                    break
            if done:
                break
            for i in range(len(placements) - 1):
                pl1, pl2 = placements[i], placements[i + 1]
                if abs(pl1["y"] - pl2["y"]) > 1:
                    continue
                total_w = pl1["w"] + pl2["w"]
                max_h = max(pl1["h"], pl2["h"])
                if nw <= total_w and nh <= max_h:
                    v_old = values.get(pl1["id"], 0) + values.get(pl2["id"], 0)
                    if new_v > v_old:
                        old_id1, op1 = pl1["id"], pl1["part"]
                        old_id2, op2 = pl2["id"], pl2["part"]
                        placements[i] = {"id": new_part.id, "part": new_part,
                                         "x": pl1["x"], "y": pl1["y"],
                                         "w": nw, "h": nh, "rotation": rot}
                        placements.pop(i + 1)
                        remaining.pop(new_part.id, None)
                        remaining[old_id1], remaining[old_id2] = op1, op2
                        done = True
                        break
            if done:
                break
    area = sum(pl["w"] * pl["h"] for pl in placements)
    bin_data["utilization"] = area / (plate_w * plate_h)


def _jam_in_bin_ri(bin_data, remaining, plate_w, plate_h):
    if not remaining:
        return
    placements = bin_data["placements"]
    for _ in range(30):
        free_rects = []
        for pl in placements:
            px, py, pw, ph = pl["x"], pl["y"], pl["w"], pl["h"]
            if px + pw < plate_w - 0.5:
                free_rects.append({"x": px + pw, "y": py,
                                   "w": plate_w - px - pw, "h": ph})
            if py + ph < plate_h - 0.5:
                free_rects.append({"x": px, "y": py + ph,
                                   "w": pw, "h": plate_h - py - ph})
        free_rects.sort(key=lambda r: -(r["w"] * r["h"]))
        candidates = sorted(remaining.values(), key=lambda p: -(p.w * p.h))
        added = False
        for part in candidates:
            if part.id not in remaining:
                continue
            for rect in free_rects:
                for rot, (w, h) in [(0, (part.w, part.h)),
                                    (90, (part.h, part.w))]:
                    if w <= rect["w"] and h <= rect["h"]:
                        if not _overlap(rect["x"], rect["y"], w, h, placements):
                            placements.append({"id": part.id, "part": part,
                                               "x": rect["x"], "y": rect["y"],
                                               "w": w, "h": h, "rotation": rot})
                            remaining.pop(part.id, None)
                            added = True
                            break
                if added:
                    break
            if added:
                break
        if not added:
            break
    area = sum(pl["w"] * pl["h"] for pl in placements)
    bin_data["utilization"] = area / (plate_w * plate_h)


def _pre_binpacking_ri(parts, plate_w, plate_h, values):
    blocks = _build_blocks_ri(parts, plate_h)
    layers = _build_layers_ri(blocks, plate_w)
    return _bin_pack_layers_ri(layers, plate_w, plate_h)


def _single_run_vch_ri(parts, plate_w, plate_h, values):
    remaining = {p.id: p for p in parts}
    solution = []
    while remaining:
        bins = _pre_binpacking_ri(list(remaining.values()), plate_w, plate_h, values)
        if not bins:
            solution.append(list(remaining.values()))
            break
        best = _select_best_bin_ri(bins, values)
        if not best or not best["placements"]:
            break
        for pl in best["placements"]:
            remaining.pop(pl["id"], None)

        _replace_in_bin_ri(best, remaining, values, plate_w, plate_h)
        _jam_in_bin_ri(best, remaining, plate_w, plate_h)

        plate_parts = []
        for pl in best["placements"]:
            p = pl["part"]
            p.x, p.y, p.rotation = pl["x"], pl["y"], pl["rotation"]
            plate_parts.append(p)
        solution.append(plate_parts)
        U = max(best["utilization"], 0.1)
        for pid in list(remaining.keys()):
            values[pid] = 0.8 * values[pid] + 0.2 * (values[pid] / U)

    return solution

def pack_vch_ri(parts, plate_w, plate_h, iterations=None):
    if not parts:
        return []
    if iterations is None:
        iterations = max(5, min(20, len(parts) // 3))
    values = {p.id: _initial_value_ri(p, plate_w, plate_h) for p in parts}
    best_solution, best_count = None, float("inf")
    for _ in range(iterations):
        work = _copy_parts(parts)
        sol = _single_run_vch_ri(work, plate_w, plate_h, values)
        if len(sol) < best_count:
            best_count, best_solution = len(sol), sol
            if best_count == 1:
                break
    if best_solution:
        id_map = {p.id: p for p in parts}
        for plate in best_solution:
            for i, part in enumerate(plate):
                orig = id_map.get(part.id)
                if orig is not None:
                    orig.x, orig.y, orig.rotation = part.x, part.y, part.rotation
                    plate[i] = orig
    return best_solution or []


# ============================================================
# VCH-SP
# ============================================================
def _knapsack_select_sp(candidates, space_w, space_h, values):
    valid = []
    for p in candidates:
        if p.w <= space_w and p.h <= space_h:
            valid.append((p, 0, p.w, p.h))
        elif p.h <= space_w and p.w <= space_h:
            valid.append((p, 90, p.h, p.w))
    if not valid:
        return []
    valid.sort(key=lambda x: -values.get(x[0].id, 0) / max(x[2], 1))
    selected, used_w = [], 0.0
    for p, rot, w, h in valid:
        if used_w + w <= space_w:
            selected.append((p, rot, w, h))
            used_w += w
    return selected


def _fill_one_plate_sp(remaining, plate_w, plate_h, values):
    spaces = [{"x": 0.0, "y": 0.0, "w": plate_w, "h": plate_h}]
    placed = []
    while spaces and remaining:
        spaces.sort(key=lambda s: -(s["w"] * s["h"]))
        space = spaces.pop(0)
        if space["w"] <= 0.5 or space["h"] <= 0.5:
            continue
        selected = _knapsack_select_sp(list(remaining.values()),
                                       space["w"], space["h"], values)
        if not selected:
            continue
        selected.sort(key=lambda x: -x[3])
        x, max_h = space["x"], 0.0
        for p, rot, w, h in selected:
            placed.append({"part": p, "x": x, "y": space["y"],
                           "w": w, "h": h, "rotation": rot})
            x += w
            max_h = max(max_h, h)
            remaining.pop(p.id, None)
        if space["h"] - max_h > 0.5:
            spaces.append({"x": space["x"], "y": space["y"] + max_h,
                           "w": space["w"], "h": space["h"] - max_h})
        if x < space["x"] + space["w"] - 0.5:
            spaces.append({"x": x, "y": space["y"],
                           "w": space["x"] + space["w"] - x, "h": max_h})
    plate_parts = []
    for pl in placed:
        p = pl["part"]
        p.x, p.y, p.rotation = pl["x"], pl["y"], pl["rotation"]
        plate_parts.append(p)
    return plate_parts


def _single_run_vch_sp(parts, plate_w, plate_h, values):
    remaining = {p.id: p for p in parts}
    solution = []
    while remaining:
        plate_parts = _fill_one_plate_sp(remaining, plate_w, plate_h, values)
        if not plate_parts:
            break
        solution.append(plate_parts)
        u = sum(p.pack_w() * p.pack_h() for p in plate_parts) / (plate_w * plate_h)
        m = max(len(plate_parts), 1)
        for pid in list(remaining.keys()):
            p = remaining[pid]
            values[pid] = 0.55 * values[pid] + 0.45 * ((p.w * p.h) ** 1.2) / (max(u, 0.1) * (m ** 0.5))
    return solution


def pack_vch_sp(parts, plate_w, plate_h, iterations=None):
    if not parts:
        return []
    if iterations is None:
        iterations = max(10, min(30, len(parts) * 2))
    values = {p.id: p.w * p.h for p in parts}
    best_solution, best_count = None, float("inf")
    for _ in range(iterations):
        work = _copy_parts(parts)
        sol = _single_run_vch_sp(work, plate_w, plate_h, values)
        if len(sol) < best_count:
            best_count, best_solution = len(sol), sol
            if best_count == 1:
                break
    if best_solution:
        id_map = {p.id: p for p in parts}
        for plate in best_solution:
            for i, part in enumerate(plate):
                orig = id_map.get(part.id)
                if orig is not None:
                    orig.x, orig.y, orig.rotation = part.x, part.y, part.rotation
                    plate[i] = orig
    return best_solution or []
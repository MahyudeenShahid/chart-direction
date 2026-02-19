# graph_direction.py
"""
v14 Fix: Component picker no longer rejects "big" charts.

Why you got ERROR (full_component blank):
- After bridging, the graph becomes one connected component whose bounding box can cover
  most of the image width/height.
- The old code rejected components with bbox >95% width AND >80% height (assuming "that's UI"),
  so it threw away the actual chart and returned nothing.

Fix:
- Only reject "huge blocks" when the component is ALSO DENSE (filled area), like a UI panel.
- For a chart line, bbox can be huge but density is low.

New rule:
  density = area / (bbox_w * bbox_h)
  reject huge only if (bbox_w > 0.95W and bbox_h > 0.80H and density > 0.18)

Everything else stays (ignore dotted line + bridge across it).

Outputs:
- full_edges_raw.png
- full_edges_clean.png
- full_edges_bridged.png
- full_component.png
- full_component_dilated.png
- full_traced.png
- original_with_roi.png
- zoom.png
- edges.png
- edges_traced.png
- traced.png
Prints: UP or DOWN
"""
import argparse
import sys
from dataclasses import dataclass
import os
import cv2
import numpy as np


@dataclass
class ROI:
    x0: int
    y0: int
    x1: int
    y1: int


def load_image(path: str) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img


def clamp_roi(roi: ROI, w: int, h: int) -> ROI:
    x0 = max(0, min(w - 1, roi.x0))
    y0 = max(0, min(h - 1, roi.y0))
    x1 = max(1, min(w, roi.x1))
    y1 = max(1, min(h, roi.y1))
    if x1 <= x0 or y1 <= y0:
        raise ValueError("ROI invalid")
    return ROI(x0, y0, x1, y1)


def canny_edges(bgr: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    return cv2.Canny(gray, 30, 120)


def remove_horizontal_artifacts_edges(edges: np.ndarray) -> np.ndarray:
    h, w = edges.shape[:2]
    mask = np.zeros((h, w), dtype=np.uint8)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=40,
                            minLineLength=max(20, w // 10), maxLineGap=14)
    if lines is None:
        return edges
    for (x1, y1, x2, y2) in lines[:, 0]:
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0:
            continue
        if abs(dy / dx) < 0.08:
            cv2.line(mask, (x1, y1), (x2, y2), 255, 3)  # thinner mask
    out = edges.copy()
    out[mask > 0] = 0
    return out


def bridge_gaps(edges_clean: np.ndarray) -> np.ndarray:
    bw = (edges_clean > 0).astype(np.uint8) * 255
    k_vert = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 9))
    bw = cv2.dilate(bw, k_vert, iterations=1)
    k_close = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 5))
    bw = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, k_close, iterations=1)
    return (bw > 0).astype(np.uint8) * 255


def pick_graph_component_from_edges(edges_for_cc: np.ndarray) -> np.ndarray:
    bw = (edges_for_cc > 0).astype(np.uint8) * 255
    num, labels, stats, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    if num <= 1:
        return np.zeros_like(bw)

    h, w = bw.shape[:2]
    best_i = -1
    best_score = -1.0

    for i in range(1, num):
        x, y, ww, hh, area = stats[i]
        if area < 160:
            continue
        x_span, y_span = ww, hh
        right_edge = x + ww

        # Reject baseline-ish
        if y_span <= 3 and x_span >= w * 0.20:
            continue

        # Reject huge FILLED blocks only (UI panels). Chart lines have low density.
        bbox_area = max(1, x_span * y_span)
        density = float(area) / float(bbox_area)
        if (x_span > w * 0.95) and (y_span > h * 0.80) and (density > 0.18):
            continue

        score = (x_span * y_span) + (right_edge * 1500)
        thickness = area / max(1.0, x_span)
        score /= (1.0 + 0.03 * thickness)

        # prefer low density (line-like) a bit
        score /= (1.0 + 1.5 * density)

        if score > best_score:
            best_score = score
            best_i = i

    out = np.zeros_like(bw)
    if best_i != -1:
        out[labels == best_i] = 255
    return out


def component_bounds(mask: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.where(mask > 0)
    if xs.size == 0:
        return -1, -1, -1, -1
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())


def trace_path_yx(mask: np.ndarray) -> np.ndarray:
    h, w = mask.shape[:2]
    y = np.full(w, np.nan, dtype=np.float32)
    for x in range(w):
        pts = np.where(mask[:, x] > 0)[0]
        if pts.size:
            y[x] = float(np.median(pts))
    valid = ~np.isnan(y)
    if valid.sum() < max(30, int(w * 0.10)):
        raise RuntimeError("Too few samples to trace the graph.")
    x_idx = np.arange(w)
    return np.interp(x_idx, x_idx[valid], y[valid]).astype(np.float32)


def extend_end_using_edges(edges: np.ndarray, y_pred: np.ndarray, x_end: int,
                           band_half_height: int = 22, max_gap: int = 18) -> int:
    h, w = edges.shape[:2]
    x = max(0, min(w - 1, x_end))
    last_hit = x
    gap = 0
    for x2 in range(x, w):
        yy = int(round(float(y_pred[min(x2, w - 1)])))
        y0 = max(0, yy - band_half_height)
        y1 = min(h, yy + band_half_height + 1)
        if np.any(edges[y0:y1, x2] > 0):
            last_hit = x2
            gap = 0
        else:
            gap += 1
            if gap > max_gap:
                break
    return int(last_hit)


def draw_trace_on_bgr(img_bgr: np.ndarray, y: np.ndarray, start_x: int, end_x: int) -> np.ndarray:
    out = img_bgr.copy()
    h, w = out.shape[:2]
    start_x = max(0, min(w - 2, start_x))
    end_x = max(start_x + 1, min(w - 1, end_x))
    pts = np.array([(x, int(round(float(y[x])))) for x in range(start_x, end_x + 1)], dtype=np.int32)
    pts[:, 1] = np.clip(pts[:, 1], 0, h - 1)
    cv2.polylines(out, [pts], False, (0, 0, 255), 2)
    return out


def smooth_1d(y: np.ndarray, win: int = 9) -> np.ndarray:
    win = max(3, int(win) | 1)
    k = np.ones(win, dtype=np.float32) / win
    pad = np.pad(y, (win // 2, win // 2), mode="edge")
    return np.convolve(pad, k, mode="valid").astype(np.float32)


def find_last_direction_change(y: np.ndarray, slope_thresh: float = 0.15) -> tuple[int, int]:
    y_s = smooth_1d(y, 9)
    dy = np.gradient(y_s).astype(np.float32)
    dy_s = smooth_1d(dy, 7)

    def d_to_dir(d):
        if abs(d) < slope_thresh:
            return 0
        return 1 if d < 0 else -1

    dirs = np.array([d_to_dir(d) for d in dy_s], dtype=np.int8)

    end_dir = 0
    for i in range(len(dirs) - 1, -1, -1):
        if dirs[i] != 0:
            end_dir = int(dirs[i])
            break
    if end_dir == 0:
        end_dir = 1 if y_s[-1] < y_s[max(0, len(y_s) - 10)] else -1

    start = 0
    for i in range(len(dirs) - 1, -1, -1):
        if dirs[i] == 0:
            continue
        if dirs[i] != end_dir:
            start = i + 1
            break
    start = max(0, min(len(y) - 2, start))
    return start, end_dir


def build_roi_at_graph_end(img: np.ndarray, comp_full: np.ndarray,
                           crop_y0: int, x0g: int, x1g: int, y0g: int, y1g: int,
                           last_w_frac_graph: float) -> ROI:
    H, W = img.shape[:2]
    graph_span = max(1, x1g - x0g)
    roi_w = int(last_w_frac_graph * graph_span)

    min_w = int(0.18 * W)
    max_w = int(0.45 * W)
    roi_w = max(min_w, min(max_w, roi_w))

    pad_r = max(14, int(W * 0.012))
    x1 = min(W, x1g + pad_r + 1)
    x0 = max(0, x1 - roi_w)

    pad_y = max(24, int(H * 0.03))
    y0_full = max(0, (y0g + crop_y0) - pad_y)
    y1_full = min(H, (y1g + crop_y0) + pad_y)

    min_h = int(0.45 * H)
    if (y1_full - y0_full) < min_h:
        center = (y0_full + y1_full) // 2
        y0_full = max(0, center - min_h // 2)
        y1_full = min(H, y0_full + min_h)

    return clamp_roi(ROI(x0, y0_full, x1, y1_full), W, H)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--outdir", default="outputs")
    ap.add_argument("--last-w-frac-graph", type=float, default=0.28)
    ap.add_argument("--full-y-margin-frac", type=float, default=0.02)
    args = ap.parse_args()

    img = load_image(args.image)
    H, W = img.shape[:2]
    os.makedirs(args.outdir, exist_ok=True)

    y_margin = int(H * max(0.0, min(0.12, args.full_y_margin_frac)))
    crop_y0 = y_margin
    crop_y1 = H - y_margin
    full_crop = img[crop_y0:crop_y1, :]

    full_edges_raw = canny_edges(full_crop)
    cv2.imwrite(os.path.join(args.outdir, "full_edges_raw.png"), full_edges_raw)

    full_edges_clean = remove_horizontal_artifacts_edges(full_edges_raw)
    cv2.imwrite(os.path.join(args.outdir, "full_edges_clean.png"), full_edges_clean)

    full_edges_bridged = bridge_gaps(full_edges_clean)
    cv2.imwrite(os.path.join(args.outdir, "full_edges_bridged.png"), full_edges_bridged)

    comp_full = pick_graph_component_from_edges(full_edges_bridged)
    cv2.imwrite(os.path.join(args.outdir, "full_component.png"), comp_full)

    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    comp_d = cv2.dilate(comp_full, k, iterations=1)
    cv2.imwrite(os.path.join(args.outdir, "full_component_dilated.png"), comp_d)

    x0g, x1g, y0g, y1g = component_bounds(comp_d)
    if x1g < 0:
        raise RuntimeError("Couldn't find the graph line on the full screenshot.")

    y_full = trace_path_yx(comp_d)

    x1g_ext = extend_end_using_edges(full_edges_clean, y_full, x1g, band_half_height=22, max_gap=18)
    x1g_ext = min(full_edges_clean.shape[1] - 1, max(x1g, x1g_ext))

    full_edges_bgr = cv2.cvtColor(full_edges_clean, cv2.COLOR_GRAY2BGR)
    full_traced = draw_trace_on_bgr(full_edges_bgr, y_full, x0g, x1g_ext)
    end_pt = (x1g_ext, int(round(float(y_full[min(x1g_ext, len(y_full) - 1)]))))
    cv2.circle(full_traced, end_pt, 6, (0, 0, 255), -1)
    cv2.putText(full_traced, "END", (max(0, x1g_ext - 40), max(20, end_pt[1] - 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(args.outdir, "full_traced.png"), full_traced)

    roi = build_roi_at_graph_end(img, comp_d, crop_y0, x0g, x1g_ext, y0g, y1g, args.last_w_frac_graph)
    original_box = img.copy()
    cv2.rectangle(original_box, (roi.x0, roi.y0), (roi.x1 - 1, roi.y1 - 1), (0, 0, 255), 2)
    cv2.imwrite(os.path.join(args.outdir, "original_with_roi.png"), original_box)

    roi_bgr = img[roi.y0:roi.y1, roi.x0:roi.x1].copy()
    zoom = cv2.resize(roi_bgr, None, fx=3.0, fy=3.0, interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(args.outdir, "zoom.png"), zoom)

    edges_zoom_raw = canny_edges(zoom)
    edges_zoom_clean = remove_horizontal_artifacts_edges(edges_zoom_raw)
    edges_zoom_bridged = bridge_gaps(edges_zoom_clean)
    cv2.imwrite(os.path.join(args.outdir, "edges.png"), edges_zoom_clean)

    comp_zoom = pick_graph_component_from_edges(edges_zoom_bridged)
    y_zoom = trace_path_yx(comp_zoom)

    start, end_dir = find_last_direction_change(y_zoom)
    direction = "UP" if end_dir > 0 else "DOWN"

    traced = draw_trace_on_bgr(zoom, y_zoom, start, len(y_zoom) - 1)
    cv2.putText(traced, f"Direction: {direction}", (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(args.outdir, "traced.png"), traced)

    edges_bgr = cv2.cvtColor(edges_zoom_clean, cv2.COLOR_GRAY2BGR)
    edges_traced = draw_trace_on_bgr(edges_bgr, y_zoom, start, len(y_zoom) - 1)
    cv2.putText(edges_traced, f"Direction: {direction}", (12, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.imwrite(os.path.join(args.outdir, "edges_traced.png"), edges_traced)

    print(direction)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

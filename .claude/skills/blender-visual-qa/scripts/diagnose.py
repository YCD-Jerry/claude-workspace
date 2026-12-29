"""Compare renders from render_views.py; write ONE sheet and a JSON verdict.

  python diagnose.py CUR_DIR --ref REF_DIR [--prev PREV_DIR] [--out DIR]

REF_DIR holds front.png, side.png ... (any subset of the view names). Either
 - renders of a reference model made with the same rig (has meta.json): compared as is, depth too
 - drawings or photos: masked, then aligned to the first round once; alignment is frozen in REF_DIR/align.json

Exit code 0 = PASS (or BASELINE without --prev)
          2 = FAIL: a view got worse, nothing improved, or no reference to judge by
          3 = REVIEW: judged views are fine, but a view without reference changed shape; look at it
"""
import argparse, json, os, sys

import cv2
import numpy as np

CELL = 256


def read(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        sys.exit("cannot read " + path)
    if im.dtype != np.uint8:
        im = (im / 257).astype(np.uint8)
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    return im


def flat(im):
    if im.shape[2] == 3:
        return im
    a = im[..., 3:] / 255.0
    return (im[..., :3] * a + 255 * (1 - a)).astype(np.uint8)


def mask_of(im):
    """Alpha if it carries information, else distance from the border colour, largest blobs, holes kept."""
    if im.shape[2] == 4 and im[..., 3].min() < 128:
        return im[..., 3] > 127
    bgr = im[..., :3]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    border = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    bg = np.median(border, axis=0)
    if np.percentile(np.linalg.norm(border - bg, axis=1), 80) > 12:
        sys.exit("reference background is not plain: cut it out to a transparent PNG first")
    diff = (np.linalg.norm(lab - bg, axis=2) > 12).astype(np.uint8)
    diff = cv2.morphologyEx(diff, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(diff)
    if n < 2:
        sys.exit("reference mask is empty")
    big = st[1:, cv2.CC_STAT_AREA].max()
    return np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > big * 0.01])


def iou(a, b):
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def warp(im, t, n, border=0, flag=cv2.INTER_LINEAR):
    s, tx, ty = t
    return cv2.warpAffine(im, np.float32([[s, 0, tx], [0, s, ty]]), (n, n), flags=flag,
                          borderMode=cv2.BORDER_CONSTANT, borderValue=border)


def align(ref, cur):
    """Uniform scale + shift maximising IoU. No rotation or stretch: those would hide real errors."""
    n = cur.shape[0]
    src = ref.astype(np.uint8)

    def box(m):
        ys, xs = np.where(m)
        return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    r, c = box(ref), box(cur)
    s = (c[3] - c[1]) / (r[3] - r[1])
    best = [s, (c[0] + c[2]) / 2 - s * (r[0] + r[2]) / 2, c[1] - s * r[1]]
    pivot = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)

    def score(t):
        return iou(warp(src, t, n, flag=cv2.INTER_NEAREST) > 0, cur)
    top, step = score(best), 8.0
    while step >= 0.5:
        moved = False
        for ds, dx, dy in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            s2 = best[0] * (1 + ds * step / n)
            t = [s2, best[1] + dx * step + (best[0] - s2) * pivot[0], best[2] + dy * step + (best[0] - s2) * pivot[1]]
            v = score(t)
            if v > top:
                top, best, moved = v, t, True
        if not moved:
            step /= 2
    return [float(x) for x in best]


def edge(m):
    m = m.astype(np.uint8)
    return (m - cv2.erode(m, np.ones((3, 3), np.uint8), borderValue=0)) > 0


def contour_dev(ref, cur):
    """Two-way contour distance: mean and 95th percentile, % of reference height."""
    er, ec = edge(ref), edge(cur)
    h = np.ptp(np.where(ref)[0]) + 1
    if not ec.any():
        return 100.0, 100.0
    dt = lambda e: cv2.distanceTransform((~e).astype(np.uint8), cv2.DIST_L2, 5)
    d = np.concatenate([dt(er)[ec], dt(ec)[er]])
    return float(d.mean() / h * 100), float(np.percentile(d, 95) / h * 100)


def label(im, text, y=16):
    cv2.putText(im, text, (6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 3, cv2.LINE_AA)
    cv2.putText(im, text, (6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    return im


def fit(im, text=""):
    f = cv2.INTER_AREA if im.shape[0] > CELL else cv2.INTER_NEAREST
    return label(cv2.resize(im, (CELL, CELL), interpolation=f), text)


BLANK = np.full((CELL, CELL, 3), 238, np.uint8)


def silhouette_map(ref, cur):
    out = np.full((*ref.shape, 3), 255, np.uint8)
    out[ref & cur] = (215, 215, 215)
    out[cur & ~ref] = (40, 40, 225)   # red: model sticks out, cut
    out[ref & ~cur] = (225, 110, 30)  # blue: model falls short, add
    return out


def depth_map(d, m, full):
    """Signed depth difference in % of span: red = nearer the camera (bulge), blue = farther (dent)."""
    out = np.full((*d.shape, 3), 255, np.uint8)
    t = np.clip(np.nan_to_num(d) / full, -1, 1)[..., None]
    red, blue, mid = np.array([40, 40, 225.]), np.array([225, 110, 30.]), np.array([225, 225, 225.])
    out[m] = np.where(t > 0, mid + (red - mid) * t, mid + (blue - mid) * -t)[m]
    return out


def regions(score, k):
    """Largest coherent deviation blobs; isolated 1 px contour noise is opened away."""
    b = cv2.morphologyEx((score > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(b)
    r = [(float(score[lb == i].sum()), st[i], lb == i) for i in range(1, n)]
    return sorted(r, key=lambda q: -q[0])[:k]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cur")
    p.add_argument("--ref", required=True)
    p.add_argument("--prev")
    p.add_argument("--out")
    p.add_argument("--crops", type=int, default=2)
    p.add_argument("--tol", type=float, default=0.005, help="IoU drop allowed per view")
    p.add_argument("--depth-tol", type=float, default=0.1, help="allowed rise of mean depth error, %% of span")
    a = p.parse_args()
    out = a.out or a.cur
    os.makedirs(out, exist_ok=True)

    meta = json.load(open(os.path.join(a.cur, "meta.json")))
    pmeta = json.load(open(os.path.join(a.prev, "meta.json"))) if a.prev else None
    if pmeta and pmeta["rig_hash"] != meta["rig_hash"]:
        sys.exit("FAIL: camera rig changed between rounds; scores are not comparable")
    rm = os.path.join(a.ref, "meta.json")
    ref3d = os.path.exists(rm)
    if ref3d and json.load(open(rm))["rig_hash"] != meta["rig_hash"]:
        sys.exit("FAIL: reference was rendered with a different rig")
    af = os.path.join(a.ref, "align.json")
    frozen = json.load(open(af)) if os.path.exists(af) else {}
    span = meta["span"]

    rows, cands, res, fails, better, unjudged = [], [], {}, [], False, []
    for v in meta["views"]:
        cim = read(os.path.join(a.cur, v + ".png"))
        cz = np.load(os.path.join(a.cur, v + ".npz"))
        cm, n = mask_of(cim), cim.shape[0]
        pim = pm = pz = None
        if a.prev:
            pim = read(os.path.join(a.prev, v + ".png"))
            pm, pz = mask_of(pim), np.load(os.path.join(a.prev, v + ".npz"))
        rp = next((q for q in (os.path.join(a.ref, v + e) for e in (".png", ".jpg", ".jpeg", ".webp")) if os.path.exists(q)), None)
        row = [BLANK.copy(), fit(flat(pim), v + " before") if a.prev else BLANK.copy(), fit(flat(cim), v + " after")]
        r = res[v] = {}

        if not rp:
            unjudged.append(v)
            row[0] = label(row[0], v + ": no reference")
            sil = BLANK.copy()
        else:
            rim = read(rp)
            rmask = mask_of(rim)
            if not ref3d:
                if v not in frozen:
                    # fit to the earliest round available, so later progress is not absorbed by the fit
                    frozen[v] = {"rig": meta["rig_hash"], "t": align(rmask, pm if a.prev else cm)}
                    json.dump(frozen, open(af, "w"), indent=1)
                if frozen[v]["rig"] != meta["rig_hash"]:
                    sys.exit("FAIL: align.json belongs to another rig; delete it and start from round 0")
                t = frozen[v]["t"]
                rimw = warp(flat(rim), t, n, (255, 255, 255))
                rmask = warp(rmask.astype(np.uint8), t, n, flag=cv2.INTER_NEAREST) > 0
            else:
                rimw = flat(rim)
            r["iou"] = round(iou(rmask, cm), 4)
            r["contour_mean"], r["contour_p95"] = (round(x, 2) for x in contour_dev(rmask, cm))
            if a.prev:
                r["iou_before"] = round(iou(rmask, pm), 4)
                d = r["iou"] - r["iou_before"]
                better |= d > 0.001
                if d < -a.tol:
                    fails.append(f"{v}: IoU {r['iou_before']} -> {r['iou']}")
            row[0] = fit(rimw, v + " ref")
            sil = fit(silhouette_map(rmask, cm), f"IoU {r['iou']:.3f}  p95 {r['contour_p95']:.1f}%")
            for s, st, m in regions((rmask ^ cm).astype(np.float32), a.crops):
                kind = "sticks out" if (m & cm).sum() > (m & rmask).sum() else "falls short"
                cands.append((s, v, st, m, kind, cz, pim, cim, rmask, edge(rmask)))
        row.append(sil)

        dep = BLANK.copy()
        if ref3d and rp:
            rz = np.load(os.path.join(a.ref, v + ".npz"))
            err = lambda z: (rz["depth"] - z["depth"]) / span * 100
            d = err(cz)
            both = ~np.isnan(d)
            r["depth_err"] = round(float(np.abs(d[both]).mean()), 3) if both.any() else None
            if a.prev and both.any():
                dp = err(pz)
                q = ~np.isnan(dp) & both  # same pixels, so silhouette growth does not skew the comparison
                if q.any():
                    b0, b1 = float(np.abs(dp[q]).mean()), float(np.abs(d[q]).mean())
                    r["depth_err_before"], r["depth_err_shared"] = round(b0, 3), round(b1, 3)
                    better |= b1 < b0 - 0.02
                    if b1 > b0 + a.depth_tol:
                        fails.append(f"{v}: depth error {b0:.2f}% -> {b1:.2f}% of span")
            dep = fit(depth_map(d, both, 3), f"depth vs ref {r['depth_err']}%")
            dd = np.where(both & (np.abs(np.nan_to_num(d)) > 1), np.abs(np.nan_to_num(d)) / 3, 0).astype(np.float32)
            dd = np.minimum(dd, 1)
            for s, st, m in regions(dd, a.crops):
                kind = "bulge" if np.nanmean(d[m]) > 0 else "dent"
                cands.append((s, v, st, m, kind, cz, pim, cim, rmask, edge(rmask)))
        elif a.prev:
            d = (pz["depth"] - cz["depth"]) / span * 100
            both = ~np.isnan(d)
            r["iou_vs_before"] = round(iou(pm, cm), 4)
            r["depth_changed_pct"] = round(float((np.abs(d[both]) > 0.2).mean() * 100), 1) if both.any() else None
            dep = fit(depth_map(d, both, 3), f"depth change, {r['depth_changed_pct']}% of px")
        row.append(dep)
        rows.append(np.hstack(row))

    # worst regions, traced back to object and world position so the fix can be aimed
    cands.sort(key=lambda q: -q[0])
    worst, strip = [], []
    for s, v, st, m, kind, cz, pim, cim, rmask, redge in cands[:a.crops]:
        ys, xs = np.where(cz["idx"] >= 0)
        cy, cx = np.argwhere(m).mean(axis=0)
        i = np.argmin((ys - cy) ** 2 + (xs - cx) ** 2)
        obj = meta["objects"][cz["idx"][ys[i], xs[i]]]
        pos = [round(float(q), 3) for q in cz["xyz"][ys[i], xs[i]]]
        worst.append({"view": v, "kind": kind, "object": obj, "world_xyz": pos, "area_px": int(st[4])})
        n = cim.shape[0]
        side = int(min(n, max(st[2], st[3], n // 8) * 1.6))
        x0 = int(np.clip(st[0] + st[2] / 2 - side / 2, 0, n - side))
        y0 = int(np.clip(st[1] + st[3] / 2 - side / 2, 0, n - side))
        pair = []
        for im, t in ((pim, "before"), (cim, "after")):
            if im is None:
                continue
            c = flat(im).copy()
            c[redge] = (60, 170, 0)
            pair.append(fit(c[y0:y0 + side, x0:x0 + side], f"#{len(worst)} {v} {t}"))
        label(pair[-1], f"{kind}: {obj}"[:34], CELL - 8)
        strip += pair
    width = 5
    while strip and len(strip) % width:
        strip.append(BLANK.copy())
    for i in range(0, len(strip), width):
        rows.append(np.hstack(strip[i:i + width]))
    sheet = os.path.join(out, "sheet.png")
    cv2.imwrite(sheet, np.vstack(rows))

    if pmeta:
        for k in ("intersections", "open_edges"):
            for name, c in meta[k].items():
                old = pmeta[k].get(name, 0)
                if c > old * 1.2 + 4:
                    fails.append(f"{k}: {name} {old} -> {c}")
    judged = [v for v in res if "iou" in res[v]]
    if not judged:
        fails.append("no view has a reference")
    elif a.prev and not better:
        fails.append("no measurable improvement")
    review = [v for v in unjudged if a.prev and (res[v]["iou_vs_before"] < 1 - a.tol or (res[v]["depth_changed_pct"] or 0) > 2)]
    verdict = "FAIL" if fails else "REVIEW" if review else "PASS" if a.prev else "BASELINE"
    rep = {"verdict": verdict, "fails": fails, "review_views": review, "unjudged_views": unjudged, "views": res, "worst": worst,
           "intersections": meta["intersections"], "open_edges": meta["open_edges"], "sheet": sheet}
    json.dump(rep, open(os.path.join(out, "report.json"), "w"), indent=1)
    print(verdict)
    for f in fails:
        print("  !", f)
    for v, r in res.items():
        print(f"  {v:8}", "  ".join(f"{k}={x}" for k, x in r.items()) or "no reference")
    for i, w in enumerate(worst, 1):
        print(f"  #{i} {w['view']} {w['kind']} near {w['object']} at {w['world_xyz']}")
    if review:
        print("  changed shape with no reference, look at them:", ", ".join(review))
    print("  sheet:", sheet)
    sys.exit(2 if fails else 3 if review else 0)


main()

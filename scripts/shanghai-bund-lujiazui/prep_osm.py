"""OSM (Overpass JSON, `out body geom`) -> data/scene.json: footprints in metres, heights, water, roads.
Usage: python prep_osm.py osm_raw.json data/scene.json
Frame: metres, Z up, +X east, +Y north, origin = ORIGIN (on the Huangpu between the Bund and Lujiazui)."""
import json, math, sys
from shapely.geometry import Polygon, LineString, box, MultiPolygon
from shapely.ops import polygonize, unary_union

BBOX = (31.228, 121.480, 31.247, 121.512)  # S, W, N, E
ORIGIN = (31.2380, 121.4950)
KX = 111320 * math.cos(math.radians(ORIGIN[0])); KY = 110574
LEVEL_M, DEFAULT_M = 3.3, 10.0

def xy(p): return ((p["lon"] - ORIGIN[1]) * KX, (p["lat"] - ORIGIN[0]) * KY)
def num(s):
    try: return float(str(s).replace("m", "").split()[0])
    except Exception: return None
def polys(e):
    if e["type"] == "way":
        g = [xy(p) for p in e.get("geometry", [])]
        return [Polygon(g)] if len(g) >= 4 and g[0] == g[-1] else []
    lines = [LineString([xy(p) for p in m["geometry"]]) for m in e.get("members", [])
             if m.get("role") != "inner" and len(m.get("geometry", [])) >= 2]
    return list(polygonize(unary_union(lines))) if lines else []
def ring(p, tol=0.3):
    p = p.simplify(tol)
    return [[round(x, 2), round(y, 2)] for x, y in p.exterior.coords[:-1]]
def flat(g):
    if g.is_empty: return []
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 1]

els = json.load(open(sys.argv[1]))["elements"]
clip = box((BBOX[1]-ORIGIN[1])*KX, (BBOX[0]-ORIGIN[0])*KY, (BBOX[3]-ORIGIN[1])*KX, (BBOX[2]-ORIGIN[0])*KY)
parts, wholes, water, roads = [], [], [], []
for e in els:
    t = e.get("tags", {})
    if "building:part" in t or "building" in t:
        h, lv = num(t.get("height")), num(t.get("building:levels"))
        src = "height" if h else "levels" if lv else "default"
        h = h or (lv * LEVEL_M if lv else DEFAULT_M)
        mh = num(t.get("min_height")) or (num(t.get("building:min_level")) or 0) * LEVEL_M
        for p in polys(e):
            if not p.is_valid: p = p.buffer(0)
            for q in flat(p):
                rec = dict(poly=q, h=round(h, 1), min_h=round(mh, 1), src=src,
                           name=t.get("name:en") or t.get("name") or "", id=e["id"])
                (parts if "building:part" in t else wholes).append(rec)
    elif t.get("natural") == "water" or t.get("waterway") == "riverbank":
        for p in polys(e):
            water += flat(p.buffer(0).intersection(clip))
    elif "highway" in t and e["type"] == "way":
        k = t["highway"]
        w = {"motorway": 16, "trunk": 16, "primary": 14, "secondary": 11, "tertiary": 9,
             "residential": 6, "unclassified": 6, "pedestrian": 5}.get(k.replace("_link", ""))
        if w and t.get("tunnel") != "yes" and len(e.get("geometry", [])) >= 2:
            roads += [dict(w=w, pts=ring(Polygon(LineString([xy(p) for p in e["geometry"]]).buffer(w / 2, cap_style=2).exterior), 0.5))]
# an outline that has parts inside is replaced by its parts
out = []
for b in wholes:
    if any(b["poly"].contains(p["poly"].representative_point()) for p in parts): continue
    out.append(b)
out += parts
blds = [dict(ring=ring(b["poly"]), h=b["h"], min_h=b["min_h"], src=b["src"], name=b["name"], id=b["id"]) for b in out]
blds = [b for b in blds if len(b["ring"]) >= 3]
W = unary_union(water)
scene = dict(origin_latlon=ORIGIN, bbox=BBOX, extent=[round(v, 1) for v in clip.bounds],
             attribution="Map data (c) OpenStreetMap contributors, ODbL 1.0",
             buildings=blds, water=[ring(p, 1.0) for p in flat(W)], roads=roads)
json.dump(scene, open(sys.argv[2], "w"), separators=(",", ":"), ensure_ascii=False)
n = lambda s: sum(b["src"] == s for b in blds)
print(len(blds), "solids | height:", n("height"), "levels:", n("levels"), "default:", n("default"),
      "| water polys", len(scene["water"]), "| roads", len(roads))

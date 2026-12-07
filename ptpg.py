"""
Pure-Python PTPG pattern math (no bpy), kept identical to the Foundry module
tui-vtt (src/Pattern/geometry.js + generator.js) so patterns generated here are
recognised there.

Conventions
- All lengths in millimetres.
- "Screen frame": x right, y DOWN, seen from above the table. This is what the
  touch screen reports and what the Foundry module stores. Blender's top view has
  y UP, so Blender (x, y) = screen (x, -y).
- A pattern is a feature vector (a, b, c) = (|v0v1|, |v1v2|, |v2v0|) of the
  vertices sorted with the same rule as the module. Vertex 0 is the "front" leg.
"""
import math
import random

DEFAULTS = dict(
    base_diameter=50.0,   # carrier disc diameter
    leg_diameter=5.0,     # conductive leg diameter
    margin=1.0,           # leg edge to base edge
    min_side=12.0,        # l_min: legs closer than this merge into one touch
    max_side=50.0,        # l_max (also limited by the base)
    distance=6.0,         # r: min feature distance between two patterns
    min_side_std=3.0,     # sigma: no near-equilateral triangles (ambiguous rotation)
    min_angle=20.0,       # no sliver triangles (legs nearly in one line)
    optimize=True,        # PTPG constraint (e): no near-right triangles
    pitch=4.0,            # electrode pitch for constraint (e)
    attempts=30,          # k in Algorithm 1
    runs=10,              # keep the best of several random runs
)


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def centroid(points):
    n = len(points)
    return (sum(p[0] for p in points) / n, sum(p[1] for p in points) / n)


def sort_ccw(points):
    """Same rule as geometry.js sortCCW (screen frame)."""
    a, b, c = points
    cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    order = [0, 1, 2] if cross >= 0 else [0, 2, 1]
    return [points[i] for i in order]


def side_lengths(sorted_pts):
    return [dist(sorted_pts[0], sorted_pts[1]), dist(sorted_pts[1], sorted_pts[2]), dist(sorted_pts[2], sorted_pts[0])]


def feature_distance(f, g):
    """Paper eq. (1): min L2 distance over the three cyclic arrangements."""
    best = float("inf")
    for s in range(3):
        d = math.sqrt(sum((f[(k + s) % 3] - g[k]) ** 2 for k in range(3)))
        best = min(best, d)
    return best


def template_from_sides(sides):
    """Vertices (screen frame, centred, sorted) for a side triple. Port of templateFromSides()."""
    a, b, c = sides
    v0, v1 = (0.0, 0.0), (a, 0.0)
    x = (a * a + c * c - b * b) / (2 * a)
    y = math.sqrt(max(0.0, c * c - x * x))
    pts = sort_ccw([v0, v1, (x, y)])
    cx, cy = centroid(pts)
    return [(p[0] - cx, p[1] - cy) for p in pts]


def interior_angles(sides):
    a, b, c = sides

    def ang(opp, s1, s2):
        v = (s1 * s1 + s2 * s2 - opp * opp) / (2 * s1 * s2)
        return math.degrees(math.acos(max(-1.0, min(1.0, v))))
    return [ang(b, a, c), ang(c, a, b), ang(a, b, c)]


def min_altitude_foot_segment(vertices):
    """PTPG constraint (e): smallest of AF, BF, BD, CD, AE, CE."""
    m = float("inf")
    for i in range(3):
        p, a, b = vertices[i], vertices[(i + 1) % 3], vertices[(i + 2) % 3]
        abx, aby = b[0] - a[0], b[1] - a[1]
        l2 = abx * abx + aby * aby
        t = ((p[0] - a[0]) * abx + (p[1] - a[1]) * aby) / l2
        l = math.sqrt(l2)
        m = min(m, abs(t * l), abs((1 - t) * l))
    return m


def _std(v):
    m = sum(v) / len(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / len(v))


def max_side_for_base(o):
    return o["base_diameter"] - o["leg_diameter"] - 2 * o["margin"]


def fits_base(vertices, o):
    r = o["base_diameter"] / 2 - o["leg_diameter"] / 2 - o["margin"]
    return all(math.hypot(*v) <= r for v in vertices)


def check(f, o):
    """Returns a list of violated constraints (empty = ok)."""
    a, b, c = f
    bad = []
    if min(f) < o["min_side"]:
        bad.append("min_side")
    if max(f) > min(o["max_side"], max_side_for_base(o)):
        bad.append("max_side")
    if a + b <= c or b + c <= a or a + c <= b:
        return bad + ["triangle"]
    if _std(f) < o["min_side_std"]:
        bad.append("equilateral")
    if o.get("min_angle") and min(interior_angles(f)) < o["min_angle"]:
        bad.append("sliver")
    verts = template_from_sides(f)
    if o.get("optimize") and min_altitude_foot_segment(verts) <= o["pitch"] + o["leg_diameter"]:
        bad.append("right_angle")
    if not fits_base(verts, o):
        bad.append("base")
    return bad


def _random_in_shell(center, r, rnd):
    u = rnd.random() * 2 - 1
    phi = rnd.random() * 2 * math.pi
    s = math.sqrt(1 - u * u)
    rad = r * (1 + rnd.random())
    return [center[0] + rad * s * math.cos(phi), center[1] + rad * s * math.sin(phi), center[2] + rad * u]


def _far_enough(f, samples, r):
    return all(feature_distance(f, s) >= r for s in samples)


def _sample_once(o, existing, rnd):
    lo, hi = o["min_side"], min(o["max_side"], max_side_for_base(o))
    samples = []
    active = []
    cyc = lambda f: [f, [f[1], f[2], f[0]], [f[2], f[0], f[1]]]
    # seed: existing patterns are fixed samples, they only constrain the new ones
    for e in existing:
        active.extend(cyc(list(e)))
    for _ in range(20000):
        f = [lo + rnd.random() * (hi - lo) for _ in range(3)]
        if not check(f, o) and _far_enough(f, list(existing), o["distance"]):
            samples.append(f)
            active.extend(cyc(f))
            break
    while active:
        i = rnd.randrange(len(active))
        fi = active[i]
        for _ in range(o["attempts"]):
            fk = _random_in_shell(fi, o["distance"], rnd)
            if check(fk, o) or not _far_enough(fk, samples + list(existing), o["distance"]):
                continue
            samples.append(fk)
            active.extend(cyc(fk))
            break
        else:
            active.pop(i)
    return samples


def generate(options=None, existing=(), seed=None):
    """PTPG Algorithm 1. Returns new side triples (rounded to 0.1 mm), smallest first."""
    o = dict(DEFAULTS, **(options or {}))
    rnd = random.Random(seed)
    best = []
    for _ in range(max(1, o["runs"])):
        s = _sample_once(o, existing, rnd)
        if len(s) > len(best):
            best = s
    out = []
    for f in best:
        f = [round(x, 1) for x in f]
        if not check(f, o):
            out.append(f)
    return sorted(out, key=sum)


def best_single(options=None, existing=(), seed=None, tries=20000):
    """One new pattern that is as far as possible from all existing ones (maximin)."""
    o = dict(DEFAULTS, **(options or {}))
    rnd = random.Random(seed)
    lo, hi = o["min_side"], min(o["max_side"], max_side_for_base(o))
    best, best_d = None, -1.0
    for _ in range(tries):
        f = [round(lo + rnd.random() * (hi - lo), 1) for _ in range(3)]
        if check(f, o):
            continue
        d = min((feature_distance(f, e) for e in existing), default=float("inf"))
        if d > best_d:
            best, best_d = f, d
            if d == float("inf"):
                break
    if best is None:
        return None, 0.0
    return best, best_d


def foundry_pattern(pid, sides, name="", tolerance=None, distance=6.0):
    """Entry for the tui-vtt `patternSetup` setting (same format as the module)."""
    verts = template_from_sides(sides)
    return {
        "id": pid,
        "name": name,
        "vertices": [{"x": round(v[0], 3), "y": round(v[1], 3)} for v in verts],
        "sides": [round(s, 3) for s in side_lengths(verts)],
        "tolerance": tolerance if tolerance is not None else max(1.5, round(distance * 0.4, 1)),
        "rotationOffset": 0,
        "jitter": 0,
        "source": "blender",
    }

"""Statements of the SkyServer log on the photometric table of the Sloan survey, reduced to boxes. Nothing but the statement is read; conditions that are no limits on a known attribute are counted, not kept."""
import math
import logging
import sqlglot
from sqlglot import exp

logging.getLogger("sqlglot").setLevel(logging.CRITICAL)
INF = float("inf")
PHOTO = {"photoobj", "photoobjall", "photoprimary", "phototag", "photosecondary", "star", "galaxy", "starphoto", "galaxytag", "startag", "sky", "unknown"}
BANDS = "ugriz"
COLUMNS = {"ra": "ra", "dec": "dec", "type": "type", "clean": "clean", "petrorad_r": "petroRad_r", "extinction_r": "extinction_r", "mode": "mode", "field": "field", "run": "run", "camcol": "camcol"}
for b in BANDS:
    COLUMNS.update({b: b, "modelmag_" + b: b, "psfmag_" + b: "psf_" + b, "petromag_" + b: "petro_" + b, "dered_" + b: "dered_" + b, "cmodelmag_" + b: "cmodel_" + b, "fibermag_" + b: "fiber_" + b})
CONES = {"fgetnearbyobjeq", "fgetnearestobjeq", "fgetnearbyobjalleq", "fgetnearestobjalleq", "fgetnearbyobjxyz"}
RECTS = {"fgetobjfromrecteq", "fgetobjfromrect"}
FLIP = {exp.GT: exp.LT, exp.GTE: exp.LTE, exp.LT: exp.GT, exp.LTE: exp.GTE, exp.EQ: exp.EQ}


def number(e):
    if isinstance(e, exp.Paren):
        return number(e.this)
    if isinstance(e, exp.Neg):
        v = number(e.this)
        return None if v is None else -v
    if isinstance(e, exp.Literal):
        try:
            return float(e.this)
        except ValueError:
            return None
    if isinstance(e, (exp.Add, exp.Sub, exp.Mul, exp.Div)):
        a, b = number(e.this), number(e.expression)
        if a is None or b is None or (isinstance(e, exp.Div) and b == 0):
            return None
        return {exp.Add: a + b, exp.Sub: a - b, exp.Mul: a * b}.get(type(e), a / b if isinstance(e, exp.Div) else None)
    if isinstance(e, (exp.Anonymous, exp.Column)) and e.name.lower() in ("star", "galaxy"):
        return None
    return None


def cone(ra, dec, minutes):
    d = abs(minutes) / 60
    c = max(math.cos(math.radians(min(89.9, abs(dec) + d))), 1e-3)
    return {"ra": (max(0.0, ra - d / c), min(360.0, ra + d / c)), "dec": (max(-90.0, dec - d), min(90.0, dec + d))}


def meet(box, name, lo, hi):
    a, b = box.get(name, (-INF, INF))
    box[name] = (max(a, lo), min(b, hi))


def read(sql):
    """(kind, box, number of other conditions); kind 'box' if at least one known attribute of the photometric table is limited"""
    try:
        tree = sqlglot.parse_one(sql, read="tsql")
    except Exception:
        return "not parsed", None, 0
    S = tree if isinstance(tree, exp.Select) else tree.find(exp.Select) if tree else None
    if S is None:
        return "no select", None, 0
    alias, functions, tables, inner = set(), [], 0, 0
    for t in [S.args.get("from")] + list(S.args.get("joins") or []):
        x = t.this if t is not None else None
        if x is None:
            continue
        tables += 1
        if isinstance(x, exp.Table):
            f = x.this
            if isinstance(f, (exp.Anonymous, exp.Func)):
                functions.append(f)
            elif x.name.lower() in PHOTO:
                alias.add((x.alias or x.name).lower())
        elif isinstance(x, exp.Subquery):
            inner += 1
        elif isinstance(x, (exp.Anonymous, exp.Func)):
            functions.append(x)
    box, other = {}, 0
    for f in functions:
        name, v = (f.name or "").lower(), [number(a) for a in f.expressions]
        if name in CONES and "xyz" not in name and len(v) >= 3 and None not in v[:3]:
            for k, (a, b) in cone(*v[:3]).items():
                meet(box, k, a, b)
            alias = alias or {"the function"}
        elif name in RECTS and len(v) >= 4 and None not in v[:4]:
            r1, d1, r2, d2 = v[:4] if name.endswith("eq") else (v[0], v[2], v[1], v[3])
            meet(box, "ra", min(r1, r2), max(r1, r2)), meet(box, "dec", min(d1, d2), max(d1, d2))
            alias = alias or {"the function"}
        else:
            other += 1
    if not alias:
        return ("inner select" if inner else "another table"), None, other

    def column(e):
        """known attribute of an expression: a column, or the difference of two magnitudes of one kind"""
        while isinstance(e, exp.Paren):
            e = e.this
        if isinstance(e, exp.Column):
            t = e.table.lower()
            if (t and t in alias) or (not t and tables == 1):
                return COLUMNS.get(e.name.lower())
        if isinstance(e, exp.Sub):
            a, b = column(e.this), column(e.expression)
            if a and b and a[-1] in BANDS and b[-1] in BANDS and a[:-1] == b[:-1] and a != b:
                return a + "-" + b[-1]
        return None

    todo = [S.args["where"].this] if S.args.get("where") else []
    todo += [j.args["on"] for j in S.args.get("joins") or [] if j.args.get("on") is not None]
    while todo:
        e = todo.pop()
        while isinstance(e, exp.Paren):
            e = e.this
        if isinstance(e, exp.And):
            todo += [e.this, e.expression]
            continue
        if isinstance(e, exp.Between):
            c, a, b = column(e.this), number(e.args["low"]), number(e.args["high"])
            if c and a is not None and b is not None:
                meet(box, c, a, b)
                continue
        elif type(e) in FLIP:
            for x, y, op in ((e.this, e.expression, type(e)), (e.expression, e.this, FLIP[type(e)])):
                c, v = column(x), number(y)
                if c and v is not None:
                    meet(box, c, -INF if op in (exp.LT, exp.LTE) else v, INF if op in (exp.GT, exp.GTE) else v)
                    break
            else:
                other += 1
            continue
        elif isinstance(e, exp.In) and column(e.this) and e.expressions and all(number(v) is not None for v in e.expressions):
            v = [number(v) for v in e.expressions]
            meet(box, column(e.this), min(v), max(v))
            continue
        other += 1
    if any(a > b for a, b in box.values()):
        return "empty", None, other
    return ("box" if box else "no known limit"), box or None, other

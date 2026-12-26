"""Second log and table: queries that programmers wrote on the public Stack Exchange Data Explorer (collection SEDE, Hazoom et al. 2021), and the posts of Stack Overflow.
query_boxes(sql, created) finds every scan of the table Posts in a query and the constant limits on its attributes; ids are left out, because the site of a query is not recorded."""
import datetime as dt, math, re
import numpy as np

DAY0 = dt.datetime(2008, 1, 1)
DATES = ("creationdate", "lastactivitydate", "lasteditdate", "closeddate")
NUMBERS = ("posttypeid", "score", "viewcount", "answercount", "commentcount", "favoritecount")
ATTRIBUTES = NUMBERS + DATES
INF = float("inf")
UNSET = "@value_not_set"
_OTHER = dict(                                                       # columns of the other tables that could be meant by a name without a table
    users="id reputation creationdate displayname lastaccessdate websiteurl location aboutme views upvotes downvotes profileimageurl emailhash accountid",
    comments="id postid score text creationdate userdisplayname userid contentlicense", votes="id postid votetypeid userid creationdate bountyamount",
    badges="id userid name date class tagbased", posthistory="id posthistorytypeid postid revisionguid creationdate userid userdisplayname comment text contentlicense",
    postlinks="id creationdate postid relatedpostid linktypeid", tags="id tagname count excerptpostid wikipostid ismoderatoronly isrequired", posttags="postid tagid",
    posttypes="id name", closereasontypes="id name description", posthistorytypes="id name", votetypes="id name", tagsynonyms="id sourcetagname targettagname creationdate owneruserid autorenamecount lastautorename score approvedbyuserid approvaldate",
    suggestededits="id postid creationdate approvaldate rejectiondate owneruserid comment text title tags revisionguid", reviewtasks="id reviewtasktypeid creationdate deletiondate reviewtaskstateid postid suggestededitid completedbyreviewtaskid",
    postfeedback="id postid isanonymous votetypeid creationdate", pendingflags="id flagtypeid postid creationdate closereasontypeid")
_OTHER = {k: set(v.split()) for k, v in _OTHER.items()}
_PARAM = re.compile(r"##\s*([\w ]+?)\s*(?::\s*(\w+))?\s*(?:\?([^#\n]*))?##")
_NOW = {"getdate", "getutcdate", "sysdatetime", "sysutcdatetime", "current_timestamp"}
_FORMATS = ("%Y-%m-%d", "%Y%m%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d", "%m/%d/%Y", "%m-%d-%Y", "%d %b %Y", "%b %d %Y", "%b %d, %Y", "%B %d, %Y", "%B %d %Y", "%d %B %Y", "%d-%b-%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%SZ", "%Y")


def _day(s):
    for f in _FORMATS:
        try:
            return (dt.datetime.strptime(s.strip().rstrip("Z") if "T" in s else s.strip(), f) - DAY0).total_seconds() / 86400
        except ValueError:
            pass
    return None


def prepare(sql):
    """comments out, defaults of the parameters in; returns (text, is a parameter without a value left)"""
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"--[^\n]*", " ", sql)
    default = {}
    for m in _PARAM.finditer(sql):
        if m.group(3) is not None and m.group(3).strip() != "":
            default.setdefault(m.group(1).lower(), m.group(3).strip())

    def put(m):
        v = default.get(m.group(1).lower())
        if v is None:
            return UNSET
        quoted = sql[:m.start()].count("'") % 2 == 1
        plain = v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "'\"" else v
        return plain if quoted or re.fullmatch(r"[-+]?\d+(\.\d+)?", plain) else "'" + plain.replace("'", "") + "'"
    out = _PARAM.sub(put, sql)
    return out, UNSET in out


def _parts(s):
    """split at the commas that stand outside of brackets and quotes"""
    out, depth, quote, last = [], 0, False, 0
    for i, c in enumerate(s):
        if c == "'":
            quote = not quote
        elif not quote:
            depth += (c == "(") - (c == ")")
            if c == "," and depth == 0:
                out.append(s[last:i])
                last = i + 1
    return out + [s[last:]]


class _Reader:
    def __init__(self, created):
        import sqlglot
        from sqlglot import exp
        self.g, self.x, self.now, self.var = sqlglot, exp, (created - DAY0).total_seconds() / 86400, {}

    def parse(self, text):
        return self.g.parse(text, read="tsql", error_level=self.g.ErrorLevel.IGNORE)

    def variables(self, sql):
        """DECLARE and SET with constants; returns the text without them"""
        stop = r"(?=;|\n\s*\n|\b(?:select|with|set|declare|if|create|insert|update|delete|while|begin|print|go|drop)\b|\Z)"
        def note(name, text):
            try:
                self.var[name.lower()] = self.value(self.g.parse_one(text, read="tsql"))
            except Exception:
                self.var[name.lower()] = None

        def declare(m):
            for a in _parts(m.group(1)):
                z = re.match(r"(?s)\s*@(\w+)\s+(?:as\s+)?\w+\s*(?:\([^)]*\))?\s*(?:=\s*(.+?)\s*)?$", a)
                if z and z.group(2):
                    note(z.group(1), z.group(2))
            return " "

        def set_(m):
            note(m.group(1), m.group(2))
            return " "
        for m in re.finditer(r"(?is)\b(?:declare\b(.*?)|set\s+@(\w+)\s*=\s*(.+?))" + stop, sql):
            declare(m) if m.group(1) is not None else note(m.group(2), m.group(3))
        sql = re.sub(r"(?is)\bdeclare\b(.*?)" + stop, " ", sql)
        sql = re.sub(r"(?is)\bset\s+@\w+\s*=\s*.+?" + stop, " ", sql)
        return re.sub(r"(?im)^\s*(?:set\s+\w+\s+\w+|print\b[^\n]*|use\s+\S+|go)\s*;?\s*$", " ", sql)

    def value(self, e):
        """number, ('day', days since 2008), text, UNSET, or None if it is not a constant"""
        x = self.x
        if e is None:
            return None
        if isinstance(e, (x.Paren, x.Alias)):
            return self.value(e.this)
        if isinstance(e, x.Literal):
            return (UNSET if UNSET in e.this else e.this) if e.is_string else float(e.this)
        if isinstance(e, x.Parameter):
            n = (e.name or e.this.name).lower()
            return UNSET if "@" + n == UNSET else self.var.get(n)
        if isinstance(e, x.Neg):
            v = self.value(e.this)
            return -v if isinstance(v, float) else UNSET if v == UNSET else None
        if isinstance(e, (x.CurrentTimestamp, x.CurrentDate, x.CurrentDatetime)) or (isinstance(e, x.Anonymous) and e.name.lower() in _NOW):
            return ("day", self.now)
        if isinstance(e, (x.Cast, x.Convert, x.TryCast)):
            t, v = (e.args.get("to") or e.this), self.value(e.expression if isinstance(e, x.Convert) else e.this)
            kind = t.sql().lower() if t is not None else ""
            if v is None or v == UNSET:
                return v
            if "date" in kind or "time" in kind:
                v = self.day(v)
                return None if v is None or v == UNSET else ("day", math.floor(v) if kind.strip() == "date" else v)
            if isinstance(v, str) and ("int" in kind or "num" in kind or "dec" in kind or "float" in kind):
                try:
                    return float(v)
                except ValueError:
                    return None
            return v
        if isinstance(e, (x.TsOrDsToDate, x.StrToTime, x.TimeStrToTime, x.TsOrDsToTimestamp)):
            return self.value(e.this)
        if isinstance(e, (x.DateAdd, x.TsOrDsAdd)):
            return self.add(self.value(e.this), self.value(e.expression), (e.text("unit") or (e.args.get("unit") or x.var("day")).name).lower())
        if isinstance(e, (x.Year, x.Month)):
            v = self.value(e.this)
            v = v if v is None or v == UNSET else self.day(v)
            if v is None or v == UNSET:
                return v
            d = DAY0 + dt.timedelta(days=v)
            return float(d.year if isinstance(e, x.Year) else d.month)
        if isinstance(e, x.DateFromParts):
            v = [self.value(e.args.get(k)) for k in ("year", "month", "day")]
            if UNSET in v:
                return UNSET
            try:
                return ("day", (dt.datetime(*[int(z) for z in v]) - DAY0).days)
            except (TypeError, ValueError):
                return None
        if isinstance(e, (x.Add, x.Sub, x.Mul, x.Div)):
            a, b = self.value(e.left), self.value(e.right)
            if a is None or b is None:
                return None
            if UNSET in (a, b):
                return UNSET
            if isinstance(a, tuple) and isinstance(b, float) and isinstance(e, (x.Add, x.Sub)):
                return ("day", a[1] + (b if isinstance(e, x.Add) else -b))
            if isinstance(a, float) and isinstance(b, float):
                return a + b if isinstance(e, x.Add) else a - b if isinstance(e, x.Sub) else a * b if isinstance(e, x.Mul) else a / b if b else None
        return None

    def add(self, d, n, unit):
        if UNSET in (d, n):
            return UNSET
        d = None if d is None else self.day(d)
        if d is None or not isinstance(n, float):
            return None
        u = {"day": 1, "dd": 1, "d": 1, "dayofyear": 1, "dy": 1, "y": 1, "weekday": 1, "dw": 1, "week": 7, "ww": 7, "wk": 7, "hour": 1 / 24, "hh": 1 / 24, "minute": 1 / 1440, "mi": 1 / 1440, "n": 1 / 1440, "second": 1 / 86400, "ss": 1 / 86400, "s": 1 / 86400}.get(unit)
        if u:
            return ("day", d + n * u)
        m = {"month": 1, "mm": 1, "m": 1, "quarter": 3, "qq": 3, "q": 3, "year": 12, "yy": 12, "yyyy": 12}.get(unit)
        if not m:
            return None
        t = DAY0 + dt.timedelta(days=d)
        k = t.year * 12 + t.month - 1 + int(n) * m
        if not 12 <= k < 12 * 9999:
            return None
        last = [31, 29 if k // 12 % 4 == 0 and (k // 12 % 100 or k // 12 % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][k % 12]
        return ("day", (t.replace(year=k // 12, month=k % 12 + 1, day=min(t.day, last)) - DAY0).total_seconds() / 86400)

    def day(self, v):
        """a constant that is compared with a date"""
        if v == UNSET:
            return UNSET
        if isinstance(v, tuple):
            return v[1]
        if isinstance(v, float):                                     # SQL Server counts days since 1900
            return v + (dt.datetime(1900, 1, 1) - DAY0).days
        return _day(v) if isinstance(v, str) else None

    # -------------------------------------------------------------------------------------------- conditions
    def column(self, e, alias, tables):
        """name of the attribute of the scan `alias` that the expression is, or None"""
        if not isinstance(e, self.x.Column):
            return None
        n, t = e.name.lower(), e.table.lower()
        if t:
            return n if t == alias else None
        if n not in ATTRIBUTES:
            return None
        rest = [v for a, v in tables.items() if a != alias]
        if any(v is None or v not in _OTHER or n in _OTHER[v] for v in rest):
            return None                                              # another table of the query could be meant
        return n

    def limit(self, name, op, v):
        """{attribute: (low, high, operators that wait for a value)} of attribute op constant"""
        if name not in ATTRIBUTES or v is None:
            return {}
        if name in DATES:
            v = self.day(v)
            if v is None:
                return {}
        elif isinstance(v, str) and v != UNSET:
            try:
                v = float(v)
            except ValueError:
                return {}
        elif isinstance(v, tuple):
            return {}
        if v == UNSET:
            return {name: (-INF, INF, (op,))}
        if name in DATES:
            return {name: {"=": (v, v, ()), ">": (v, INF, ()), ">=": (v, INF, ()), "<": (-INF, v, ()), "<=": (-INF, v, ())}[op]}
        c, f = math.ceil(v), math.floor(v)
        return {name: {"=": (v, v, ()), ">": (f + 1, INF, ()), ">=": (c, INF, ()), "<": (-INF, c - 1, ()), "<=": (-INF, f, ())}[op]}

    def compare(self, a, op, b, alias, tables):
        """a op b, where a holds the attribute"""
        x, v = self.x, self.value(b)
        if v is None:
            return {}
        while isinstance(a, x.Paren):
            a = a.this
        n = self.column(a, alias, tables)
        if n:
            return self.limit(n, op, v)
        if isinstance(a, x.Year) or (isinstance(a, x.TimeToStr) and a.text("format") == "%Y"):   # YEAR(date) op number
            a = a.this
            while isinstance(a, x.Cast):
                a = a.this
            n = self.column(a, alias, tables)
            if n in DATES and v == UNSET:
                return {n: (-INF, INF, (op,))}
            if n in DATES and isinstance(v, (float, str)):
                try:
                    y = int(float(v))
                    lo, hi = (dt.datetime(y, 1, 1) - DAY0).days, (dt.datetime(y + 1, 1, 1) - DAY0).days - 1e-3
                except (ValueError, OverflowError):
                    return {}
                return {n: {"=": (lo, hi, ()), ">=": (lo, INF, ()), ">": (hi, INF, ()), "<=": (-INF, hi, ()), "<": (-INF, lo, ())}[op]}
        if isinstance(a, (x.Cast, x.Convert, x.TryCast, x.TsOrDsToDate)):   # CAST(date AS date) op day
            n = self.column(a.expression if isinstance(a, x.Convert) else a.this, alias, tables)
            if n in DATES:
                d = self.day(v)
                if d is None or d == UNSET:
                    return {} if d is None else {n: (-INF, INF, (op,))}
                return {n: {"=": (math.floor(d), math.floor(d) + 1, ()), ">": (math.floor(d) + 1, INF, ()), ">=": (d, INF, ()), "<": (-INF, d, ()), "<=": (-INF, math.floor(d) + 1, ())}[op]}
        flip = {">": "<", ">=": "<=", "<": ">", "<=": ">=", "=": "="}[op]
        if isinstance(a, x.DateDiff) or isinstance(a, x.Sub):        # DATEDIFF(day, date, now) op number; now - date op number
            late, early = (a.this, a.expression) if isinstance(a, x.DateDiff) else (a.left, a.right)
            unit = (a.text("unit") or (a.args.get("unit") or x.var("day")).name).lower() if isinstance(a, x.DateDiff) else "day"
            for date, other, back in ((early, late, True), (late, early, False)):
                while isinstance(date, (x.Cast, x.TsOrDsToDate, x.Paren, x.TimeStrToTime)):
                    date = date.this
                n, o = self.column(date, alias, tables), self.value(other)
                if n in DATES and o is not None:
                    if UNSET in (o, v):
                        return {n: (-INF, INF, (flip if back else op,))}
                    if isinstance(v, str):
                        return {}
                    if isinstance(v, tuple):
                        return {}
                    return self.limit(n, flip if back else op, self.add(o, -v if back else v, unit))
        return {}

    def walk(self, c, alias, tables):
        x = self.x
        if isinstance(c, x.Paren):
            return self.walk(c.this, alias, tables)
        if isinstance(c, x.And):
            return _both(self.walk(c.left, alias, tables), self.walk(c.right, alias, tables))
        if isinstance(c, x.Or):
            return _hull([self.walk(c.left, alias, tables), self.walk(c.right, alias, tables)])
        if isinstance(c, x.Between):
            return _both(self.compare(c.this, ">=", c.args.get("low"), alias, tables), self.compare(c.this, "<=", c.args.get("high"), alias, tables))
        if isinstance(c, x.In) and c.expressions:
            L = [self.compare(c.this, "=", v, alias, tables) for v in c.expressions]
            return _hull(L)
        op = {x.EQ: "=", x.GT: ">", x.GTE: ">=", x.LT: "<", x.LTE: "<="}.get(type(c))
        if op:
            r = self.compare(c.left, op, c.right, alias, tables)
            return r or self.compare(c.right, {">": "<", ">=": "<=", "<": ">", "<=": ">=", "=": "="}[op], c.left, alias, tables)
        return {}


def _both(a, b):
    out = dict(a)
    for k, (l, h, w) in b.items():
        L, H, W = out.get(k, (-INF, INF, ()))
        out[k] = (max(l, L), min(h, H), W + w)
    return out


def _hull(L):
    keys = set.intersection(*[set(z) for z in L]) if L else set()
    out = {}
    for k in sorted(keys):
        z = [y[k] for y in L]
        if all(not w for _, _, w in z):
            out[k] = (min(a for a, _, _ in z), max(b for _, b, _ in z), ())
        elif len(z) == 1:
            out[k] = z[0]
    return {k: v for k, v in out.items() if v[0] > -INF or v[1] < INF or v[2]}


def query_boxes(sql, created):
    """(boxes, unset): one box {attribute: (low, high, operators that wait for a value)} for every scan of Posts, days since 2008 for dates; unset: the query has a parameter without a value"""
    text, unset = prepare(sql)
    R = _Reader(created)
    x, out = R.x, []
    text = R.variables(text)
    for tree in R.parse(text):
        if tree is None:
            continue
        for s in tree.find_all(x.Select):
            joins = s.args.get("joins") or []
            sources = ([s.args["from"].this] if s.args.get("from") else []) + [j.this for j in joins]
            tables, right = {}, {}
            for i, t in enumerate(sources):
                a = (t.alias_or_name or f"#{i}").lower()
                tables[a] = t.name.lower() if isinstance(t, x.Table) else None
            for i, a in enumerate(list(tables)):
                if tables[a] not in ("posts", "postswithdeleted"):
                    continue
                box = R.walk(s.args["where"].this, a, tables) if s.args.get("where") else {}
                for j in joins:
                    on, side, mine = j.args.get("on"), (j.side or "").upper(), (j.this.alias_or_name or "").lower() == a
                    if on is not None and (side == "" or (side == "LEFT" and mine) or (side == "RIGHT" and not mine)):
                        box = _both(box, R.walk(on, a, tables))
                out.append({k: v for k, v in box.items() if v[0] > -INF or v[1] < INF or v[2]})
    return out, unset


def read(sql, created):
    """('box', box) with the limits of the chosen scan, or a reason why the query gives no box"""
    try:
        boxes, unset = query_boxes(sql, created)
    except Exception:                                                # text that is no complete query
        return "not read", None
    if not boxes:
        return "no scan of Posts", None
    b = chosen(boxes)
    if b is None:
        return "no limit", None
    return ("waits for a value" if unset else "box"), b


def chosen(boxes):
    """of the scans of a query the one that limits most attributes (the first of them), or None if none has a limit"""
    boxes = [b for b in boxes if b and all(l <= h for l, h, _ in b.values())]
    return max(boxes, key=len) if boxes else None


# ------------------------------------------------------------------------------------------------ the table
NAMES = ("posttypeid", "creationdate", "score", "answercount", "viewcount", "commentcount", "favoritecount", "lastactivitydate", "lasteditdate", "closeddate")
UNITS, EXTRA, GROUPS = (("posttypeid",), ("creationdate",), ("score",), ("answercount",)), (), tuple((c,) for c in NAMES)
LEAST = dict(posttypeid=1, creationdate=0, score=-1e6, answercount=0, viewcount=0, commentcount=0, favoritecount=0, lastactivitydate=0, lasteditdate=0, closeddate=0)
MISSING = dict(LEAST, score=-2e6, **{c: -1000.0 for c in NAMES if c not in ("score",)})
_COLUMNS = dict(posttypeid="PostTypeId", creationdate="CreationDate", score="Score", answercount="AnswerCount", viewcount="ViewCount", commentcount="CommentCount", favoritecount="FavoriteCount",
                lastactivitydate="LastActivityDate", lasteditdate="LastEditDate", closeddate="ClosedDate")
ONLY_QUESTIONS = ("answercount", "viewcount", "favoritecount", "closeddate")


def columns_of(t):
    """arrow table with the ten columns -> float32 columns in the order of NAMES. Dates are days since 2008; zero dates, and counts that only questions have, are missing."""
    import pyarrow as pa
    out, kind = {}, None
    for c in NAMES:
        a = t[_COLUMNS[c]].combine_chunks()
        if pa.types.is_timestamp(a.type):
            a = a.cast(pa.timestamp("ms", tz=a.type.tz)).cast(pa.int64())
        x = a.cast(pa.int64()).to_numpy(zero_copy_only=False).astype(np.float64)
        if c in DATES:
            x = np.where(x <= 0, np.nan, x / 86400000.0 - (DAY0 - dt.datetime(1970, 1, 1)).days)
        out[c] = x
    for c in ONLY_QUESTIONS:
        out[c] = np.where(out["posttypeid"] == 1, out[c], np.nan)
    X = np.empty((len(NAMES), t.num_rows), np.float32)
    for j, c in enumerate(NAMES):
        x = np.where(np.isnan(out[c]) | (out[c] < LEAST[c]), MISSING[c], out[c])
        X[j] = x.astype(np.float32)
    return X


def draw_posts(files, rows, seed):
    """`rows` posts at random from parquet files given as functions that open them; the same share of every file. Returns columns and the number of posts in all files"""
    import pyarrow.parquet as pq
    size = [pq.ParquetFile(f()).metadata.num_rows for f in files]
    cum = np.r_[0, np.cumsum(size)]
    want = np.diff(np.rint(cum * (rows / cum[-1])).astype(np.int64)) if rows < cum[-1] else np.array(size)
    out = []
    for i, f in enumerate(files):
        pf, g = pq.ParquetFile(f()), np.random.default_rng([seed, i])
        keep = np.zeros(size[i], bool)
        keep[g.permutation(size[i])[:want[i]]] = True
        at = 0
        for r in range(pf.num_row_groups):                           # one group of rows after the other keeps the memory small
            t = pf.read_row_group(r, columns=list(_COLUMNS.values()))
            out.append(columns_of(t)[:, keep[at:at + t.num_rows]])
            at += t.num_rows
    return np.concatenate(out, 1), int(cum[-1])


def to_arrays(boxes, T=None, g=None):
    """boxes -> workload (p, q) in the order of NAMES, float32 rounded outward; an open lower end starts at the smallest valid value, so that missing values never qualify.
    Where a limit waits for a value, it takes the value of a random record of the table T that has one"""
    p, q = np.full((len(boxes), len(NAMES)), -np.inf), np.full((len(boxes), len(NAMES)), np.inf)
    for i, b in enumerate(boxes):
        for k in sorted(b):
            j, (lo, hi, wait) = NAMES.index(k), b[k]
            for op in wait:
                ok = T.valid((j,))
                v = float(T.middle[j, ok[g.integers(0, len(ok))]])
                step = 0.0 if k in DATES else 1.0
                a, c = {"=": (v, v), ">": (v + step, INF), ">=": (v, INF), "<": (-INF, v - step), "<=": (-INF, v)}[op]
                lo, hi = max(lo, a), min(hi, c)
            p[i, j], q[i, j] = max(lo, LEAST[k]), hi
    a, b = p.astype(np.float32), q.astype(np.float32)
    return np.where(a > p, np.nextafter(a, np.float32(-np.inf)), a), np.where(b < q, np.nextafter(b, np.float32(np.inf)), b)

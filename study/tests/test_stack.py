"""Limits of the queries of the second log on hand-made cases, and the rules of its table."""
import datetime as dt, io
import numpy as np
from worth import stack as S

NOW = dt.datetime(2015, 6, 15, 12)
D = lambda *a: (dt.datetime(*a) - S.DAY0).total_seconds() / 86400
INF = S.INF


def one(where, head="SELECT Id FROM Posts p WHERE "):
    kind, b = S.read(head + where, NOW)
    return kind, b and {k: v[:2] for k, v in b.items()}


def test_limits():
    cases = {
        "PostTypeId = 1 AND Score > 10": dict(posttypeid=(1, 1), score=(11, INF)),
        "p.Score >= 10.5 AND 5 > AnswerCount": dict(score=(11, INF), answercount=(-INF, 4)),
        "PostTypeId IN (1, 2) AND ViewCount BETWEEN 10 AND 20": dict(posttypeid=(1, 2), viewcount=(10, 20)),
        "(PostTypeId = 1 OR PostTypeId = 2) AND CreationDate < '2014-01-01'": dict(posttypeid=(1, 2), creationdate=(-INF, D(2014, 1, 1))),
        "PostTypeId = 1 OR Score > 3": None,
        "NOT (Score > 3) AND CommentCount <= 2": dict(commentcount=(-INF, 2)),
        "YEAR(CreationDate) = 2013": dict(creationdate=(D(2013, 1, 1), D(2014, 1, 1) - 1e-3)),
        "DATEPART(year, CreationDate) >= 2013": dict(creationdate=(D(2013, 1, 1), INF)),
        "CreationDate >= DATEADD(month, -3, GETDATE())": dict(creationdate=(D(2015, 3, 15, 12), INF)),
        "CreationDate > DATEADD(day, -30, '2015-03-31')": dict(creationdate=(D(2015, 3, 1), INF)),
        "DATEDIFF(day, CreationDate, GETDATE()) < 7": dict(creationdate=(D(2015, 6, 8, 12), INF)),
        "GETDATE() - CreationDate <= 7": dict(creationdate=(D(2015, 6, 8, 12), INF)),
        "CreationDate BETWEEN '2010-01-01' AND '2010-12-31 23:59:59'": dict(creationdate=(D(2010, 1, 1), D(2010, 12, 31, 23, 59, 59))),
        "CAST(CreationDate AS date) = '2010-01-05'": dict(creationdate=(D(2010, 1, 5), D(2010, 1, 6))),
        "OwnerUserId = 5 AND Id < 100 AND Tags LIKE '%<sql>%' AND ClosedDate IS NULL": None,
        "Score > (SELECT AVG(Score) FROM Posts) AND AnswerCount = 0": dict(answercount=(0, 0)),
        "Score = ##MinScore:int?5## AND CreationDate > '##From?2012-02-03##'": dict(score=(5, 5), creationdate=(D(2012, 2, 3), INF)),
        "Score < 5 AND Score > 7": None}
    for w, want in cases.items():
        kind, b = one(w)
        if want is None:
            assert kind == "no limit" and b is None, (w, kind, b)
        else:
            assert kind == "box" and set(b) == set(want) and all(np.allclose(b[k], want[k], atol=1e-6) for k in want), (w, kind, b)


def test_scans_and_names():
    k, b = one("q.PostTypeId = 1 AND a.PostTypeId = 2 AND a.Score > 0 AND q.CreationDate > '2014-01-01' AND q.ViewCount > 5", "SELECT q.Id FROM Posts q JOIN Posts a ON a.ParentId = q.Id WHERE ")
    assert b == dict(posttypeid=(1, 1), creationdate=(D(2014, 1, 1), INF), viewcount=(6, INF))
    assert one("Score > 3", "SELECT 1 FROM Posts JOIN Comments ON Comments.PostId = Posts.Id WHERE ")[0] == "no limit"          # Score of which table?
    assert one("ViewCount > 3", "SELECT 1 FROM Posts JOIN Comments ON Comments.PostId = Posts.Id WHERE ")[1] == dict(viewcount=(4, INF))
    assert one("u.Reputation > 3", "SELECT 1 FROM Users u LEFT JOIN Posts p ON p.OwnerUserId = u.Id AND p.Score > 3 WHERE ")[1] == dict(score=(4, INF))
    assert one("u.Reputation > 3", "SELECT 1 FROM Posts p LEFT JOIN Users u ON p.OwnerUserId = u.Id AND p.Score > 3 WHERE ")[0] == "no limit"
    assert one("Reputation > 3", "SELECT 1 FROM Users WHERE ")[0] == "no scan of Posts"
    assert one("Score > 3 -- AND ViewCount > 4\n /* AND Score > 9 */")[1] == dict(score=(4, INF))


def test_parameters_and_variables():
    assert one("Score > ##Min##")[0] == "waits for a value" and one("Score > 5 AND OwnerUserId = ##UserId##")[0] == "waits for a value"
    k, b = S.read("SELECT 1 FROM Posts WHERE Score > ##Min## AND PostTypeId = 1", NOW)
    assert b["score"] == (-INF, INF, (">",)) and b["posttypeid"] == (1, 1, ())
    k, b = S.read("DECLARE @a int = ##Min?4##, @d datetime = '2013-01-01'\nDECLARE @b int\nSET @b = 9\nSELECT 1 FROM Posts WHERE Score > @a AND ViewCount < @b AND CreationDate > @d", NOW)
    assert k == "box" and {x: v[:2] for x, v in b.items()} == dict(score=(5, INF), viewcount=(-INF, 8), creationdate=(D(2013, 1, 1), INF))


def test_table():
    import pyarrow as pa, pyarrow.parquet as pq
    ms = lambda *a: int((dt.datetime(*a) - dt.datetime(1970, 1, 1)).total_seconds() * 1000)
    n = 6
    t = pa.table(dict(Id=list(range(n)), PostTypeId=pa.array([1, 2, 1, 5, 2, 1], pa.int8()), CreationDate=pa.array([ms(2010, 1, 1), ms(2010, 1, 2), ms(2008, 8, 1), ms(2012, 1, 1), ms(2013, 1, 1), ms(2020, 12, 31)], pa.timestamp("ms", tz="UTC")),
                      Score=pa.array([5, -3, 0, 0, 7, 100], pa.int32()), AnswerCount=pa.array([1, 0, 0, 0, 0, 3], pa.uint16()), ViewCount=pa.array([10, 0, 0, 0, 0, 99], pa.uint32()), CommentCount=pa.array([1, 2, 3, 0, 0, 0], pa.uint8()), FavoriteCount=pa.array([0] * 6, pa.uint8()),
                      LastActivityDate=pa.array([ms(2010, 2, 1)] * 6, pa.timestamp("ms", tz="UTC")), LastEditDate=pa.array([0] * 6, pa.timestamp("ms", tz="UTC")), ClosedDate=pa.array([0, 0, ms(2009, 1, 1), 0, 0, 0], pa.timestamp("ms", tz="UTC"))))
    f = io.BytesIO()
    pq.write_table(t, f, row_group_size=4)
    X, total = S.draw_posts([lambda: f], 6, 1)
    j = S.NAMES.index
    assert total == 6 and X.shape == (10, 6) and X[j("score")].tolist() == [5, -3, 0, 0, 7, 100] and X[j("answercount")].tolist() == [1, -1000, 0, -1000, -1000, 3]
    assert X[j("creationdate"), 2] == (dt.datetime(2008, 8, 1) - S.DAY0).days and (X[j("lasteditdate")] == -1000).all() and X[j("closeddate")].tolist() == [-1000, -1000, 366, -1000, -1000, -1000]
    Y, _ = S.draw_posts([lambda: f, lambda: f], 6, 1)
    assert Y.shape == (10, 6) and np.array_equal(Y, S.draw_posts([lambda: f, lambda: f], 6, 1)[0])
    p, q = S.to_arrays([dict(score=(-INF, 5, ()), creationdate=(D(2010, 1, 1, 7), INF, ()))])
    assert p[0, j("score")] == -1e6 and q[0, j("score")] == 5 and p[0, j("creationdate")] <= D(2010, 1, 1, 7) and np.isinf(p[0, j("viewcount")])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("PASS", k, flush=True)

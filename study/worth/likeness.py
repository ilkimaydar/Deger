"""Three scores of how much a made-up workload looks like a real one, as they are used to judge generated workloads. High = alike."""
import numpy as np
from . import workloads as W


def frequencies(T, A, B, groups):
    """1 minus the mean difference of the shares of queries that limit each group of attributes"""
    f = lambda Q: np.array([W.limited(T, Q)[:, list(js)].any(1).mean() for js in groups])
    return float(1 - np.abs(f(A) - f(B)).mean())


def answer_sizes(a, b):
    """minus the distance (Wasserstein) of the distributions of log10(1 + number of answers)"""
    x, y = np.sort(np.log10(1.0 + np.asarray(a))), np.sort(np.log10(1.0 + np.asarray(b)))
    t = (np.arange(2000) + 0.5) / 2000
    return float(-np.abs(np.quantile(x, t) - np.quantile(y, t)).mean())


def features(T, Q):
    """for every attribute: limited or not, place and width of the interval in ranks"""
    out = []
    for j in range(T.d):
        on = np.isfinite(Q[0][:, j]) | np.isfinite(Q[1][:, j])
        a = np.searchsorted(T.sorted[j], Q[0][:, j], "left") / T.n
        b = np.searchsorted(T.sorted[j], Q[1][:, j], "right") / T.n
        out += [on.astype(float), np.where(on, (a + b) / 2, -1), np.where(on, b - a, -1)]
    return np.stack(out, 1)


def confusion(T, A, B, seed=0):
    """1 minus the accuracy with which a random forest tells the two workloads apart (five folds, equal numbers of both, mean of the folds); 0.5 = cannot tell"""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import StratifiedKFold, cross_val_score
    g = np.random.default_rng(seed)
    m = min(len(A[0]), len(B[0]))
    if m < 50:                                                       # too few queries to learn from
        return float("nan")
    X = np.concatenate([features(T, W.pick(Q, g.permutation(len(Q[0]))[:m])) for Q in (A, B)])
    y = np.repeat([0, 1], m)
    return float(1 - cross_val_score(RandomForestClassifier(200, random_state=seed, n_jobs=1), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=seed)).mean())

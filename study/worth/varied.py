"""The nine recipes with varying sets of attributes. Which of the main attributes a made-up query limits is drawn at random, without a look at any log; then the recipe is applied to these
attributes alone, as if the table had no others.   "1 to 4 attributes": the number is drawn evenly from one to all of them, then that many attributes.   "groups at random": every group of
attributes (a place counts as one) with probability one half, at least one: the rule that the study already uses for made-up sets."""
import copy
import numpy as np
from . import workloads as W


def any_number(T, g, k):
    m = g.integers(1, len(T.main) + 1, k)
    return g.random((k, len(T.main))).argsort(1).argsort(1) < m[:, None]


def any_groups(T, g, k):
    on = W.made_sets(g, k, len(T.units))
    return np.stack([on[:, i] for i, u in enumerate(T.units) for _ in u], 1)


RULES = {"1 to 4 attributes": any_number, "groups at random": any_groups}


def vary(recipe, rule):
    def make(T, g, k, *setting):
        on = rule(T, g, k)
        p, q = W.empty(T, k)
        for s in sorted({tuple(z) for z in on.tolist()}):
            i, S = np.flatnonzero((on == s).all(1)), copy.copy(T)
            S.main = [j for j, z in zip(T.main, s) if z]
            p[i], q[i] = recipe(S, g, len(i), *setting)
        return p, q
    return make


RECIPES = {f"{r}; {name}": (vary(f, rule), S) for name, rule in RULES.items() for r, (f, S) in W.RECIPES.items()}

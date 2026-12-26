#!/usr/bin/env python3
"""study.py with two later additions: the recipes of worth/varied.py stand beside the nine, and, if the plan names a share, later queries with small answers are a class of their own.
usage: the same as study.py"""
import json, os, runpy, sys
from worth import data, engine as E, varied, workloads as W

W.RECIPES.update(varied.RECIPES)
load = data.load


def load_with_class(log, plan, threads, say):
    D = load(log, plan, threads, say)
    if plan.get("small answer"):
        T = D.table
        for A in D.asked.values():
            n = [E.answers(T.lo, T.hi, W.pick(A.q, slice(s, s + 64))) for s in range(0, len(A.q[0]), 64)]
            A.classes = {**A.classes, "small answer": W.np.concatenate(n) <= plan["small answer"] * T.n}
    return D


data.load = load_with_class
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "study.py"), run_name="__main__")

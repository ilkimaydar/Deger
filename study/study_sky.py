#!/usr/bin/env python3
"""study.py for the third log (sky), with the recipes of worth/varied.py beside the nine.   usage: study_sky.py sky PART plan.json out [pool]"""
import os, runpy
from worth import data, sky_data, varied, workloads as W

W.RECIPES.update(varied.RECIPES)
load = data.load
data.load = lambda log, plan, threads, say: sky_data.load(plan, threads, say) if log == "sky" else load(log, plan, threads, say)
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "study.py"), run_name="__main__")

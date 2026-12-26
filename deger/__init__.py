"""Deger (Turkish deger, worth): how many logged queries is a made-up workload worth when the blocks of a table are arranged after it?"""
from .core import RECIPES, Data, Price, Report, price, read_queries, read_table, recipe
from .made_up import questions, sales, windows

__all__ = ["price", "recipe", "RECIPES", "Data", "Price", "Report", "read_table", "read_queries", "sales", "questions", "windows"]
__version__ = "0.1.0"

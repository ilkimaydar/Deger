"""How many real queries is a set of sample queries worth when a table layout is learned from it?

engine.cpp, engine.py   counting engine: orders, blocks, greedy cuts at the ends of queries, number of blocks that a query reads
table.py                a table of boxes and its layouts, all with the same number of blocks
workloads.py            recipes for made-up queries, statistics of a log, mixtures, widened and moved queries
measure.py              curve of real queries, worth, intervals
likeness.py             three scores of how much a made-up workload looks like a real one
gbif.py, stack.py       the two public logs and tables
net.py                  polite downloads with checksums
"""

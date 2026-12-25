#!/usr/bin/env python3
"""look.py BRANCH MEANING...  -> the family's root and its branch form, for borrowing (any of families 1-48).
Example: look.py 14.1 harbour salt   (use quotes for several words; a part of the meaning is enough)"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from deal import forms,brules
br=sys.argv[1]; b,f=forms(br.split('.')[0],brules('.'.join(br.split('.')[:2])))
for q in sys.argv[2:]:
    for r in b.values():
        if q.lower() in r[1].lower(): print(f"{r[0]} {r[1]}: *{r[2]} > {br} {f.get(r[0],'?')}  [{r[3]}]")

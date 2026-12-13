#!/usr/bin/env python3
"""Stage 2 of the build: applies the Codex QA.1 delta (qa1_delta.json) to the HTML produced by patch49.py.
Each hunk is an exact, single-match line-block replacement; a hunk that does not match exactly once aborts the build.
Usage: qa1_delta.py <html-in> <html-out>"""
import json,sys,os
src,dst=sys.argv[1],sys.argv[2]
d=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa1_delta.json')))
t=open(src,encoding='utf-8').read().split('\n')
for i,h in enumerate(d['hunks']):
    old,new=h['old'],h['new'];idx=[k for k in range(len(t)-len(old)+1) if t[k:k+len(old)]==old] if old else []
    if old and len(idx)!=1:sys.exit('hunk %d (%s): %d matches, expected exactly 1'%(i,h.get('id'),len(idx)))
    if not old:  # pure insertion after an anchor line
        a=h['after'];idx=[k for k,l in enumerate(t) if l==a]
        if len(idx)!=1:sys.exit('hunk %d insertion anchor: %d matches'%(i,len(idx)))
        t[idx[0]+1:idx[0]+1]=new
    else:t[idx[0]:idx[0]+len(old)]=new
open(dst,'w',encoding='utf-8').write('\n'.join(t));print('qa1 delta applied: %d hunks -> %s'%(len(d['hunks']),dst))

# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import re
def parse(s):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')
    stack=[[]]
    for m in tok.finditer(s):
        t=m.group(0)
        if t=='(':
            stack.append([])
        elif t==')':
            x=stack.pop(); stack[-1].append(x)
        else:
            stack[-1].append(t)
    return stack[0]
def dump(x):
    if isinstance(x,list):
        return '('+' '.join(dump(i) for i in x)+')'
    return x
def find_symbol(lib, name):
    for e in lib[0]:
        if isinstance(e,list) and e[0]=='symbol' and e[1]=='"%s"'%name: return e

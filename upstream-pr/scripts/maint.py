#!/usr/bin/env python3
"""maint.py TITLE [TAG:VALUE ...]: add the entry TITLE to MAINTAINERS in
alphabetical order, or add the F: lines to it when it exists."""
import re, sys

title, tags = sys.argv[1], sys.argv[2:]
lines = open('MAINTAINERS').read().split('\n')
start = lines.index('Maintainers List') if 'Maintainers List' in lines else 0
# entry titles: a line followed by a "X:\t" line
heads = [i for i in range(start, len(lines) - 1)
         if lines[i] and not re.match(r'^[A-Z]:\t', lines[i])
         and re.match(r'^[A-Z]:\t', lines[i + 1])]
if title in [lines[i] for i in heads]:
    i = [h for h in heads if lines[h] == title][0]
    end = i + 1
    while end < len(lines) and lines[end]:
        end += 1
    body = lines[i + 1:end]
    for t in tags:
        tag, val = t.split(':', 1)
        body.append(f'{tag}:\t{val}')
    order = 'MRLSWQBCPTFXNK'
    body.sort(key=lambda l: (order.index(l[0]), l))
    lines[i + 1:end] = body
else:
    # after the entry that sorts last before it
    last = max((k for k, h in enumerate(heads) if lines[h] < title and k > 2),
               key=lambda k: lines[heads[k]])
    pos = heads[last + 1]
    entry = [title] + [f'{t.split(":", 1)[0]}:\t{t.split(":", 1)[1]}' for t in tags] + ['']
    lines[pos:pos] = entry
open('MAINTAINERS', 'w').write('\n'.join(lines))

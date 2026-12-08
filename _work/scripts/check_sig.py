# -*- coding: utf-8 -*-
import glob, re, os
tot = 0
files = 0
for f in glob.glob(r'D:\Book\MarrBuffete\reader\pages\*\*.html'):
    t = open(f, encoding='utf-8').read()
    n = t.count('class="sig"')
    if n:
        files += 1
        tot += n
print('files with sig:', files, 'total:', tot)
md = glob.glob(r'D:\Book\MarrBuffete\output\02-berkshire-shareholder-letters\1970*')[0]
print(md)
print(open(md, encoding='utf-8').read()[-400:])

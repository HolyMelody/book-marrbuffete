# -*- coding: utf-8 -*-
import glob
tot = 0
lf = 0
for f in glob.glob(r'D:\Book\MarrBuffete\reader\pages\*\*.html'):
    t = open(f, encoding='utf-8').read()
    n = t.count('class="lead"')
    if n:
        lf += 1
        tot += n
print('lead paragraphs:', tot, 'in', lf, 'files')
f = [p for p in glob.glob(r'D:\Book\MarrBuffete\reader\pages\berkshire\*.html') if '1970' in p][0]
t = open(f, encoding='utf-8').read()
i = t.find('class="lead"')
print(t[i:i+200] if i > 0 else 'no lead in 1970 letter')

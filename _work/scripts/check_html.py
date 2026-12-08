# -*- coding: utf-8 -*-
t = open(r'D:\Book\MarrBuffete\buffett-letters-reader.html', encoding='utf-8').read()
print('size MB:', len(t)//1024//1024)
print('DICT?', 'const DICT=' in t, 'docs:', t.count('doc-title'))
i = t.find('"invest"')
print(t[i:i+160])
i2 = t.find('"moat"')
print(t[i2:i2+160])

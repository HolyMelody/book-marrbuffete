# -*- coding: utf-8 -*-
import glob, re, os
f = [p for p in glob.glob(r'D:\Book\MarrBuffete\reader\pages\berkshire\*.html') if '1970' in p][0]
t = open(f, encoding='utf-8').read()
print('== sig ==')
for m in re.finditer(r'class="sig"[^>]*>(.{0,70})', t):
    print(repr(m.group(1)))
print('== lead ==')
for m in re.finditer(r'class="lead"[^>]*>(.{0,90})', t):
    print(repr(m.group(1)))
print('== lists ==')
for m in re.finditer(r'<ol[^>]*>|<ul>', t):
    print(m.group(0))

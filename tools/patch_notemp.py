"""Remove the '-20°C' temperature badge everywhere (cards, product window) and its editor field."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
 ('${p.t!=null?`<span class="temp">${p.t}°C</span>`:""}', ''),
 ('${p.t!=null?`<span class="temp">${p.t}°C хүртэл дулаан</span>`:""}', ''),
 ('              <label for="f-t">Хэдэн хэм хүртэл дулаан<input id="f-t" type="number" min="-60" max="20" placeholder="-30"></label>\n',
  '              <input id="f-t" type="hidden">\n'),
]
for a, b in reps:
    assert h.count(a) == 1, (h.count(a), a[:50])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

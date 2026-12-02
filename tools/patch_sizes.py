"""Clothing sizes S…5XL: the 'Хувцас' preset, the placeholder and the default for a new product."""
h = open('public/index.html', encoding='utf-8').read()
L = "S, M, L, LL, XL, 2XL, 3XL, 4XL, 5XL"
reps = [
 ('<input id="f-sz" placeholder="M, L, LL, 3L" maxlength="80">', f'<input id="f-sz" placeholder="{L}" maxlength="80">'),
 ('<button type="button" class="mini-btn" data-pre="M, L, LL, 3L">Хувцас</button>', f'<button type="button" class="mini-btn" data-pre="{L}">Хувцас</button>'),
 (' else{$("f-brand").value="Workman";$("f-c").value="#ff6a13";$("f-act").checked=true}',
  f' else{{$("f-brand").value="Workman";$("f-c").value="#ff6a13";$("f-act").checked=true;$("f-sz").value="{L}"}}'),
]
for a, b in reps:
    assert h.count(a) == 1, a[:60]
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

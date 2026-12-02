"""Free-shipping threshold 0 (or empty) now means 'no free shipping' instead of 'always free'."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
 ('after>=CFG.free?0:CFG.ship;', '(CFG.free>0&&after>=CFG.free)?0:CFG.ship;'),
 ('t.ship&&left>0?', 't.ship&&CFG.free>0&&left>0?'),
 ('<span class="v-free">300,000₮</span>-с дээш захиалгад үнэгүй. ', '<span class="freeline"><span class="v-free">300,000₮</span>-с дээш захиалгад үнэгүй. </span>'),
 ('set(".v-free",mnt(CFG.free));', 'set(".v-free",mnt(CFG.free));document.querySelectorAll(".freeline").forEach(e=>e.hidden=!(CFG.free>0));'),
 ('<label for="s-free">Үнэгүй хүргэлтийн доод дүн, ₮<input', '<label for="s-free">Үнэгүй хүргэлтийн доод дүн, ₮ (0 бол үнэгүй хүргэлт байхгүй)<input'),
]
for a, b in reps:
    assert h.count(a) == 1, (h.count(a), a[:50])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
p = 'netlify/lib/core.mjs'; s = open(p).read()
a = '  const ship = !sub || pick || after >= numv(shop.free ?? 300000) ? 0 : numv(shop.ship ?? 5000);'
assert s.count(a) == 1
s = s.replace(a, '  const free = numv(shop.free ?? 300000);\n  const ship = !sub || pick || (free > 0 && after >= free) ? 0 : numv(shop.ship ?? 5000);')
open(p, 'w').write(s)
for f in ['tests/core.test.mjs', 'tests/integrations.test.mjs']:
    t = open(f).read(); a = '["doc/config/shop", JSON.stringify({ free: 0 })]'
    assert t.count(a) == 1, f
    open(f, 'w').write(t.replace(a, '["doc/config/shop", JSON.stringify({ ship: 0 })]'))
print('PATCHED')

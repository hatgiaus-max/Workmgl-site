"""Colours without a name were silently dropped on save (looked like 'only 3–4 colours can be added').
Now: the new row's name box gets focus, it is marked required, and saving stops with a clear message."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
 ('placeholder="Өнгөний нэр" aria-label="Өнгөний нэр">', 'placeholder="Өнгөний нэр (заавал)" aria-label="Өнгөний нэр">'),
 (' if(b.dataset.cadd)editCols.push({n:"",h:"#888888",img:""});',
  ' if(b.dataset.cadd){editCols.push({n:"",h:"#888888",img:""});renderCols();const ins=$("f-cols").querySelectorAll("[data-cn]");ins[ins.length-1].focus();return}'),
 (' const skuIn=$("f-sku").value.trim().toUpperCase();',
  ' const badCol=editCols.findIndex(c=>!c.n.trim()&&(c.img||c.h!=="#888888"));if(badCol>=0){$("pmsg").textContent=`${badCol+1}-р өнгөний нэрийг бичнэ үү (жишээ нь: Хөх). Нэргүй өнгө хадгалагдахгүй.`;const ci=$("f-cols").querySelector(`[data-cn="${badCol}"]`);if(ci){ci.focus();ci.classList.remove("shake");void ci.offsetWidth;ci.classList.add("shake")}return}\n'
  ' const dupCol=editCols.map(c=>c.n.trim().toLowerCase()).filter(Boolean).find((n,i,a)=>a.indexOf(n)!==i);if(dupCol){$("pmsg").textContent=`“${dupCol}” нэртэй өнгө давхар байна. Нэрийг нь өөрчилнө үү.`;return}\n'
  ' const skuIn=$("f-sku").value.trim().toUpperCase();'),
]
for a, b in reps:
    assert h.count(a) == 1, (h.count(a), a[:60])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

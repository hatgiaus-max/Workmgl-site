"""Size table + size finder follow the table the owner actually filled in: empty columns are hidden, the finder
finds the size / height / chest / weight columns by their header, understands ranges like 'XS–S' and
XXL = 2XL, and asks for weight when the table has a weight column."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
# hide columns that are empty in the header and in every row
(' $("sizeHead").innerHTML=`<tr>${CT.sizeHead.map(x=>`<th>${esc(x)}</th>`).join("")}</tr>`;\n'
 ' $("sizeBody").innerHTML=CT.sizeRows.map(r=>`<tr>${r.map(x=>`<td>${esc(x)}</td>`).join("")}</tr>`).join("");',
 ' const vis=[0,1,2,3,4].filter(i=>String(CT.sizeHead[i]||"").trim()||CT.sizeRows.some(r=>String(r[i]||"").trim()));\n'
 ' $("sizeHead").innerHTML=`<tr>${vis.map(i=>`<th>${esc(CT.sizeHead[i]||"")}</th>`).join("")}</tr>`;\n'
 ' $("sizeBody").innerHTML=CT.sizeRows.filter(r=>r.some(x=>String(x||"").trim())).map(r=>`<tr>${vis.map(i=>`<td>${esc(r[i]||"")}</td>`).join("")}</tr>`).join("");'),
# finder: columns by header, ranges of sizes, weight
('const findSize=(p,hgt,chest)=>{let best=null;for(const r of CT.sizeRows){const nm=String(r[0]||"").split(/[\\s(]/)[0];if(!p.sizes.includes(nm))continue;const hr=rng(r[2]),cr=rng(r[3]);\n'
 ' const sc=(chest&&cr?(chest<cr[0]?cr[0]-chest:chest>cr[1]?chest-cr[1]:0)*2:0)+(hgt&&hr?(hgt<hr[0]?hr[0]-hgt:hgt>hr[1]?hgt-hr[1]:0):0);if(!best||sc<best.sc)best={nm,sc}}return best&&best.nm};',
 'const szCols=()=>{const H=CT.sizeHead.map(x=>String(x||"").toLowerCase()),f=re=>H.findIndex(x=>re.test(x));let s=f(/хэмжээ|япон|size/);if(s<0)s=[0,1,2,3,4].find(i=>CT.sizeRows.some(r=>/[a-z]/i.test(r[i]||"")))??0;return{s,h:f(/өндөр/),c:f(/цээж/),w:f(/жин/)}};\n'
 'const SZN={XXL:"2XL",XXXL:"3XL",XXXXL:"4XL",XXXXXL:"5XL","2L":"LL","3L":"3XL"};\n'
 'const findSize=(p,hgt,sec)=>{const C=szCols(),useW=C.w>=0;let best=null;for(const r of CT.sizeRows){const toks=String(r[C.s]||"").toUpperCase().split(/[\\s–—\\-\\/,()]+/).filter(Boolean);\n'
 ' const have=toks.map(t=>p.sizes.find(s=>s.toUpperCase()===t)||p.sizes.find(s=>s.toUpperCase()===SZN[t])).filter(Boolean);if(!have.length)continue;const nm=have[have.length-1];\n'
 ' const hr=C.h>=0?rng(r[C.h]):null,sr=rng(r[useW?C.w:C.c]),d=(v,g)=>v&&g?(v<g[0]?g[0]-v:v>g[1]?v-g[1]:0):0;\n'
 ' const sc=d(sec,sr)*2+d(hgt,hr);if(!best||sc<best.sc)best={nm,sc}}return best&&best.nm};'),
('<label>Цээжний тойрог, см<input id="szC" type="number" inputmode="numeric" min="60" max="160" placeholder="заавал биш"></label>',
 '${szCols().w>=0?`<label>Жин, кг<input id="szC" type="number" inputmode="numeric" min="30" max="200" placeholder="70"></label>`:`<label>Цээжний тойрог, см<input id="szC" type="number" inputmode="numeric" min="60" max="160" placeholder="заавал биш"></label>`}'),
('if(!(hg>=120)&&!(ch>=60)){$("szOut").textContent="Өндөр эсвэл цээжний тойргоо бичнэ үү.";return}',
 'if(!(hg>=120)&&!(ch>=30)){$("szOut").textContent=szCols().w>=0?"Өндөр эсвэл жингээ бичнэ үү.":"Өндөр эсвэл цээжний тойргоо бичнэ үү.";return}'),
('  const s=findSize(p,hg>=120?hg:0,ch>=60?ch:0);', '  const s=findSize(p,hg>=120?hg:0,ch>=30?ch:0);'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

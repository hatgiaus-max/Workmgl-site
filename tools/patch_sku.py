"""Product codes: prominent code field with auto-numbering (WM-0001…) and duplicate check; the code travels with
every order line (server fills it from the product) and shows in the admin, the driver copy and Telegram; orders
can be searched by code, and everything confirmed in the result can be sent to delivery in one go."""
import re
h = open('public/index.html', encoding='utf-8').read()
reps = [
# code field next to the name, with an auto-number button
('              <label for="f-sku">Барааны код<input id="f-sku" maxlength="30"></label>\n', ''),
('<label class="full" for="f-n">Барааны нэр *<input id="f-n" required maxlength="90" placeholder="Жишээ: Дулаалгатай өвлийн хүрэм"></label>',
 '<label class="full" for="f-n">Барааны нэр *<input id="f-n" required maxlength="90" placeholder="Жишээ: Дулаалгатай өвлийн хүрэм"></label>\n'
 '            <div class="full skurow"><label for="f-sku">Барааны код<input id="f-sku" maxlength="30" placeholder="WM-0001" autocapitalize="characters"></label><button type="button" class="mini-btn" id="f-skugen">Код үүсгэх</button><span class="msg" id="f-skuhint">Хоосон орхивол хадгалахад автоматаар дараагийн код өгнө.</span></div>'),
('const openProd=(id,dup)=>{', 'const nextSku=()=>{let m=0;P.forEach(p=>{const x=String(p.sku||"").match(/^WM-(\\d+)$/i);if(x)m=Math.max(m,+x[1])});return "WM-"+String(m+1).padStart(4,"0")};\nconst openProd=(id,dup)=>{'),
(' if(dup&&p)$("f-n").value=(p.n+" (хуулбар)").slice(0,90);', ' if(dup&&p){$("f-n").value=(p.n+" (хуулбар)").slice(0,90);$("f-sku").value=""}'),
(' const data={n:$("f-n").value.trim(),brand:$("f-brand").value.trim(),sku:$("f-sku").value.trim(),',
 ' const skuIn=$("f-sku").value.trim().toUpperCase();if(skuIn&&P.some(x=>x.id!==editId&&String(x.sku||"").toUpperCase()===skuIn)){$("pmsg").textContent=`“${skuIn}” код өөр бараанд аль хэдийн байна. Өөр код оруулна уу.`;$("f-sku").focus();return}\n'
 ' const data={n:$("f-n").value.trim(),brand:$("f-brand").value.trim(),sku:skuIn||nextSku(),'),
# search and lists
('placeholder="Хайх: №, нэр, утас, бараа…"', 'placeholder="Хайх: №, нэр, утас, бараа, код…"'),
('const orderMatch=o=>!gq||(ordNo(o)+" "+o.name+" "+o.phone+" "+(Array.isArray(o.items)?o.items.map(i=>i.n).join(" "):"")).toLowerCase().includes(gq);',
 'const skuOf=i=>String(i&&(i.sku||((find(i.id)||{}).sku))||"");\n'
 'const orderMatch=o=>!gq||(ordNo(o)+" "+o.name+" "+o.phone+" "+(Array.isArray(o.items)?o.items.map(i=>i.n+" "+skuOf(i)).join(" "):"")).toLowerCase().includes(gq);'),
('const itemsTxt=o=>(Array.isArray(o.items)?o.items:[]).map(i=>`${i.n} (',
 'const itemsTxt=o=>(Array.isArray(o.items)?o.items:[]).map(i=>`${skuOf(i)?skuOf(i)+" · ":""}${i.n} ('),
('${it.map(i=>`<tr><td>${esc(i.n)}<br><span class="msg">',
 '${it.map(i=>`<tr><td>${skuOf(i)?`<b class="code">${esc(skuOf(i))}</b> `:""}${esc(i.n)}<br><span class="msg">'),
('${(o.items||[]).map(i=>`• ${i.n} (', '${(o.items||[]).map(i=>`• ${skuOf(i)?"["+skuOf(i)+"] ":""}${i.n} ('),
# customers see the code in the product window (handy when they call)
('<div class="pminfo">${p.brand?`<small class="brand">${esc(p.brand)}</small>`:""}',
 '<div class="pminfo">${p.brand?`<small class="brand">${esc(p.brand)}</small>`:""}${p.sku?`<small class="msg pcode">Код: ${esc(p.sku)}</small>`:""}'),
# bulk: send every confirmed order in the current result to delivery
(' const ol=ofil==="all"?base:base.filter(o=>o.status===ofil);',
 ' const ol=ofil==="all"?base:base.filter(o=>o.status===ofil);\n'
 ' const shp=ol.filter(o=>o.status==="ok");bulkKeys=shp.map(o=>o._doc+"|"+o.id);\n'
 ' $("obulk").hidden=!shp.length||!(gq||ofil==="ok");\n'
 ' $("obulk").innerHTML=`<span><b>${shp.length}</b> баталгаажсан захиалга${gq?` (“${esc(gq)}” хайлтаар)`:""} хүргэлтэд гарахад бэлэн</span><button class="btn o" type="button" id="obulkBtn">🚚 Бүгдийг хүргэлтэд гаргах</button>`;'),
('const renderOrders=()=>{', 'let bulkKeys=[];\nconst renderOrders=()=>{'),
('.sumbox{',
 '.skurow{display:flex;flex-wrap:wrap;gap:8px;align-items:end}.skurow label{flex:1 1 200px}.skurow .msg{flex-basis:100%;margin:0}.pcode{margin-left:8px}'
 '.obulk{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;border:1.5px solid var(--or);background:color-mix(in srgb,var(--or) 8%,var(--bg));border-radius:12px;padding:10px 14px;margin-bottom:12px}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:80])
    h = h.replace(a, b)

# bulk bar markup right after the orders filter bar
m = re.search(r'<div class="pg" id="pg-orders">\n        <div class="fbar">[^\n]*\n', h)
assert m
h = h[:m.end()] + '        <div class="obulk" id="obulk" hidden></div>\n' + h[m.end():]

# handlers: auto-number button and bulk dispatch (two taps: arm, then confirm)
a = '$("f-noimg").addEventListener("click",()=>{editImg="";prevImg()});'
assert h.count(a) == 1
h = h.replace(a, a + '''
$("f-skugen").addEventListener("click",()=>{$("f-sku").value=nextSku();$("pmsg").textContent=""});
$("obulk").addEventListener("click",async e=>{const b=e.target.closest("#obulkBtn");if(!b||!db)return;
 if(!b.classList.contains("arm")){b.classList.add("arm");b.textContent=`Тийм, ${bulkKeys.length} захиалгыг гаргах`;setTimeout(()=>{if(document.body.contains(b)){b.classList.remove("arm");b.textContent="🚚 Бүгдийг хүргэлтэд гаргах"}},5000);return}
 b.disabled=true;let n=0;for(const k of bulkKeys.slice()){try{await patchOrder(k,o=>o.status==="ok"?{...o,status:"ship"}:o);n++}catch(err){}}
 toast(`${n} захиалга хүргэлтэд гарлаа`)});''')
open('public/index.html', 'w', encoding='utf-8').write(h)

# backend: the order line carries the product code; Telegram shows it
p = 'netlify/lib/core.mjs'; s = open(p).read()
a = '    if (cl) line.cl = cl; else delete line.cl;'
assert s.count(a) == 1
s = s.replace(a, a + '\n    if (p.sku) line.sku = String(p.sku).slice(0, 30); else delete line.sku;')
open(p, 'w').write(s)
p = 'netlify/lib/integrations.mjs'; s = open(p).read()
a = '.map((i) => `• ${esc(i.n)} ('
assert s.count(a) == 1
s = s.replace(a, '.map((i) => `• ${i.sku ? esc(i.sku) + " · " : ""}${esc(i.n)} (')
open(p, 'w').write(s)
print('PATCHED')

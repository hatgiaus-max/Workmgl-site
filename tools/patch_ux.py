"""Usability pass for customers and the admin: 2-column mobile grid, sorting, mobile section menu,
cleaner size list, quick 'paid' in the order list, tap-to-call + address in the list, delivery copy button,
paid implies confirmed, scrollable filter chips on phones."""
h = open('public/index.html', encoding='utf-8').read()
MOBILE_LINKS = ('<div class="mlinks" aria-label="Цэс"><a href="#shop">Бараа</a><a href="#size" data-sec="size">Хэмжээ</a>'
                '<a href="#delivery" data-sec="delivery">Хүргэлт</a><a href="#track">Захиалга шалгах</a>'
                '<a href="#faq" data-sec="faq">Асуулт</a><a href="#contact" data-sec="contact">Холбоо барих</a></div>\n</nav>')
reps = [
# ---------- customer ----------
# mobile section menu (top links are hidden under 900px)
('  <button class="cartbtn" id="openCart" aria-label="Сагс нээх">Сагс <b id="count">0</b></button>\n</nav>',
 '  <button class="cartbtn" id="openCart" aria-label="Сагс нээх">Сагс <b id="count">0</b></button>\n' + MOBILE_LINKS),
# sort control next to search
('        <input id="q" type="search" placeholder="Хайх: хүрэм, гутал…" aria-label="Бүтээгдэхүүн хайх">\n      </div>',
 '        <input id="q" type="search" placeholder="Хайх: хүрэм, гутал…" aria-label="Бүтээгдэхүүн хайх">\n'
 '        <select id="sort" aria-label="Эрэмбэлэх"><option value="">Санал болгох</option><option value="pa">Үнэ: багаас их</option><option value="pd">Үнэ: ихээс бага</option><option value="sale">Хямдралтай эхэндээ</option></select>\n      </div>'),
# grid: sort (sold-out always last), short description class, only sizes that are left
(' const list=shopP().filter(p=>(cat==="Бүгд"||p.cat===cat)&&(p.n+p.d+p.cat).toLowerCase().includes(q));',
 ' const srt=$("sort").value,list=shopP().filter(p=>(cat==="Бүгд"||p.cat===cat)&&(p.n+p.d+p.cat+" "+(p.brand||"")).toLowerCase().includes(q))\n'
 '  .map((p,i)=>({p,i})).sort((a,b)=>(a.p.stock===0)-(b.p.stock===0)||(srt==="pa"?a.p.p-b.p.p:srt==="pd"?b.p.p-a.p.p:srt==="sale"?((b.p.o>b.p.p)-(a.p.o>a.p.p)):0)||a.i-b.i).map(x=>x.p);'),
('<h3 data-open="${esc(p.id)}" class="ptitle">${esc(p.n)}</h3><p>${esc(p.d)}</p>',
 '<h3 data-open="${esc(p.id)}" class="ptitle">${esc(p.n)}</h3>${p.d?`<p class="pdesc">${esc(p.d)}</p>`:""}'),
('  <p class="szline">Хэмжээ: ${sz.map(s=>szLeft(p,s)===0?`<s title="Дууссан">${esc(s)}</s>`:esc(s)).join(", ")}</p>',
 '  ${out?"":`<p class="szline">Хэмжээ: ${sz.filter(s=>szLeft(p,s)!==0).map(esc).join(", ")}</p>`}'),
# checkout: let phones autofill the address
('<textarea id="ad" rows="2" placeholder="Дүүрэг, хороо, байр, орц, тоот">',
 '<textarea id="ad" rows="2" autocomplete="street-address" placeholder="Дүүрэг, хороо, байр, орц, тоот">'),
# ---------- admin ----------
# order list: tap-to-call, address, one-tap "paid"
('<td><b>${esc(o.name)}</b><br><span class="msg">${esc(o.phone)}</span><br><span class="msg oitems">🛍 ${esc(itemsTxt(o))}</span></td>',
 '<td><div class="cus"><b>${esc(o.name)}</b><br><a class="msg tellink" href="tel:${esc(String(o.phone).replace(/[^\\d+]/g,""))}">📞 ${esc(o.phone)}</a>${o.addr?`<br><span class="msg">📍 ${esc(String(o.addr).slice(0,70))}</span>`:""}<br><span class="msg oitems">🛍 ${esc(itemsTxt(o))}</span></div></td>'),
('<td>${esc(o.pay||"—")} ${o.paid?\'<span class="badge b-done">Төлсөн</span>\':\'<span class="badge b-new">Төлөөгүй</span>\'}</td>',
 '<td>${esc(o.pay||"—")} ${o.paid?\'<span class="badge b-done">Төлсөн</span>\':`<span class="badge b-new">Төлөөгүй</span>${o.status!=="cancel"?`<br><button class="pq" type="button" data-pq="${esc(o._doc)}|${esc(o.id)}">✓ Төлбөр орсон</button>`:""}`}</td>'),
('const rowOpen=async e=>{const nb=e.target.closest("[data-nx]");',
 'const rowOpen=async e=>{if(e.target.closest("a"))return;const pq=e.target.closest("[data-pq]");if(pq){if(e.type!=="click")return;pq.disabled=true;try{await patchOrder(pq.dataset.pq,o=>({...o,paid:true,status:o.status==="new"?"ok":o.status}));toast("Төлбөр орсон гэж тэмдэглэлээ")}catch(err){toast("Хадгалж чадсангүй");pq.disabled=false}return}\n const nb=e.target.closest("[data-nx]");'),
# detail: paid implies confirmed; copy delivery info for the driver
('  if(b.dataset.paid){await patchOrder(key,o=>({...o,paid:!o.paid}));',
 '  if(b.dataset.cpdel){const o=getOrd(key);if(!o)return;const t=`${ordNo(o)} · ${o.name} · ${o.phone}\\n${o.method==="pick"?"Дэлгүүрээс очиж авна":"Хаяг: "+(o.addr||"")}${o.note?"\\nТайлбар: "+o.note:""}\\n${(o.items||[]).map(i=>`• ${i.n} (${i.s}) × ${num(i.q)}`).join("\\n")}\\n${o.paid?"Төлбөр төлөгдсөн":"Авах дүн: "+mnt(o.total)}`;try{await navigator.clipboard.writeText(t);toast("Хүргэлтийн мэдээлэл хуулагдлаа")}catch(err){toast("Хуулж чадсангүй")}return}\n'
 '  if(b.dataset.paid){await patchOrder(key,o=>({...o,paid:!o.paid,status:!o.paid&&o.status==="new"?"ok":o.status}));'),
(' <a class="callbig" href="tel:${esc(String(o.phone).replace(/[^\\d+]/g,""))}">Залгах: ${esc(o.phone)}</a>',
 ' <a class="callbig" href="tel:${esc(String(o.phone).replace(/[^\\d+]/g,""))}">Залгах: ${esc(o.phone)}</a>\n'
 ' <button class="mini-btn" type="button" data-cpdel="1" style="margin:-4px 0 12px">📋 Хүргэлтийн мэдээлэл хуулах (жолоочид илгээх)</button>'),
# ---------- styles ----------
('.sumbox{',
 '#sort{min-height:44px;font-size:16px;padding:0 10px;border-radius:10px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink)}'
 '.mlinks{display:none}.pq{margin-top:6px;border:1.5px solid var(--ok,#1a7f4b);color:var(--ok,#1a7f4b);background:transparent;border-radius:8px;padding:4px 8px;font-weight:700;font-size:13px;cursor:pointer;min-height:32px;white-space:nowrap}.tellink{text-decoration:none}'
 '@media(max-width:900px){.mlinks{display:flex;flex-basis:100%;gap:6px;overflow-x:auto;scrollbar-width:none;margin:2px -4px -2px;padding:0 4px 2px}.mlinks::-webkit-scrollbar{display:none}.mlinks a{flex:none;color:#fff;text-decoration:none;font-size:14px;padding:6px 12px;border:1px solid #ffffff40;border-radius:99px;white-space:nowrap}}'
 '@media(max-width:700px){.cus{text-align:right;min-width:0}#cats,#ofilter,#pfilter{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-bottom:4px}#cats .chip,#ofilter .chip,#pfilter .chip{flex:none}#sort{width:100%}}'
 '@media(max-width:560px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.card .body{padding:10px;gap:6px}.card .pdesc{display:none}.body h3{font-size:14px}.price{flex-wrap:wrap;gap:0 6px}.price b{font-size:15px}.price s{font-size:12px}.card .szline{font-size:12px}.card .add{min-height:42px;font-size:14px;padding:0 6px}.card .tag,.card .temp{font-size:11px;top:8px;padding:3px 6px}.card .tag{left:8px}.card .temp{right:8px}}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:80])
    h = h.replace(a, b)
# re-render the grid when the sort changes
a = '$("q").addEventListener('
assert h.count(a) == 1, h.count(a)
h = h.replace(a, '$("sort").addEventListener("change",()=>renderGrid());\n' + a)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

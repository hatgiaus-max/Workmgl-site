"""Colour options per product: the admin adds colours (name, swatch, optional photo); customers pick a colour
in the product window; the colour travels with the cart, the order, Telegram, the admin and order tracking.
Apply after patch_ux2.py."""
h = open('public/index.html', encoding='utf-8').read()
PRESETS = [("Хар", "#1d1d1f"), ("Цагаан", "#f4f4f4"), ("Саарал", "#8a8f98"), ("Хар хөх", "#1b2a6b"), ("Цэнхэр", "#3b82f6"),
           ("Улаан", "#d62828"), ("Улбар шар", "#ff6a13"), ("Шар", "#f2c200"), ("Ногоон", "#2e7d32"), ("Хаки", "#7d7a4f"), ("Хүрэн", "#6d4c41"), ("Ягаан", "#e57ba8")]
pre = "".join(f'<button type="button" class="cpre" data-cpre="{n}|{c}"><i style="background:{c}"></i>{n}</button>' for n, c in PRESETS)
reps = [
# data
('img:okImg(x.img),imgs:', 'img:okImg(x.img),cols:Array.isArray(x.cols)?x.cols.filter(c=>c&&c.n).slice(0,12).map(c=>({n:String(c.n).slice(0,24),h:/^#[0-9a-f]{6}$/i.test(c.h)?c.h:"#888888",img:okImg(c.img)})):[],imgs:'),
# editor block
('            <div class="full imgrow"><div class="thumb" id="f-tprev"',
 '            <div class="full" id="f-colbox"><b style="font-size:14px">Өнгөний сонголт (заавал биш)</b><p class="msg" style="margin:2px 0 8px">Өнгө бүрд зураг оруулбал хэрэглэгч тэр өнгийг сонгоход зураг нь солигдоно. Нэг өнгөтэй бол хоосон орхино.</p><div id="f-cols"></div>'
 f'<p class="msg" style="margin:8px 0 4px">Хурдан нэмэх:</p><div class="cpres">{pre}</div></div>\n'
 '            <div class="full imgrow"><div class="thumb" id="f-tprev"'),
(' editSS=p&&p.ss?{...p.ss}:{};renderSS();',
 ' editSS=p&&p.ss?{...p.ss}:{};renderSS();editCols=p&&Array.isArray(p.cols)?p.cols.map(c=>({...c})):[];renderCols();'),
('img:editImg,imgs:editImgs.slice(0,8),',
 'img:editImg,cols:editCols.filter(c=>c.n.trim()).slice(0,12).map(c=>({n:c.n.trim().slice(0,24),h:c.h,img:c.img||""})),imgs:editImgs.slice(0,8),'),
('let editSS={};',
 'let editSS={},editCols=[];\n'
 'const renderCols=()=>{$("f-cols").innerHTML=editCols.map((c,i)=>`<div class="colrow"><input type="color" data-ch="${i}" value="${esc(c.h)}" aria-label="Өнгө"><input data-cn="${i}" value="${esc(c.n)}" maxlength="24" placeholder="Өнгөний нэр" aria-label="Өнгөний нэр"><span class="cthumb">${c.img?`<img src="${esc(imgSrc(c.img))}" alt="">`:""}</span><label class="mini-btn" style="cursor:pointer">${c.img?"Зураг солих":"Зураг"}<input type="file" accept="image/*" hidden data-cimg="${i}"></label><button type="button" class="mini-btn d" data-crm="${i}" aria-label="Өнгө хасах">×</button></div>`).join("")+(editCols.length<12?`<button type="button" class="mini-btn" data-cadd="1">+ Өнгө нэмэх</button>`:"")};\n'
 '$("f-colbox").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;\n'
 ' if(b.dataset.cadd)editCols.push({n:"",h:"#888888",img:""});\n'
 ' else if(b.dataset.crm)editCols.splice(+b.dataset.crm,1);\n'
 ' else if(b.dataset.cpre){const [n,c]=b.dataset.cpre.split("|");if(editCols.some(x=>x.n===n)||editCols.length>=12)return;editCols.push({n,h:c,img:""})}else return;renderCols()});\n'
 '$("f-colbox").addEventListener("input",e=>{const t=e.target;if(t.dataset.cn)editCols[+t.dataset.cn].n=t.value;else if(t.dataset.ch)editCols[+t.dataset.ch].h=t.value});\n'
 '$("f-colbox").addEventListener("change",async e=>{const t=e.target;if(!t.dataset.cimg)return;const f=t.files[0];if(!f)return;if(!assets){$("pmsg").textContent="Зураг оруулах эрх алга.";return}\n'
 ' $("pmsg").textContent="Өнгөний зураг хуулж байна…";try{const r=await assets.upload(f);editCols[+t.dataset.cimg].img=r.id;renderCols();$("pmsg").textContent="Зураг орлоо. Хадгалах товчийг дарна уу."}catch(err){$("pmsg").textContent="Зураг хуулж чадсангүй."}});'),
# product window: colour step
('let pmId=null,pmSz="",pmQ=1;', 'let pmId=null,pmSz="",pmQ=1,pmCol="";'),
('const openPm=id=>{const p=find(id);if(!p)return;pmId=id;pmQ=1;pmSz=p.sizes.length===1?p.sizes[0]:"";',
 'const openPm=id=>{const p=find(id);if(!p)return;pmId=id;pmQ=1;pmSz=p.sizes.length===1?p.sizes[0]:"";pmCol=(p.cols||[]).length===1?p.cols[0].n:"";'),
(' const gl=[p.img,...(p.imgs||[])].filter(Boolean);',
 ' const cols=p.cols||[],cimg=(cols.find(c=>c.n===pmCol)||{}).img;const gl=[...new Set([cimg,p.img,...(p.imgs||[])].filter(Boolean))];'),
('<span class="gcount" id="gcount">1 / ${gl.length}</span>`:look(p)}',
 '<span class="gcount" id="gcount">1 / ${gl.length}</span>`:gl.length?`<img src="${esc(imgSrc(gl[0]))}" alt="${esc(p.n)}">`:look(p)}'),
(' <div class="pmrow"><b>1. Хэмжээгээ сонгоно уу</b>',
 ' ${cols.length?`<div class="pmrow"><b>1. Өнгө: ${pmCol?esc(pmCol):"сонгоно уу"}</b></div><div class="cols" role="group" aria-label="Өнгө">${cols.map(c=>`<button type="button" class="clr" data-pmc="${esc(c.n)}" aria-pressed="${pmCol===c.n}"><i style="background:${esc(c.h)}"></i>${esc(c.n)}</button>`).join("")}</div>`:""}\n'
 ' <div class="pmrow"><b>${cols.length?2:1}. Хэмжээгээ сонгоно уу</b>'),
(' <div class="pmrow"><b>2. Тоо ширхэг</b></div>', ' <div class="pmrow"><b>${cols.length?3:2}. Тоо ширхэг</b></div>'),
(' if(b.dataset.szcalc){',
 ' if(b.dataset.pmc){pmCol=b.dataset.pmc;$("pmmsg").textContent="";renderPm();return}\n if(b.dataset.szcalc){'),
(' if(b.dataset.pmadd||b.dataset.pmbuy){if(!pmSz){',
 ' if((b.dataset.pmadd||b.dataset.pmbuy)&&((find(pmId)||{}).cols||[]).length&&!pmCol){$("pmmsg").textContent="Эхлээд өнгөө сонгоно уу.";$("pmBody").querySelector(".cols").classList.add("shake");return}\n'
 ' if(b.dataset.pmadd||b.dataset.pmbuy){if(!pmSz){'),
('  addToCart(pmId,pmSz,pmQ,!!b.dataset.pmbuy);', '  addToCart(pmId,pmSz,pmQ,!!b.dataset.pmbuy,pmCol);'),
# cart
('const addToCart=(id,sz,qn,quiet)=>{', 'const addToCart=(id,sz,qn,quiet,cl)=>{cl=cl||"";'),
('const f=cart.find(c=>c.id===id&&c.s===sz);const have=f?f.q:0;',
 'const f=cart.find(c=>c.id===id&&c.s===sz&&(c.cl||"")===cl);const have=cart.filter(c=>c.id===id&&c.s===sz).reduce((a,c)=>a+c.q,0);'),
('f?f.q+=qn:cart.push({id,s:sz,q:qn});', 'f?f.q+=qn:cart.push(cl?{id,s:sz,q:qn,cl}:{id,s:sz,q:qn});'),
('<small>Хэмжээ: ${esc(c.s)} · ${mnt(p.p)}</small>', '<small>Хэмжээ: ${esc(c.s)}${c.cl?" · "+esc(c.cl):""} · ${mnt(p.p)}</small>'),
(' const items=cart.map(c=>{const p=find(c.id);return{id:c.id,n:p.n,s:c.s,q:c.q,p:p.p}});',
 ' const items=cart.map(c=>{const p=find(c.id);return c.cl?{id:c.id,n:p.n,s:c.s,cl:c.cl,q:c.q,p:p.p}:{id:c.id,n:p.n,s:c.s,q:c.q,p:p.p}});'),
# cards: colour dots; products with colours open the window instead of quick-adding
('<div class="price"><b>${mnt(p.p)}</b>${p.o>p.p?`<s>${mnt(p.o)}</s>`:""}</div>\n  ${out?"":',
 '<div class="price"><b>${mnt(p.p)}</b>${p.o>p.p?`<s>${mnt(p.o)}</s>`:""}</div>${(p.cols||[]).length?`<div class="cdots" title="${esc(p.cols.map(c=>c.n).join(", "))}">${p.cols.slice(0,7).map(c=>`<i style="background:${esc(c.h)}"></i>`).join("")}${p.cols.length>7?`<small>+${p.cols.length-7}</small>`:""}</div>`:""}\n  ${out?"":'),
(':sz.length===1?`<button class="add" data-add="${esc(p.id)}">Сагсанд нэмэх</button>`:',
 ':sz.length===1&&!(p.cols||[]).length?`<button class="add" data-add="${esc(p.id)}">Сагсанд нэмэх</button>`:(p.cols||[]).length&&sz.length===1?`<button class="add" data-open="${esc(p.id)}">Өнгө сонгох</button>`:'),
# styles
('.sumbox{',
 '.cols{display:flex;flex-wrap:wrap;gap:8px}.clr{display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:0 12px 0 8px;border-radius:99px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);cursor:pointer;font-weight:500}.clr i,.cpre i{width:22px;height:22px;border-radius:99px;box-shadow:inset 0 0 0 1px #0003}.clr[aria-pressed=true]{border-color:var(--or);box-shadow:0 0 0 2px var(--or)}'
 '.cdots{display:flex;align-items:center;gap:4px}.cdots i{width:14px;height:14px;border-radius:99px;box-shadow:inset 0 0 0 1px #0003}.cdots small{font-size:12px;color:var(--mut)}'
 '.colrow{display:grid;grid-template-columns:44px minmax(0,1fr) 44px auto auto;gap:8px;align-items:center;margin-bottom:8px}.colrow input[type=color]{width:44px;height:40px;padding:0;border:1.5px solid var(--line);border-radius:8px;background:none}.colrow input:not([type]){min-height:40px;border-radius:8px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);padding:0 10px;font-size:15px;width:100%}.cthumb{width:44px;height:40px;border-radius:8px;overflow:hidden;background:var(--soft)}.cthumb img{width:100%;height:100%;object-fit:cover}'
 '.cpres{display:flex;flex-wrap:wrap;gap:6px}.cpre{display:inline-flex;align-items:center;gap:6px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);border-radius:99px;padding:4px 10px 4px 5px;font-size:13px;cursor:pointer}.cpre i{width:16px;height:16px}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:80])
    h = h.replace(a, b)
# colour shown wherever an ordered item is listed
for a, b in [('(${esc(i.s)})', '(${esc(i.s)}${i.cl?" · "+esc(i.cl):""})'),
             ('(${i.s})', '(${i.s}${i.cl?" · "+i.cl:""})'),
             ('${esc(i.s)} × ${num(i.q)}', '${esc(i.s)}${i.cl?" · "+esc(i.cl):""} × ${num(i.q)}'),
             ('(${esc(x.s)})', '(${esc(x.s)}${x.cl?" · "+esc(x.cl):""})')]:
    assert h.count(a) >= 1, a
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)

# backend: keep a valid colour on the order line, Telegram and tracking show it
p = 'netlify/lib/core.mjs'; s = open(p).read()
a = '    items.push({ ...it, q, p: Math.max(0, Math.round(numv(p.p))), n: String(p.n || it.n || "").slice(0, 90), s: String(it.s ?? "").slice(0, 12) });'
b = ('    const cl = Array.isArray(p.cols) && p.cols.some((c) => c && c.n === it.cl) ? String(it.cl).slice(0, 24) : "";\n'
     '    const line = { ...it, q, p: Math.max(0, Math.round(numv(p.p))), n: String(p.n || it.n || "").slice(0, 90), s: String(it.s ?? "").slice(0, 12) };\n'
     '    if (cl) line.cl = cl; else delete line.cl;\n'
     '    items.push(line);')
assert s.count(a) == 1; s = s.replace(a, b)
a = 'items: (o.items || []).map((i) => ({ n: i.n, s: i.s, q: i.q }))'
assert s.count(a) == 1; s = s.replace(a, 'items: (o.items || []).map((i) => ({ n: i.n, s: i.s, cl: i.cl || "", q: i.q }))')
open(p, 'w').write(s)
p = 'netlify/lib/integrations.mjs'; s = open(p).read()
a = '.map((i) => `• ${esc(i.n)} (${esc(i.s)}) × '
assert s.count(a) == 1; s = s.replace(a, '.map((i) => `• ${esc(i.n)} (${esc(i.s)}${i.cl ? " · " + esc(i.cl) : ""}) × ')
open(p, 'w').write(s)
print('PATCHED')

"""Per-size stock: product.ss = {size: count}; product.stock stays the total."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
# --- model: parse ss, total stock = sum of sizes when ss is set
('stock:x.stock===""||x.stock==null?null:Math.max(0,Math.floor(num(x.stock))),img:okImg(x.img)',
 'stock:x.stock===""||x.stock==null?null:Math.max(0,Math.floor(num(x.stock))),ss:null,img:okImg(x.img)'),
('const clean=(id,x)=>{x=x||{};return{',
 'const cleanSS=(sizes,ss)=>{if(!ss||typeof ss!=="object"||Array.isArray(ss))return null;const o={};let any=false;for(const s of sizes){const v=ss[s];if(v!==""&&v!=null&&isFinite(v)){o[s]=Math.max(0,Math.floor(num(v)));any=true}}return any?o:null};\n'
 'const withSS=(p,x)=>{const ss=cleanSS(p.sizes,x&&x.ss);if(ss){p.ss=ss;p.stock=Object.values(ss).reduce((a,b)=>a+b,0)}return p};\n'
 'const szLeft=(p,s)=>p.ss?(p.ss[s]??0):(p.stock==null?Infinity:p.stock);\n'
 'const clean=(id,x)=>withSS(clean0(id,x),x);\nconst clean0=(id,x)=>{x=x||{};return{'),
# --- storefront card: strike sold-out sizes
('<p class="szline">Хэмжээ: ${sz.map(esc).join(", ")}</p>',
 '<p class="szline">Хэмжээ: ${sz.map(s=>szLeft(p,s)===0?`<s title="Дууссан">${esc(s)}</s>`:esc(s)).join(", ")}</p>'),
# --- product modal: disable sold-out sizes, per-size "only N left", qty cap
('const renderPm=()=>{const p=find(pmId);if(!p)return closePm();const out=p.stock===0;',
 'const renderPm=()=>{const p=find(pmId);if(!p)return closePm();const out=p.stock===0;if(pmSz&&szLeft(p,pmSz)===0)pmSz="";const left=pmSz?szLeft(p,pmSz):Infinity;if(pmQ>left)pmQ=Math.max(1,left);'),
('${p.sizes.map(s=>`<button type="button" class="sz" data-pms="${esc(s)}" aria-pressed="${pmSz===s}">${esc(s)}</button>`).join("")}',
 '${p.sizes.map(s=>szLeft(p,s)===0?`<button type="button" class="sz soldout" disabled aria-label="${esc(s)} дууссан">${esc(s)}</button>`:`<button type="button" class="sz" data-pms="${esc(s)}" aria-pressed="${pmSz===s}">${esc(s)}</button>`).join("")}'),
(' ${p.stock!=null&&p.stock>0&&p.stock<=3?`<p class="hint">Зөвхөн ${p.stock} ширхэг үлдсэн</p>`:""}',
 ' ${p.ss?(pmSz&&left<=3?`<p class="hint">${esc(pmSz)} хэмжээ зөвхөн ${left} ширхэг үлдсэн</p>`:""):(p.stock!=null&&p.stock>0&&p.stock<=3?`<p class="hint">Зөвхөн ${p.stock} ширхэг үлдсэн</p>`:"")}'),
(' if(b.dataset.pmq){pmQ=Math.max(1,Math.min(20,pmQ+ +b.dataset.pmq));renderPm();return}',
 ' if(b.dataset.pmq){const pp=find(pmId),lim=pp&&pmSz?Math.min(20,szLeft(pp,pmSz)):20;pmQ=Math.max(1,Math.min(lim,pmQ+ +b.dataset.pmq));renderPm();return}'),
# --- cart: never exceed what is left of that size
('const addToCart=(id,sz,qn,quiet)=>{const p=find(id);if(!p||p.stock===0)return;const f=cart.find(c=>c.id===id&&c.s===sz);f?f.q+=qn:cart.push({id,s:sz,q:qn});renderCart();',
 'const addToCart=(id,sz,qn,quiet)=>{const p=find(id);if(!p||p.stock===0)return;const left=szLeft(p,sz);if(left===0){toast(`${sz} хэмжээ дууссан байна`);return}const f=cart.find(c=>c.id===id&&c.s===sz);const have=f?f.q:0;if(have+qn>left){qn=left-have;if(qn<=0){toast(`${sz} хэмжээ ${left} ширхэг л үлдсэн`);return}toast(`${sz} хэмжээ ${left} ширхэг л үлдсэн`)}f?f.q+=qn:cart.push({id,s:sz,q:qn});renderCart();'),
# --- styles
('.sz[aria-pressed=true]{',
 '.sz.soldout{opacity:.45;text-decoration:line-through;cursor:not-allowed}.szline s{opacity:.55}.ssgrid{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}.ssgrid label{display:grid;gap:2px;font-size:13px;width:84px}.ssgrid input{width:100%}.ssrow{display:flex;flex-wrap:wrap;gap:4px;justify-content:flex-end;margin-top:4px}.ssrow span{display:inline-flex;align-items:center;gap:2px;font-size:12px;border:1px solid var(--line);border-radius:8px;padding:1px 2px 1px 6px}.ssrow span.z{color:#c0392b;border-color:#c0392b66}.ssrow button{min-width:22px;min-height:22px;padding:0;border:0;background:none;color:inherit;cursor:pointer;font-weight:700}\n.sz[aria-pressed=true]{'),
# --- editor: per-size stock inputs
('<label for="f-stock">Хэдэн ширхэг байгаа вэ?<input id="f-stock" type="number" min="0" step="1" inputmode="numeric" placeholder="10"></label>',
 '<label for="f-stock">Нийт хэдэн ширхэг байгаа вэ?<input id="f-stock" type="number" min="0" step="1" inputmode="numeric" placeholder="10"><span class="msg" id="f-stockhint" style="margin:0;font-weight:400"></span></label>'),
('<label class="full" for="f-d">Товч тайлбар',
 '<div class="full"><b style="font-size:14px">Хэмжээ тус бүрийн үлдэгдэл</b><span class="msg" style="display:block;margin:2px 0 0">Бөглөвөл нийт тоо автоматаар нийлбэр болно. Хоосон орхивол дээрх нийт тоог ашиглана.</span><div class="ssgrid" id="f-ss"></div></div>\n            <label class="full" for="f-d">Товч тайлбар'),
(' else{$("f-brand").value="Workman";$("f-c").value="#ff6a13";$("f-act").checked=true}\n',
 ' else{$("f-brand").value="Workman";$("f-c").value="#ff6a13";$("f-act").checked=true}\n editSS=p&&p.ss?{...p.ss}:{};renderSS();\n'),
('$("prodForm").addEventListener("click",e=>{const b=e.target.closest("[data-pre]");if(b)$("f-sz").value=b.dataset.pre});',
 'let editSS={};\nconst szList=()=>{const a=$("f-sz").value.split(",").map(s=>s.trim()).filter(Boolean);return a.length?a.slice(0,10):["Нэг хэмжээ"]};\n'
 'const ssSum=()=>{const v=szList().map(s=>editSS[s]).filter(x=>x!==""&&x!=null);return v.length?v.reduce((a,b)=>a+num(b),0):null};\n'
 'const syncStock=()=>{const t=ssSum();const f=$("f-stock");if(t==null){f.readOnly=false;$("f-stockhint").textContent=""}else{f.value=t;f.readOnly=true;$("f-stockhint").textContent="Хэмжээнүүдийн нийлбэр"}};\n'
 'const renderSS=()=>{$("f-ss").innerHTML=szList().map(s=>`<label>${esc(s)}<input type="number" min="0" step="1" inputmode="numeric" data-ssz="${esc(s)}" value="${editSS[s]??""}" placeholder="—"></label>`).join("");syncStock()};\n'
 '$("f-ss").addEventListener("input",e=>{const i=e.target.closest("[data-ssz]");if(!i)return;editSS[i.dataset.ssz]=i.value===""?"":Math.max(0,Math.floor(num(i.value)));syncStock()});\n'
 '$("f-sz").addEventListener("input",renderSS);\n'
 '$("prodForm").addEventListener("click",e=>{const b=e.target.closest("[data-pre]");if(b){$("f-sz").value=b.dataset.pre;renderSS()}});'),
(' if(!data.sizes.length)data.sizes=["Нэг хэмжээ"];\n',
 ' if(!data.sizes.length)data.sizes=["Нэг хэмжээ"];\n {const ss={};for(const s of data.sizes){const v=editSS[s];if(v!==""&&v!=null)ss[s]=Math.max(0,Math.floor(num(v)))}if(Object.keys(ss).length){data.ss=ss;data.stock=Object.values(ss).reduce((a,b)=>a+b,0)}else data.ss=null}\n'),
# --- admin table: per-size chips with -/+
('<td class="r"><div class="stk"><button class="mini-btn" data-st="${esc(p.id)}|-1" aria-label="Хасах">−</button><b class="${p.stock===0?"red":p.stock!=null&&p.stock<=3?"amb":""}">${p.stock==null?"—":p.stock}</b><button class="mini-btn" data-st="${esc(p.id)}|1" aria-label="Нэмэх">+</button></div></td>',
 '<td class="r">${p.ss?`<b class="${p.stock===0?"red":p.stock<=3?"amb":""}">${p.stock}</b> <span class="msg">нийт</span><div class="ssrow">${p.sizes.map(s=>`<span class="${(p.ss[s]??0)===0?"z":""}">${esc(s)}: <b>${p.ss[s]??0}</b><button type="button" data-sst="${esc(p.id)}|${esc(s)}|-1" aria-label="${esc(s)} хасах">−</button><button type="button" data-sst="${esc(p.id)}|${esc(s)}|1" aria-label="${esc(s)} нэмэх">+</button></span>`).join("")}</div>`:`<div class="stk"><button class="mini-btn" data-st="${esc(p.id)}|-1" aria-label="Хасах">−</button><b class="${p.stock===0?"red":p.stock!=null&&p.stock<=3?"amb":""}">${p.stock==null?"—":p.stock}</b><button class="mini-btn" data-st="${esc(p.id)}|1" aria-label="Нэмэх">+</button></div>`}</td>'),
('  if(b.dataset.st){const [id,d]=b.dataset.st.split("|");',
 '  if(b.dataset.sst){const [id,s,d]=b.dataset.sst.split("|");const p=find(id);if(p&&p.ss){const ss={...p.ss,[s]:Math.max(0,(p.ss[s]??0)+ +d)};await db.doc("products/"+id).update({ss,stock:Object.values(ss).reduce((a,c)=>a+c,0)})}}\n  if(b.dataset.st){const [id,d]=b.dataset.st.split("|");'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

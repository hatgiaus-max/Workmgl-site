"""Admin can add and remove sizes right in the per-size stock grid: × on each size, a box to type a new size,
one-tap buttons for the usual sizes that are missing. Up to 15 sizes per product."""
h = open('public/index.html', encoding='utf-8').read()
STD = ["XS", "S", "M", "L", "LL", "XL", "2XL", "3XL", "4XL", "5XL", "Нэг хэмжээ"]
reps = [
('.slice(0,10):["Нэг хэмжээ"]', '.slice(0,15):["Нэг хэмжээ"]'),          # clean0 (first) …
('maxlength="80"><span class="presets">', 'maxlength="160"><span class="presets">'),
('<b style="font-size:14px">Хэмжээ тус бүрийн үлдэгдэл</b>', '<b style="font-size:14px">Хэмжээ ба үлдэгдэл</b>'),
('Бөглөвөл нийт тоо автоматаар нийлбэр болно. Хоосон орхивол дээрх нийт тоог ашиглана.</span><div class="ssgrid" id="f-ss"></div></div>',
 'Хэмжээ нэмэх, × дарж хасах боломжтой. Үлдэгдэл бөглөвөл нийт тоо автоматаар нийлбэр болно.</span><div class="ssgrid" id="f-ss"></div>'
 '<div class="szadd"><input id="f-sznew" maxlength="12" placeholder="Шинэ хэмжээ: XL, 6XL, 42…" aria-label="Шинэ хэмжээ"><button type="button" class="mini-btn" id="f-szaddb">+ Хэмжээ нэмэх</button></div>'
 '<div class="szq" id="f-szq"></div></div>'),
('const renderSS=()=>{$("f-ss").innerHTML=szList().map(s=>`<label>${esc(s)}<input type="number" min="0" step="1" inputmode="numeric" data-ssz="${esc(s)}" value="${editSS[s]??""}" placeholder="—"></label>`).join("");syncStock()};',
 'const szRaw=()=>$("f-sz").value.split(",").map(s=>s.trim()).filter(Boolean);\n'
 'const szSet=a=>{$("f-sz").value=a.join(", ");renderSS()};\n'
 f'const SZSTD={STD!r};\n'.replace("'", '"') +
 'const renderSS=()=>{const raw=szRaw();$("f-ss").innerHTML=szList().map(s=>`<label class="sscell">${esc(s)}${raw.length?`<button type="button" class="szx" data-szrm="${esc(s)}" aria-label="${esc(s)} хэмжээг хасах">×</button>`:""}<input type="number" min="0" step="1" inputmode="numeric" data-ssz="${esc(s)}" value="${editSS[s]??""}" placeholder="—"></label>`).join("");\n'
 ' const miss=SZSTD.filter(s=>!raw.includes(s));$("f-szq").innerHTML=miss.length&&raw.length<15?`<span class="msg">Хурдан нэмэх:</span>${miss.map(s=>`<button type="button" class="cpre" data-szq="${esc(s)}">+ ${esc(s)}</button>`).join("")}`:"";syncStock()};\n'
 'const szAdd=v=>{v=String(v||"").trim().slice(0,12);if(!v)return;const a=szRaw().filter(s=>s!=="Нэг хэмжээ"||v==="Нэг хэмжээ");if(a.some(s=>s.toLowerCase()===v.toLowerCase())){$("pmsg").textContent=`“${v}” хэмжээ аль хэдийн байна.`;return}if(a.length>=15){$("pmsg").textContent="15-аас олон хэмжээ нэмэх боломжгүй.";return}$("pmsg").textContent="";const o=k=>{const i=SZSTD.indexOf(k);return i<0?100:i};szSet(v==="Нэг хэмжээ"?[v]:[...a,v].map((k,i)=>({k,i})).sort((x,y)=>(o(x.k)-o(y.k))||(x.i-y.i)).map(x=>x.k))};\n'
 '$("f-szaddb").addEventListener("click",()=>{szAdd($("f-sznew").value);$("f-sznew").value="";$("f-sznew").focus()});\n'
 '$("f-sznew").addEventListener("keydown",e=>{if(e.key==="Enter"){e.preventDefault();$("f-szaddb").click()}});\n'
 '$("f-szq").addEventListener("click",e=>{const b=e.target.closest("[data-szq]");if(b)szAdd(b.dataset.szq)});\n'
 '$("f-ss").addEventListener("click",e=>{const b=e.target.closest("[data-szrm]");if(!b)return;e.preventDefault();const s=b.dataset.szrm;delete editSS[s];szSet(szRaw().filter(x=>x!==s))});'),
('.sumbox{',
 '.sscell{position:relative}.szx{position:absolute;top:-2px;right:-4px;width:22px;height:22px;border-radius:99px;border:1.5px solid var(--line);background:var(--bg);color:var(--mut);font-size:14px;line-height:1;cursor:pointer;padding:0}.szx:hover{color:#c0392b;border-color:#c0392b}'
 '.szadd{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}.szadd input{flex:1 1 180px;min-height:42px;border-radius:10px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);font-size:15px;padding:0 12px}'
 '.szq{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}.szq .msg{margin-right:2px}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    if a.startswith('.slice(0,10)'):
        assert c == 2, c
        h = h.replace(a, b)
        continue
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

"""UI/UX round 2: product photo gallery, size finder, low-stock label, short checkout for returning
customers, compact mobile hero, loading skeletons, admin new-order sound + notification, duplicate product."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
# ---------- gallery: data, editor, product window ----------
('img:okImg(x.img),', 'img:okImg(x.img),imgs:Array.isArray(x.imgs)?x.imgs.map(okImg).filter(Boolean).slice(0,8):[],'),
('            <div class="full imgrow"><div class="thumb" id="f-tprev"',
 '            <div class="full"><b style="font-size:14px">Нэмэлт зураг (заавал биш, 8 хүртэл)</b><p class="msg" style="margin:2px 0 8px">Ар тал, дотор тал, шошго гэх мэт. Дэлгэрэнгүй цонхонд гүйлгэж харагдана.</p><div class="xgal" id="f-xgal"></div><label for="f-ximg" class="mini-btn" style="display:inline-flex;align-items:center;cursor:pointer">+ Зураг нэмэх<input id="f-ximg" type="file" accept="image/*" multiple hidden></label></div>\n'
 '            <div class="full imgrow"><div class="thumb" id="f-tprev"'),
('const openProd=id=>{const p=id?find(id):null;editId=p?p.id:null;editImg=p?p.img:"";',
 'let editImgs=[];const prevX=()=>{$("f-xgal").innerHTML=editImgs.map((x,i)=>`<span><img src="${esc(imgSrc(x))}" alt=""><button type="button" data-xrm="${i}" aria-label="Зураг хасах">×</button></span>`).join("")};\n'
 'const openProd=(id,dup)=>{const p=id?find(id):null;editId=p&&!dup?p.id:null;editImgs=p&&Array.isArray(p.imgs)?p.imgs.slice():[];prevX();editImg=p?p.img:"";'),
(' prevImg();prevTry();sheet(p?"Бараа засах":"Шинэ бараа","shProd");',
 ' if(dup&&p)$("f-n").value=(p.n+" (хуулбар)").slice(0,90);\n prevImg();prevTry();sheet(p?(dup?"Бараа хуулж нэмэх":"Бараа засах"):"Шинэ бараа","shProd");'),
('img:editImg,tryImg:editTry,', 'img:editImg,imgs:editImgs.slice(0,8),tryImg:editTry,'),
('$("f-noimg").addEventListener("click",()=>{editImg="";prevImg()});',
 '$("f-noimg").addEventListener("click",()=>{editImg="";prevImg()});\n'
 '$("f-xgal").addEventListener("click",e=>{const b=e.target.closest("[data-xrm]");if(b){editImgs.splice(+b.dataset.xrm,1);prevX()}});\n'
 '$("f-ximg").addEventListener("change",async e=>{const fs=[...e.target.files].slice(0,8-editImgs.length);e.target.value="";if(!fs.length)return;if(!assets){$("pmsg").textContent="Зураг оруулах эрх алга.";return}\n'
 ' for(const [i,f] of fs.entries()){$("pmsg").textContent=`Зураг хуулж байна (${i+1}/${fs.length})…`;try{const r=await assets.upload(f);editImgs.push(r.id);prevX()}catch(err){$("pmsg").textContent="Зарим зураг хуулж чадсангүй."}}\n'
 ' $("pmsg").textContent="Зураг орлоо. Хадгалах товчийг дарна уу."});'),
(' $("pmBody").innerHTML=`<div class="pmpic">${look(p)}${p.t!=null?`<span class="temp">${p.t}°C хүртэл дулаан</span>`:""}</div>',
 ' const gl=[p.img,...(p.imgs||[])].filter(Boolean);\n'
 ' $("pmBody").innerHTML=`<div class="pmpic">${gl.length>1?`<div class="gal" id="gal">${gl.map((x,i)=>`<img src="${esc(imgSrc(x))}" alt="${esc(p.n)} ${i+1}" ${i?\'loading="lazy"\':""}>`).join("")}</div><span class="gcount" id="gcount">1 / ${gl.length}</span>`:look(p)}${p.t!=null?`<span class="temp">${p.t}°C хүртэл дулаан</span>`:""}</div>'),
# ---------- size finder in the product window ----------
(' <div class="pmrow"><b>2. Тоо ширхэг</b></div>',
 ' ${CT.show.size&&p.sizes.length>1&&CT.sizeRows.length?`<details class="szhelp"><summary>Аль хэмжээ тохирохыг олох</summary><div class="szf"><label>Өндөр, см<input id="szH" type="number" inputmode="numeric" min="120" max="220" placeholder="175"></label><label>Цээжний тойрог, см<input id="szC" type="number" inputmode="numeric" min="60" max="160" placeholder="заавал биш"></label><button type="button" class="btn line" data-szcalc="1">Олох</button></div><p class="hint" id="szOut"></p></details>`:""}\n'
 ' <div class="pmrow"><b>2. Тоо ширхэг</b></div>'),
('$("pmBody").addEventListener("click",e=>{const b=e.target.closest("button,a");if(!b)return;',
 'const rng=s=>{const m=String(s||"").match(/(\\d+)\\D+(\\d+)/);return m?[+m[1],+m[2]]:null};\n'
 'const findSize=(p,hgt,chest)=>{let best=null;for(const r of CT.sizeRows){const nm=String(r[0]||"").split(/[\\s(]/)[0];if(!p.sizes.includes(nm))continue;const hr=rng(r[2]),cr=rng(r[3]);\n'
 ' const sc=(chest&&cr?(chest<cr[0]?cr[0]-chest:chest>cr[1]?chest-cr[1]:0)*2:0)+(hgt&&hr?(hgt<hr[0]?hr[0]-hgt:hgt>hr[1]?hgt-hr[1]:0):0);if(!best||sc<best.sc)best={nm,sc}}return best&&best.nm};\n'
 '$("pmBody").addEventListener("scroll",e=>{const g=e.target;if(g.id!=="gal")return;const i=Math.round(g.scrollLeft/g.clientWidth)+1;const c=$("gcount");if(c)c.textContent=`${i} / ${g.children.length}`},true);\n'
 '$("pmBody").addEventListener("click",e=>{const b=e.target.closest("button,a");if(!b)return;\n'
 ' if(b.dataset.szcalc){const p=find(pmId),hg=num($("szH").value),ch=num($("szC").value);if(!p)return;if(!(hg>=120)&&!(ch>=60)){$("szOut").textContent="Өндөр эсвэл цээжний тойргоо бичнэ үү.";return}\n'
 '  const s=findSize(p,hg>=120?hg:0,ch>=60?ch:0);if(!s){$("szOut").textContent="Хүснэгтээс олдсонгүй. Бидэнтэй холбогдоорой.";return}\n'
 '  const ok=szLeft(p,s)!==0;if(ok)pmSz=s;const hv=$("szH").value,cv=$("szC").value;renderPm();const d=$("pmBody").querySelector(".szhelp");if(d){d.open=true;$("szH").value=hv;$("szC").value=cv}\n'
 '  $("szOut").innerHTML=`Танд <b>${esc(s)}</b> хэмжээ тохирох магадлалтай${ok?" (сонгосон)":", гэхдээ дууссан байна"}. Дотор нь зузаан хувцас өмсөх бол нэг том авна уу.`;return}'),
# ---------- low stock on cards ----------
('  ${out?"":`<p class="szline">Хэмжээ: ${sz.filter(s=>szLeft(p,s)!==0).map(esc).join(", ")}</p>`}',
 '  ${out?"":`<p class="szline">Хэмжээ: ${sz.filter(s=>szLeft(p,s)!==0).map(esc).join(", ")}</p>`}${!out&&p.stock!=null&&p.stock<=3?`<p class="low">Сүүлийн ${p.stock} ширхэг</p>`:""}'),
# ---------- loading skeletons ----------
(' if(!ready){$("grid").innerHTML=`<div class="empty">Бараа ачаалж байна…</div>`;return}',
 ' if(!ready){$("grid").innerHTML=Array(6).fill(`<div class="card sk" aria-hidden="true"><div class="pic"></div><div class="body"><i></i><i></i><i style="width:40%"></i></div></div>`).join("");return}'),
# ---------- returning customers: short checkout ----------
('        <label for="ph">Утасны дугаар<input id="ph"',
 '        <div class="knownme" id="knownMe"><div id="knownTxt"></div><button type="button" class="linkbtn" id="editMe">Өөрчлөх</button></div>\n'
 '        <label for="ph">Утасны дугаар<input id="ph"'),
(' if(!ok){const f=$("order").querySelector("[aria-invalid=true]");if(f)f.focus();return}',
 ' if(!ok){$("order").classList.remove("known");const f=$("order").querySelector("[aria-invalid=true]");if(f)f.focus();return}'),
# ---------- admin: duplicate product ----------
('<button class="mini-btn" data-ed="${esc(p.id)}">Засах</button>',
 '<button class="mini-btn" data-ed="${esc(p.id)}">Засах</button><button class="mini-btn" data-dup="${esc(p.id)}" title="Ижил бараа хуулж шинээр нэмэх">Хуулах</button>'),
('  if(b.dataset.ed)openProd(b.dataset.ed);',
 '  if(b.dataset.ed)openProd(b.dataset.ed);\n  if(b.dataset.dup)openProd(b.dataset.dup,true);'),
# ---------- admin: sound + browser notification for new orders ----------
('if(fresh.length)toast(`Шинэ захиалга ирлээ: ${fresh[0].name}, ${mnt(fresh[0].total)}`',
 'if(fresh.length){ding();notifyNew(fresh[0])}if(fresh.length)toast(`Шинэ захиалга ирлээ: ${fresh[0].name}, ${mnt(fresh[0].total)}`'),
('let AUTH=null,seenOrd=null;',
 'let actx=null;const ding=()=>{try{actx=actx||new (window.AudioContext||window.webkitAudioContext)();const t=actx.currentTime;[880,1320].forEach((f,i)=>{const o=actx.createOscillator(),g=actx.createGain();o.frequency.value=f;g.gain.setValueAtTime(.0001,t+i*.18);g.gain.exponentialRampToValueAtTime(.25,t+i*.18+.02);g.gain.exponentialRampToValueAtTime(.0001,t+i*.18+.16);o.connect(g).connect(actx.destination);o.start(t+i*.18);o.stop(t+i*.18+.17)})}catch(e){}};\n'
 'const notifyNew=o=>{try{if(document.hidden&&"Notification" in window&&Notification.permission==="granted"){const n=new Notification(`Шинэ захиалга ${ordNo(o)}`,{body:`${o.name} · ${mnt(o.total)}`,tag:"wm-order"});n.onclick=()=>{window.focus();n.close()}}}catch(e){}};\n'
 'document.addEventListener("click",()=>{if(!isAdmin)return;try{actx=actx||new (window.AudioContext||window.webkitAudioContext)();if(actx.state==="suspended")actx.resume()}catch(e){}if("Notification" in window&&Notification.permission==="default")Notification.requestPermission()});\n'
 'let AUTH=null,seenOrd=null;'),
# ---------- styles ----------
('.sumbox{',
 '.gal{position:absolute;inset:0;display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}.gal::-webkit-scrollbar{display:none}.gal img{position:static!important;flex:0 0 100%;width:100%;height:100%;object-fit:contain;scroll-snap-align:center}'
 '.gcount{position:absolute;right:12px;bottom:12px;background:#000a;color:#fff;font-size:12px;font-weight:700;padding:3px 8px;border-radius:99px}'
 '.xgal{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px}.xgal span{position:relative;width:72px;height:72px;border-radius:8px;overflow:hidden;background:var(--soft)}.xgal img{width:100%;height:100%;object-fit:cover}.xgal button{position:absolute;top:2px;right:2px;width:24px;height:24px;border-radius:99px;border:0;background:#000b;color:#fff;cursor:pointer;line-height:1}'
 '.szhelp{margin:4px 0 2px;border:1.5px dashed var(--line);border-radius:12px;padding:8px 12px}.szhelp summary{cursor:pointer;font-weight:600;color:var(--ind)}.szf{display:grid;grid-template-columns:1fr 1fr auto;gap:8px;align-items:end;margin-top:10px}.szf label{display:grid;gap:4px;font-size:13px}.szf input{min-height:44px;border-radius:10px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);font-size:16px;padding:0 10px;width:100%}'
 '.card .low{color:#c0392b;font-size:13px;font-weight:700;margin:0}'
 '.sk .pic,.sk i{background:linear-gradient(90deg,var(--soft) 25%,color-mix(in srgb,var(--soft) 60%,var(--bg)) 50%,var(--soft) 75%);background-size:200% 100%;animation:skm 1.2s infinite}.sk i{display:block;height:12px;border-radius:6px}.sk .body{min-height:120px}@keyframes skm{to{background-position:-200% 0}}'
 '.knownme{display:none;align-items:center;justify-content:space-between;gap:10px;border:1.5px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:12px;font-size:14px}#order.known .knownme{display:flex}#order.known label[for=ph],#order.known label[for=nm],#order.known #adWrap{display:none}'
 '@media(max-width:700px){.hero .fig.fig{height:250px}.szf{grid-template-columns:1fr 1fr}.szf .btn{grid-column:1/-1}}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:80])
    h = h.replace(a, b)

# returning customers: when name/phone/address are already saved, show a one-line summary instead of the fields
a = '["ph","nm","ad"].forEach(i=>$(i).addEventListener("input",()=>fieldErr(i,"")));'
assert h.count(a) == 1
h = h.replace(a, a + '''
const knownSync=()=>{const ph=$("ph").value.replace(/\\D/g,""),nm=$("nm").value.trim(),ad=$("ad").value.trim();const ok=ph.length>=8&&nm&&(mth()==="pick"||ad.length>=5);
 if(!ok){$("order").classList.remove("known");return false}$("knownTxt").innerHTML=`<b>${esc(nm)}</b> · ${esc($("ph").value)}${mth()==="pick"?"":`<br><span class="msg">${esc(ad)}</span>`}`;return true};
if(knownSync())$("order").classList.add("known");
$("editMe").addEventListener("click",()=>{$("order").classList.remove("known");setTimeout(()=>$("ph").focus(),30)});
$("order").addEventListener("change",e=>{if(e.target.name==="mth"&&$("order").classList.contains("known"))knownSync()});''')
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

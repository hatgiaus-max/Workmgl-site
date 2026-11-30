"""Customer order tracking section, server totals + clear errors on checkout, SEO tags, image shrinking on upload."""
h = open('public/index.html', encoding='utf-8').read()
TRACK = '''<section class="band" id="track">
  <div class="wrap two">
    <div><h2>Захиалга шалгах</h2><p>Утасны дугаар болон захиалгын дугаараа оруулаад захиалгынхаа явцыг харна уу. Захиалгын дугаар захиалга өгсний дараа гарсан <b>#</b> тэмдэгтэй тоо байна.</p></div>
    <div><form id="trackForm" class="trackf" novalidate>
      <label for="tr-ph">Утасны дугаар<input id="tr-ph" inputmode="tel" autocomplete="tel" maxlength="20" placeholder="9911 2233"></label>
      <label for="tr-no">Захиалгын дугаар<input id="tr-no" inputmode="numeric" maxlength="8" placeholder="12"></label>
      <button class="btn o" type="submit">Шалгах</button>
    </form><div id="trackOut" aria-live="polite"></div></div>
  </div>
</section>

<section class="band contact" id="contact">'''
reps = [
# SEO
('<title>WORKMGL</title>',
 '<title>WORKMGL · Японы Workman ажлын болон өвлийн хувцас</title>\n<link rel="canonical" href="https://www.workmgl.mn/">'),
('<meta property="og:image" content="og.png">',
 '<meta property="og:image" content="https://www.workmgl.mn/og.png">\n<meta property="og:url" content="https://www.workmgl.mn/">\n<meta property="og:site_name" content="WORKMGL">\n<meta property="og:locale" content="mn_MN">\n<meta name="twitter:card" content="summary_large_image">\n'
 '<script type="application/ld+json">{"@context":"https://schema.org","@type":"ClothingStore","name":"WORKMGL","url":"https://www.workmgl.mn/","image":"https://www.workmgl.mn/og.png","description":"Японы Workman брэндийн дулаан хүрэм, гутал, ажлын хувцас. Улаанбаатарт хүргэлттэй.","address":{"@type":"PostalAddress","addressLocality":"Улаанбаатар","addressCountry":"MN"}}</script>'),
# nav + footer links
('<a href="#contact" data-sec="contact">Холбоо барих</a></div>',
 '<a href="#contact" data-sec="contact">Холбоо барих</a><a href="#track">Захиалга шалгах</a></div>'),
('<footer><div class="wrap"><span>',
 '<footer><div class="wrap"><a href="#track" class="trlink">Захиалга шалгах</a><span>'),
# tracking section
('<section class="band contact" id="contact">', TRACK),
# styles
('.sumbox{',
 '.trackf{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.7fr) auto;gap:10px;align-items:end}.trackf label{display:grid;gap:6px;font-weight:600;font-size:14px}.trackf input{min-height:48px;border-radius:10px;border:1.5px solid var(--line);background:var(--bg);color:var(--ink);font-size:16px;padding:0 12px;width:100%}'
 '.trk{margin-top:16px;border:1.5px solid var(--line);border-radius:14px;padding:16px}.trk h3{margin:0 0 12px}.trsteps{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px;list-style:none;padding:0;margin:0 0 12px;counter-reset:t}'
 '.trsteps li{counter-increment:t;font-size:13px;line-height:1.25;overflow-wrap:anywhere;text-align:center;padding-top:34px;position:relative;color:var(--mut)}.trsteps li:before{content:counter(t);position:absolute;top:0;left:50%;transform:translateX(-50%);width:28px;height:28px;border-radius:99px;display:grid;place-items:center;background:var(--soft);font-weight:700}'
 '.trsteps li.on{color:var(--ink);font-weight:700}.trsteps li.on:before{background:var(--or);color:#fff}.tritems{margin:8px 0;padding-left:18px}footer .trlink{color:inherit;font-weight:700}'
 '@media(max-width:600px){.trackf{grid-template-columns:minmax(0,1fr)}.trsteps li{font-size:11.5px}}\n.sumbox{'),
# checkout: use server totals, explain refusals instead of the offline fallback
(' if(FB&&db){try{const r=await db.doc("orders/"+o.id).set(o);if(r&&r.no)o.no=r.no;saved=true}catch(err){saved=false}}',
 ' let oerr="";if(FB&&db){try{const r=await db.doc("orders/"+o.id).set(o);if(r&&r.no)o.no=r.no;if(r&&r.total!=null){o.total=r.total;o.sub=r.sub;o.disc=r.disc;o.ship=r.ship}saved=true}catch(err){saved=false;oerr=err&&err.message||""}}\n'
 ' if(oerr==="rate_limited"||oerr==="bad_items"){btn.disabled=false;btn.textContent="Захиалга илгээх";toast(oerr==="rate_limited"?"Та саяхан хэд хэдэн захиалга өгсөн байна. 10 минутын дараа дахин оролдох эсвэл бидэн рүү залгана уу.":"Сагсанд байгаа зарим бараа дууссан эсвэл өөрчлөгдсөн байна. Хуудсаа шинэчлээд дахин оролдоно уу.");return}'),
(' <p class="center hint">Асуух зүйл байвал: <b>${esc(CFG.phone)}</b></p>',
 ' ${o.no?`<p class="center hint">Захиалгынхаа явцыг сайтын <b>“Захиалга шалгах”</b> хэсэгт утас болон <b>${no}</b> дугаараараа шалгана.</p>`:""}\n <p class="center hint">Асуух зүйл байвал: <b>${esc(CFG.phone)}</b></p>'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)

# prefill tracking after a saved order + tracking form logic (appended before the data section)
a = '/* ---------- data ---------- */'
assert h.count(a) == 1
h = h.replace(a, '''/* ---------- order tracking ---------- */
const TRS=["new","ok","ship","done"];
try{const m=JSON.parse(localStorage.getItem("tw-me")||"null");if(m&&m.p)$("tr-ph").value=m.p}catch(e){}
$("trackForm").addEventListener("submit",async e=>{e.preventDefault();const out=$("trackOut"),ph=$("tr-ph").value.replace(/\\D/g,""),no=$("tr-no").value.replace(/\\D/g,"");
 if(ph.length<8||!no){out.innerHTML=`<p class="msg">Утасны дугаар (8 орон) болон захиалгын дугаараа оруулна уу.</p>`;return}
 out.innerHTML=`<p class="msg">Шалгаж байна…</p>`;
 try{const r=await fetch(`/api/track?phone=${ph}&no=${no}`,{cache:"no-store"});const d=await r.json();
  if(!d||!d.found){out.innerHTML=`<p class="msg">Ийм захиалга олдсонгүй. Дугаараа шалгаад дахин оролдоно уу, эсвэл <b>${esc(CFG.phone)}</b> руу залгаарай.</p>`;return}
  const o=d.order,i=TRS.indexOf(o.status),pick=o.method==="pick";
  const lab=s=>({new:"Хүлээн авсан",ok:"Батлагдсан",ship:pick?"Бэлэн болсон":"Замд яваа",done:pick?"Хүлээж авсан":"Хүргэгдсэн",cancel:"Цуцалсан"})[s];
  out.innerHTML=`<div class="trk"><h3>Захиалга #${num(o.no)} · ${esc(lab(o.status)||o.status)}</h3>${o.status==="cancel"?`<p class="msg">Энэ захиалга цуцлагдсан байна. Асуух зүйл байвал ${esc(CFG.phone)} руу залгаарай.</p>`:`<ol class="trsteps">${TRS.map((s,j)=>`<li class="${j<=i?"on":""}">${esc(lab(s))}</li>`).join("")}</ol>`}
  <p>${o.paid?"✅ Төлбөр орсон":cashLike(o.pay)?"Төлбөрөө бараагаа хүлээн авахдаа төлнө":"⏳ Төлбөр хүлээгдэж байна"} · Нийт <b>${mnt(o.total)}</b></p>
  <ul class="tritems">${(o.items||[]).map(x=>`<li>${esc(x.n)} (${esc(x.s)}) × ${num(x.q)}</li>`).join("")}</ul><p class="hint">Захиалсан огноо: ${fmtDate(o.at)}</p></div>`;
 }catch(err){out.innerHTML=`<p class="msg">Шалгаж чадсангүй. Интернэтээ шалгаад дахин оролдоно уу.</p>`}});
/* ---------- data ---------- */''')
a = ' const no=o.no?"#"+o.no:"#"+o.id.slice(-6).toUpperCase();payRef=`${no} ${o.phone}`;'
assert h.count(a) == 1
h = h.replace(a, a + 'if(saved&&o.no){$("tr-ph").value=o.phone;$("tr-no").value=o.no}')
open('public/index.html', 'w', encoding='utf-8').write(h)

# shrink big photos in the browser before uploading (keeps PNG transparency via WebP)
p = 'public/store.js'; s = open(p, encoding='utf-8').read()
a = '''  const upload = async (file) => {
    const type = file.type || "application/octet-stream";'''
b = '''  const shrink = async (file) => {
    try {
      if (!/^image\\/(jpeg|png|webp)$/.test(file.type) || file.size < 400 * 1024 || typeof createImageBitmap !== "function") return file;
      const bmp = await createImageBitmap(file);
      const k = Math.min(1, 2400 / Math.max(bmp.width, bmp.height));
      const w = Math.round(bmp.width * k), h = Math.round(bmp.height * k);
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      c.getContext("2d").drawImage(bmp, 0, 0, w, h); if (bmp.close) bmp.close();
      const type = file.type === "image/jpeg" ? "image/jpeg" : "image/webp";
      const blob = await new Promise((r) => c.toBlob(r, type, 0.86));
      if (!blob || blob.type !== type || blob.size >= file.size * 0.9) return file;
      return new File([blob], String(file.name || "image").replace(/\\.\\w+$/, "") + (type === "image/jpeg" ? ".jpg" : ".webp"), { type });
    } catch (e) { return file; }
  };

  const upload = async (file) => {
    file = await shrink(file);
    const type = file.type || "application/octet-stream";'''
assert s.count(a) == 1; s = s.replace(a, b); open(p, 'w', encoding='utf-8').write(s)
print('PATCHED')

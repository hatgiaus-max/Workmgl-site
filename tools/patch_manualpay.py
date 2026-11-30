"""Manual payment info: shop QR + bank account shown right after ordering; admin sets them in Settings."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
# defaults
(',pickup:true,pays:["QPay","Storepay","Дансаар","Бэлнээр"]};',
 ',pickup:true,pays:["QPay","Storepay","Дансаар","Бэлнээр"],bank:"",acc:"",accName:"",qr:""};'),
# settings form card
('          <div class="card2"><h3>Төлбөрийн хэлбэр</h3><div class="paysel" id="s-pays"></div></div>\n        </form>',
 '          <div class="card2" style="margin-bottom:18px"><h3>Төлбөрийн хэлбэр</h3><div class="paysel" id="s-pays"></div></div>\n'
 '          <div class="card2"><h3>Төлбөр хүлээн авах мэдээлэл</h3><p class="msg" style="margin-top:0">Захиалга өгсний дараа хэрэглэгчид шууд харагдана. Гүйлгээний утгад захиалгын дугаар автоматаар бичигдэнэ.</p><div class="fgrid">\n'
 '            <label for="s-bank">Банкны нэр<input id="s-bank" maxlength="40" placeholder="Хаан банк"></label>\n'
 '            <label for="s-acc">Дансны дугаар<input id="s-acc" maxlength="40" inputmode="numeric" placeholder="5000 1234 56"></label>\n'
 '            <label class="full" for="s-accname">Данс эзэмшигчийн нэр<input id="s-accname" maxlength="60" placeholder="Ворк Монгол ХХК"></label>\n'
 '            <div class="full imgrow"><div class="thumb" id="s-qrprev" style="width:96px;height:96px;background:#fff"></div><label for="s-qrf" class="upl">QPay QR зураг оруулах<span>QPay Merchant аппын "Статик QR"-ын дэлгэцийн зураг эсвэл банкны QR. Хэрэглэгч уншуулаад шууд төлнө.</span><input id="s-qrf" type="file" accept="image/*" hidden></label><button type="button" class="mini-btn d" id="s-qrno">QR хасах</button></div>\n'
 '          </div></div>\n        </form>'),
# settings fill
(' const v={name:"s-name",phone:"s-phone",fb:"s-fb",mm:"s-mm",addr:"s-addr",hours:"s-hours",announce:"s-ann",ship:"s-ship",free:"s-free",dhours:"s-dhours"};',
 ' const v={name:"s-name",phone:"s-phone",fb:"s-fb",mm:"s-mm",addr:"s-addr",hours:"s-hours",announce:"s-ann",ship:"s-ship",free:"s-free",dhours:"s-dhours",bank:"s-bank",acc:"s-acc",accName:"s-accname"};\n editQr=CFG.qr||"";prevQr();'),
# settings save
(',pickup:$("s-pick").checked,pays:[...document.querySelectorAll("#s-pays input:checked")].map(i=>i.value)};',
 ',pickup:$("s-pick").checked,pays:[...document.querySelectorAll("#s-pays input:checked")].map(i=>i.value),bank:$("s-bank").value.trim(),acc:$("s-acc").value.trim(),accName:$("s-accname").value.trim(),qr:editQr};'),
# QR upload helpers (before the settings input listener)
('$("setForm").addEventListener("input",()=>{$("setForm").dataset.dirty="1"});',
 'let editQr="";const prevQr=()=>{$("s-qrprev").innerHTML=editQr?`<img src="${esc(imgSrc(editQr))}" alt="QR" style="object-fit:contain">`:`<span class="msg" style="margin:auto;font-size:12px">QR алга</span>`;$("s-qrno").hidden=!editQr};\n'
 '$("s-qrno").addEventListener("click",()=>{editQr="";prevQr();$("setForm").dataset.dirty="1"});\n'
 '$("s-qrf").addEventListener("change",async e=>{const f=e.target.files[0];if(!f)return;if(!assets){$("smsg").textContent="Зураг оруулах эрх алга.";return}$("smsg").textContent="QR хуулж байна…";try{const r=await assets.upload(f);editQr=r.id;prevQr();$("setForm").dataset.dirty="1";$("smsg").textContent="QR орлоо. Хадгалах товчийг дарна уу."}catch(err){$("smsg").textContent="QR хуулж чадсангүй."}});\n'
 '$("setForm").addEventListener("input",()=>{$("setForm").dataset.dirty="1"});'),
# success screen: pay-now box for non-cash payments
(' <ol class="next"><li><b>Бид залгана.</b> Ажлын цагаар 30 минутын дотор <b>${esc(o.phone)}</b> дугаарт залгаж баталгаажуулна.</li><li><b>Төлбөр:</b> ${esc(o.pay)}${o.pay==="Бэлнээр"?", бараагаа хүлээн авахдаа төлнө":", баталгаажуулах үед төлбөрийн мэдээллийг хэлнэ"}.</li>',
 ' ${payNow(o,no)}\n <ol class="next"><li><b>Бид залгана.</b> Ажлын цагаар 30 минутын дотор <b>${esc(o.phone)}</b> дугаарт залгаж баталгаажуулна.</li><li><b>Төлбөр:</b> ${esc(o.pay)}${o.pay==="Бэлнээр"?", бараагаа хүлээн авахдаа төлнө":hasPayInfo()&&!cashLike(o.pay)?", дээрх мэдээллээр одоо төлж болно. Төлбөр орсныг бид шалгаад баталгаажуулна":", баталгаажуулах үед төлбөрийн мэдээллийг хэлнэ"}.</li>'),
# helpers next to the order flow
('const no=o.no?"#"+o.no:"#"+o.id.slice(-6).toUpperCase(),tel=',
 'const no=o.no?"#"+o.no:"#"+o.id.slice(-6).toUpperCase();payRef=`${no} ${o.phone}`;const tel='),
('$("st3").addEventListener("click",async e=>{const b=e.target.closest("button");if(!b)return;',
 'let payRef="";const cashLike=p=>p==="Бэлнээр"||p==="Картаар";const hasPayInfo=()=>!!(CFG.qr||CFG.acc);\n'
 'const payNow=(o,no)=>{if(cashLike(o.pay)||!hasPayInfo())return"";const qr=okImg(CFG.qr);\n'
 ' return `<div class="paynow" id="manpay"><h4>Одоо төлөх: ${mnt(o.total)}</h4>${qr?`<img src="${esc(imgSrc(qr))}" alt="Төлбөрийн QR код" class="payqr"><p class="msg">Банкны аппаараа QR-ыг уншуулна уу.</p>`:""}'
 '${CFG.acc?`<div class="payrows">${CFG.bank?`<div><span>Банк</span><b>${esc(CFG.bank)}</b></div>`:""}<div><span>Данс</span><b>${esc(CFG.acc)}</b><button type="button" class="mini-btn" data-cp="${esc(CFG.acc)}">Хуулах</button></div>${CFG.accName?`<div><span>Хүлээн авагч</span><b>${esc(CFG.accName)}</b></div>`:""}<div><span>Дүн</span><b>${mnt(o.total)}</b></div></div>`:""}'
 '<div class="payref"><span>Гүйлгээний утга</span><b>${esc(no+" "+o.phone)}</b><button type="button" class="mini-btn" data-cp="${esc(no+" "+o.phone)}">Хуулах</button></div>'
 '<p class="msg">Гүйлгээний утгад заавал <b>${esc(no)}</b> гэж бичнэ үү. Ингэснээр таны төлбөрийг хурдан олно.</p></div>`};\n'
 '$("st3").addEventListener("click",async e=>{const b=e.target.closest("button");if(!b)return;\n if(b.dataset.cp){try{await navigator.clipboard.writeText(b.dataset.cp);toast("Хуулагдлаа")}catch(err){toast("Хуулж чадсангүй")}return}'),
# styles
('.sumbox{',
 '.paynow{border:2px solid var(--or);border-radius:14px;padding:14px;margin:12px 0;text-align:center}.paynow h4{margin:0 0 8px;font-size:18px}.payqr{width:220px;max-width:70vw;aspect-ratio:1;object-fit:contain;background:#fff;border-radius:10px;padding:6px}.payrows,.payref{display:grid;gap:6px;text-align:left;margin:10px 0}.payrows div,.payref{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.payrows span,.payref span{color:var(--mut);min-width:96px;font-size:14px}.payref{background:var(--soft);border-radius:10px;padding:8px 10px}.paynow .mini-btn{margin-left:auto}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)

# QPay auto panel replaces the manual box when automatic QPay is configured
p = 'public/qpay.js'; s = open(p).read()
a = '''    box.append(stat);
    const next = root.querySelector(".next");'''
b = '''    box.append(stat);
    const manual = root.querySelector("#manpay"); if (manual) manual.remove();
    const next = root.querySelector(".next");'''
assert s.count(a) == 1; s = s.replace(a, b); open(p, 'w').write(s)

# Telegram: show that payment is still awaited for transfer/QR orders
p = 'netlify/lib/integrations.mjs'; s = open(p).read()
a = '''    `💳 ${esc(o.pay || "—")}${o.coupon ? ` · купон ${esc(o.coupon)} (−${mnt(o.disc)})` : ""}`,'''
b = '''    `💳 ${esc(o.pay || "—")}${o.coupon ? ` · купон ${esc(o.coupon)} (−${mnt(o.disc)})` : ""}${!o.paid && o.pay && o.pay !== "Бэлнээр" && o.pay !== "Картаар" ? `\\n⏳ Төлбөр хүлээгдэж байна · гүйлгээний утга: ${esc(ordNo(o))}` : ""}`,'''
assert s.count(a) == 1; s = s.replace(a, b); open(p, 'w').write(s)
print('PATCHED')

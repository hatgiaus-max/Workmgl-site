"""Hero section: buttons become an add/remove list (text + target), empty title/text/tag lines are hidden."""
h = open('public/index.html', encoding='utf-8').read()
reps = [
# hero markup: buttons rendered from content, tag group gets an id
('    <div class="btns"><a class="btn o" href="#shop" data-k="heroBtn1">Дэлгүүр үзэх</a><a class="btn w" href="#size" data-k="heroBtn2" id="heroBtn2">Хэмжээ сонгох заавар</a></div>',
 '    <div class="btns" id="heroBtns"><a class="btn o" href="#shop">Дэлгүүр үзэх</a><a class="btn w" href="#size">Хэмжээ сонгох заавар</a></div>'),
('        <g transform="translate(150 60) rotate(10)">',
 '        <g transform="translate(150 60) rotate(10)" id="htag">'),
# defaults
(' heroBtn1:"Дэлгүүр үзэх",heroBtn2:"Хэмжээ сонгох заавар",heroTag1:"-35°",heroTag2:"хүртэл",heroTag3:"дулаан",',
 ' heroBtns:[{t:"Дэлгүүр үзэх",h:"#shop"},{t:"Хэмжээ сонгох заавар",h:"#size"}],heroTag1:"-35°",heroTag2:"хүртэл",heroTag3:"дулаан",'),
('let CT=JSON.parse(JSON.stringify(DEFC));',
 'let CT=JSON.parse(JSON.stringify(DEFC));\nconst HBL={"#shop":"Бараа","#size":"Хэмжээний заавар","#delivery":"Захиалга, хүргэлт","#faq":"Асуулт хариулт","#contact":"Холбоо барих"};'),
# sanitize + migrate old heroBtn1/heroBtn2
('  else if(k==="sizeHead")',
 '  else if(k==="heroBtns")c.heroBtns=(Array.isArray(v)?v:t).slice(0,4).filter(x=>x&&typeof x==="object").map(x=>({t:str(x.t,40),h:HBL[x.h]?x.h:"#shop"}));\n  else if(k==="sizeHead")'),
(' return c};\nconst applyContent=()=>{',
 ' if(!Array.isArray(d.heroBtns)&&(d.heroBtn1!=null||d.heroBtn2!=null))c.heroBtns=[[d.heroBtn1,"#shop"],[d.heroBtn2,"#size"]].filter(([x])=>x!=null&&String(x).trim()).map(([x,h])=>({t:str(x,40),h}));\n return c};\nconst applyContent=()=>{'),
# render
(' $("heroBtn2").hidden=!CT.show.size;',
 ' $("heroBtns").innerHTML=CT.heroBtns.filter(b=>b.t.trim()&&CT.show[b.h.slice(1)]!==false).map((b,i)=>`<a class="btn ${i?"w":"o"}" href="${esc(b.h)}">${esc(b.t)}</a>`).join("");\n'
 ' $("heroBtns").hidden=!$("heroBtns").children.length;\n'
 ' document.querySelectorAll(".hero [data-k=heroTitle],.hero [data-k=heroText]").forEach(e=>e.hidden=!CT[e.dataset.k].trim());\n'
 ' $("htag").style.display=[CT.heroTag1,CT.heroTag2,CT.heroTag3].some(x=>x.trim())?"":"none";'),
# editor
(' ["Нүүр хэсэг",[["heroTitle","Гарчиг"],["heroText","Тайлбар",1],["heroBtn1","1-р товчны бичиг"],["heroBtn2","2-р товчны бичиг"],["heroTag1","Хүрмэн дээрх хаяг: том бичиг"],["heroTag2","Хаягны 2-р мөр"],["heroTag3","Хаягны 3-р мөр"]]],',
 ' ["Нүүр хэсэг",[["heroTitle","Гарчиг (хоосон бол нуугдана)"],["heroText","Тайлбар (хоосон бол нуугдана)",1],["heroTag1","Хүрмэн дээрх шошго: том бичиг"],["heroTag2","Шошгоны 2-р мөр"],["heroTag3","Шошгоны 3-р мөр (3 мөр бүгд хоосон бол шошго нуугдана)"]]],'),
('const LISTS={perks:',
 'const LISTS={heroBtns:["Нүүрний товчнууд",{t:"Товчны бичиг",h:"Дарахад очих хэсэг"},4],perks:'),
(' ${L.map((x,i)=>`<div class="lrow2">${keys.map(f=>k==="faq"&&f==="a"?',
 ' ${L.map((x,i)=>`<div class="lrow2">${keys.map(f=>k==="heroBtns"&&f==="h"?`<select data-li="${k}|${i}|${f}" aria-label="${fs[f]}">${Object.entries(HBL).map(([v,l])=>`<option value="${v}" ${x.h===v?"selected":""}>${l}</option>`).join("")}</select>`:k==="faq"&&f==="a"?'),
(' +sec(...CSCH[0])+listEd("perks")',
 ' +sec(...CSCH[0])+listEd("heroBtns")+listEd("perks")'),
(' if(b.dataset.ladd){const k=b.dataset.ladd;CTd[k].push(Object.fromEntries(Object.keys(LISTS[k][1]).map(f=>[f,""])))}',
 ' if(b.dataset.ladd){const k=b.dataset.ladd;CTd[k].push(k==="heroBtns"?{t:"Шинэ товч",h:"#shop"}:Object.fromEntries(Object.keys(LISTS[k][1]).map(f=>[f,""])))}'),
# style for the select in list rows
('.lrow2 input,.lrow2 textarea,.srow input{',
 '.lrow2 input,.lrow2 textarea,.lrow2 select,.srow input{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

"""Tap a product photo to open it full screen, centred: double-tap / double-click or pinch / wheel to zoom,
drag to move around when zoomed, swipe or arrows for the next photo, Esc or × to close."""
h = open('public/index.html', encoding='utf-8').read()
LB = '''<div id="lb" class="lb" hidden role="dialog" aria-modal="true" aria-label="Зураг томруулж харах">
  <div class="lbstage" id="lbStage"><img id="lbImg" alt="" draggable="false"></div>
  <button type="button" class="lbx" id="lbClose" aria-label="Хаах">×</button>
  <button type="button" class="lbn lbp" id="lbPrev" aria-label="Өмнөх зураг">‹</button>
  <button type="button" class="lbn lbnx" id="lbNext" aria-label="Дараагийн зураг">›</button>
  <div class="lbbar"><span id="lbCount"></span><button type="button" id="lbZoom" aria-label="Томруулах">＋ Томруулах</button></div>
</div>
<script>
(()=>{const $=i=>document.getElementById(i),lb=$("lb"),st=$("lbStage"),im=$("lbImg");let L=[],ix=0,s=1,tx=0,ty=0,back=null;
 const apply=()=>{im.style.transform=`translate(${tx}px,${ty}px) scale(${s})`;$("lbZoom").textContent=s>1?"－ Жижгэрүүлэх":"＋ Томруулах";st.classList.toggle("zoomed",s>1)};
 const clamp=()=>{const r=im.getBoundingClientRect(),w=r.width/s,hh=r.height/s,mx=Math.max(0,(w*s-innerWidth)/2),my=Math.max(0,(hh*s-innerHeight)/2);tx=Math.min(mx,Math.max(-mx,tx));ty=Math.min(my,Math.max(-my,ty))};
 const reset=()=>{s=1;tx=0;ty=0;apply()};
 const zoomAt=(ns,cx,cy)=>{ns=Math.min(5,Math.max(1,ns));const ox=cx-innerWidth/2,oy=cy-innerHeight/2;tx=ox-(ox-tx)*ns/s;ty=oy-(oy-ty)*ns/s;s=ns;if(s===1){tx=0;ty=0}clamp();apply()};
 const show=i=>{ix=(i+L.length)%L.length;im.src=L[ix];reset();$("lbCount").textContent=L.length>1?`${ix+1} / ${L.length}`:"";$("lbPrev").hidden=$("lbNext").hidden=L.length<2};
 window.openLB=(list,i)=>{if(!list.length)return;L=list;back=document.activeElement;lb.hidden=false;document.documentElement.classList.add("lbopen");show(i||0);$("lbClose").focus()};
 const close=()=>{lb.hidden=true;document.documentElement.classList.remove("lbopen");im.removeAttribute("src");if(back&&back.focus)back.focus()};
 $("lbClose").onclick=close;$("lbPrev").onclick=()=>show(ix-1);$("lbNext").onclick=()=>show(ix+1);
 $("lbZoom").onclick=()=>s>1?reset():zoomAt(2.5,innerWidth/2,innerHeight/2);
 document.addEventListener("keydown",e=>{if(lb.hidden)return;if(e.key==="Escape"){e.stopImmediatePropagation();close()}else if(e.key==="ArrowRight")show(ix+1);else if(e.key==="ArrowLeft")show(ix-1);else if(e.key==="+"||e.key==="=")zoomAt(s*1.5,innerWidth/2,innerHeight/2);else if(e.key==="-")zoomAt(s/1.5,innerWidth/2,innerHeight/2)},true);
 st.addEventListener("wheel",e=>{e.preventDefault();zoomAt(s*(e.deltaY<0?1.2:1/1.2),e.clientX,e.clientY)},{passive:false});
 st.addEventListener("dblclick",e=>{s>1?reset():zoomAt(2.5,e.clientX,e.clientY)});
 const P=new Map();let start=null,lastTap=0,moved=false;
 st.addEventListener("pointerdown",e=>{st.setPointerCapture(e.pointerId);P.set(e.pointerId,{x:e.clientX,y:e.clientY});moved=false;
  if(P.size===1)start={x:e.clientX,y:e.clientY,tx,ty};else if(P.size===2){const [a,b]=[...P.values()];start={d:Math.hypot(a.x-b.x,a.y-b.y),s,cx:(a.x+b.x)/2,cy:(a.y+b.y)/2}}});
 st.addEventListener("pointermove",e=>{if(!P.has(e.pointerId)||!start)return;P.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(P.size===2&&start.d){const [a,b]=[...P.values()];zoomAt(start.s*Math.hypot(a.x-b.x,a.y-b.y)/start.d,start.cx,start.cy);moved=true}
  else if(P.size===1&&start.x!=null){const dx=e.clientX-start.x,dy=e.clientY-start.y;if(Math.abs(dx)+Math.abs(dy)>6)moved=true;if(s>1){tx=start.tx+dx;ty=start.ty+dy;clamp();apply()}}});
 const up=e=>{if(!P.has(e.pointerId))return;P.delete(e.pointerId);
  if(P.size===0&&start&&start.x!=null){const dx=e.clientX-start.x;
   if(s===1&&moved&&Math.abs(dx)>60&&L.length>1)show(ix+(dx<0?1:-1));
   else if(!moved&&e.pointerType!=="mouse"){const now=Date.now();if(now-lastTap<300){s>1?reset():zoomAt(2.5,e.clientX,e.clientY);lastTap=0}else lastTap=now}
   else if(!moved&&e.pointerType==="mouse"&&e.target===st&&s===1)close()}
  if(P.size===0)start=null;else if(P.size===1){const [a]=[...P.values()];start={x:a.x,y:a.y,tx,ty}}};
 st.addEventListener("pointerup",up);st.addEventListener("pointercancel",up);
})();
</script>
</body>'''
reps = [
('</body>', LB),
# open the viewer from the product window photo(s)
('$("pmBody").addEventListener("click",e=>{const b=e.target.closest("button,a");if(!b)return;',
 '$("pmBody").addEventListener("click",e=>{const pi=e.target.closest(".pmpic img");if(pi&&window.openLB){const imgs=[...$("pmBody").querySelectorAll(".pmpic img")];openLB(imgs.map(x=>x.currentSrc||x.src),Math.max(0,imgs.indexOf(pi)));return}});\n'
 '$("pmBody").addEventListener("click",e=>{const b=e.target.closest("button,a");if(!b)return;'),
('.sumbox{',
 '.pmpic img{cursor:zoom-in}.pmpic>img{object-position:center}.pmpic .zhint{position:absolute;left:12px;bottom:12px;background:#000a;color:#fff;font-size:12px;font-weight:600;padding:4px 9px;border-radius:99px;pointer-events:none}'
 '.lb{position:fixed;inset:0;z-index:1000;background:#0b0d18;display:flex;align-items:center;justify-content:center}.lb[hidden]{display:none}html.lbopen{overflow:hidden}'
 '.lbstage{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;overflow:hidden;touch-action:none;cursor:zoom-in;user-select:none}.lbstage.zoomed{cursor:grab}'
 '.lbstage img{max-width:100vw;max-height:100vh;width:auto;height:auto;object-fit:contain;transform-origin:center center;transition:transform .12s ease-out;will-change:transform;-webkit-user-drag:none}'
 '.lbx{position:absolute;top:max(12px,env(safe-area-inset-top));right:12px;width:48px;height:48px;border-radius:99px;border:0;background:#ffffff26;color:#fff;font-size:28px;line-height:1;cursor:pointer;z-index:2}'
 '.lbn{position:absolute;top:50%;transform:translateY(-50%);width:48px;height:64px;border:0;border-radius:12px;background:#ffffff1f;color:#fff;font-size:34px;cursor:pointer;z-index:2}.lbp{left:10px}.lbnx{right:10px}.lbn[hidden]{display:none}'
 '.lbbar{position:absolute;bottom:max(14px,env(safe-area-inset-bottom));left:50%;transform:translateX(-50%);display:flex;gap:10px;align-items:center;color:#fff;font-size:14px;font-weight:600;z-index:2}.lbbar button{min-height:40px;padding:0 14px;border-radius:99px;border:0;background:#ffffff26;color:#fff;font-weight:700;cursor:pointer}'
 '@media(max-width:700px){.lbn{display:none}}\n.sumbox{'),
]
for a, b in reps:
    c = h.count(a)
    assert c == 1, (c, a[:70])
    h = h.replace(a, b)
# small "tap to enlarge" hint on the product photo
a = '`:gl.length?`<img src="${esc(imgSrc(gl[0]))}" alt="${esc(p.n)}">`:look(p)}'
assert h.count(a) == 1
h = h.replace(a, a + '${gl.length?`<span class="zhint">🔍 Дарж томруулах</span>`:""}')
open('public/index.html', 'w', encoding='utf-8').write(h)
print('PATCHED')

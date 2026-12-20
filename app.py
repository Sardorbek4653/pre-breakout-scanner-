<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="utf-8">
<title>Idris: aksiyalar skaneri</title>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>
:root{--bg:#070d1a;--sb:#0a1426;--cd:#0e1a30;--bd:#1b2a44;--tx:#e8eef9;--mu:#8b9ab3;--gr:#22c55e;--bl:#3b82f6;--am:#f59e0b;--rd:#ef4444;color-scheme:dark;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 500px at 70% -10%,#10301f55,transparent),var(--bg);color:var(--tx);font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.app{display:flex;min-height:100vh}
aside{width:230px;background:var(--sb);border-right:1px solid var(--bd);padding:18px 14px;display:none;flex-direction:column;gap:6px;position:sticky;top:0;height:100vh}
@media(min-width:900px){aside{display:flex}.bm{display:none}}
.br{font-size:26px;font-weight:800}.br b{color:var(--gr)}
.tg{color:var(--mu);font-size:13px;margin:0 0 14px}
aside a{padding:10px 12px;border-radius:10px;color:var(--mu);text-decoration:none;font-weight:600}
aside a.on,aside a:hover{background:linear-gradient(90deg,#15803d,#22c55e55);color:#fff}
aside .ft{margin-top:auto;font-size:12px;color:var(--mu)}
.mn{flex:1;min-width:0;padding:16px;max-width:1100px}
.top{display:flex;gap:10px;align-items:center;margin-bottom:14px}
#q{flex:1;padding:12px 16px;border-radius:99px;border:1px solid var(--bd);background:var(--cd);color:var(--tx);font:inherit}
.card{background:linear-gradient(180deg,#10203a,var(--cd));border:1px solid var(--bd);border-radius:14px;padding:14px;margin-bottom:14px}
h2{font-size:17px;margin:0 0 10px}
.hd{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px}
.tk{font-size:30px;font-weight:800}.pr{font-size:26px;font-weight:800}
.up{color:var(--gr)}.dn{color:var(--rd)}
.tag{font-size:12px;padding:3px 10px;border-radius:99px;border:1px solid currentColor;font-weight:700}
.t1{color:var(--gr)}.t2{color:var(--am)}.t3{color:var(--bl)}
.mu{color:var(--mu);font-size:13px}
.kp{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin:12px 0 0}
@media(min-width:700px){.kp{grid-template-columns:repeat(4,1fr)}}
.k{border-radius:12px;padding:12px;border:1px solid var(--bd)}
.k small{color:var(--mu);display:block}.k b{font-size:19px;display:block}.k span{font-size:13px}
.k0{background:linear-gradient(135deg,#0f3a24,#0e1a30)}.k1{background:linear-gradient(135deg,#10316b,#0e1a30)}.k2{background:linear-gradient(135deg,#3b1f78,#0e1a30)}.k3{background:linear-gradient(135deg,#0c4a4a,#0e1a30)}
.gd{display:grid;gap:14px}
@media(min-width:800px){.gd{grid-template-columns:2fr 1fr}}
svg{width:100%;height:auto;display:block}
.ind div{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--bd)}
.ins{margin-top:10px;padding:10px 12px;border-radius:10px;background:#0f2a1c;border:1px solid #1d5a38}
.li{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:10px 12px;border:1px solid var(--bd);border-radius:12px;margin-bottom:8px;cursor:pointer;background:var(--cd)}
.li.on{border-color:var(--gr)}
.rw{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-top:8px}
label{font-size:12px;color:var(--mu);display:block;margin-bottom:2px}
input,textarea{width:100%;padding:9px;border-radius:8px;border:1px solid var(--bd);background:var(--sb);color:var(--tx);font:inherit}
input[type=checkbox]{width:auto}
button{padding:10px 16px;border-radius:10px;border:0;background:linear-gradient(90deg,#16a34a,#22c55e);color:#04210f;font-weight:700;cursor:pointer;font-size:14px}
button.g{background:transparent;color:var(--tx);border:1px solid var(--bd)}
.er{color:var(--rd);font-size:13px}
</style>
</head>
<body>
<div class="app">
<aside>
<div class="br"><b>▮▮</b> Idris</div><p class="tg">Aqlliroq tahlil.<br>Yaxshiroq qarorlar.</p>
<a class="on" href="#top">Bosh sahifa</a><a href="#sc">Aksiya skaneri</a><a href="#det">Texnik tahlil</a><a href="#se">Sozlamalar</a>
<div class="ft">Ma’lumot: Twelve Data<br>© 2026 Idris</div>
</aside>
<div class="mn" id="top">
<div class="top"><span class="br bm"><b>▮</b></span><input id="q" placeholder="Aksiya qidirish (masalan AAPL, NVDA, MSFT)..." autocomplete="off"></div>
<div id="det"><div class="card mu">Skanerlashni boshlang yoki «Namuna ko’rish» tugmasini bosing.</div></div>
<section id="sc"><h2>Minimumda va breakout aksiyalar</h2><div class="fl" style="display:flex;gap:8px;margin-bottom:8px"><button class="g" data-f="all">Hammasi</button><button class="g" data-f="mn">Minimumda</button><button class="g" data-f="br">Breakout</button></div><div id="st" class="mu" style="margin-bottom:8px">Tayyor.</div><div id="list"></div></section>
<section id="se" class="card">
<h2>Sozlamalar</h2>
<label>Twelve Data API kaliti (bepul: twelvedata.com)</label><input id="key" type="password" placeholder="API key">
<label style="margin-top:8px">Tickerlar (vergul bilan)</label><textarea id="syms" rows="2"></textarea>
<div class="rw">
<div><label>Minimumlar farqi, % (maks.)</label><input type="number" id="tol" value="3" step="0.5" min="0.5"></div>
<div><label>Maksimum balandligi, % (min.)</label><input type="number" id="dep" value="4" step="0.5" min="1"></div>
<div><label>Pivot oynasi (shamlar)</label><input type="number" id="win" value="3" min="2" max="10"></div>
<div><label>Oxirgi minimum necha sham ichida</label><input type="number" id="rec" value="30" min="5"></div>
<div><label>Minimumdan masofa, % (maks.)</label><input type="number" id="nr" value="3" step="0.5" min="0.5"></div>
</div>
<label style="margin:10px 0"><input type="checkbox" id="auto" checked> Har 5 daqiqada avtomatik yangilash</label>
<div style="display:flex;gap:8px;flex-wrap:wrap"><button id="go">Skanerlash</button><button class="g" id="stop">To’xtatish</button><button class="g" id="demo">Namuna ko’rish</button></div>
<p class="mu">Bu texnik tahlil vositasi, moliyaviy maslahat emas. Naqsh topilishi narx o’sishini kafolatlamaydi.</p>
</section>
</div></div>
<script>
var $=function(i){return document.getElementById(i)};
var S={res:[],errs:[],nm:null,f:'all'},running=false,timer=null;
function ls(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(e){return null}}
function sleep(ms){return new Promise(function(r){setTimeout(r,ms)})}
function load(){$('syms').value=ls('syms')||'AAPL, MSFT, NVDA, TSLA, AMZN, META, AMD, NFLX, GOOGL, AVGO';$('key').value=ls('key')||''}
$('key').onchange=function(){ls('key',$('key').value)};
function P(){return{tol:+$('tol').value,dep:+$('dep').value,win:+$('win').value,rec:+$('rec').value,nr:+$('nr').value}}
async function fetchBars(sym){
  var key=$('key').value.trim();
  if(!key)throw new Error('API kalit kiritilmagan');
  var r=await fetch('https://api.twelvedata.com/time_series?symbol='+encodeURIComponent(sym)+'&interval=4h&outputsize=300&apikey='+encodeURIComponent(key));
  var d=await r.json();
  if(d.status==='error'||!d.values)throw new Error(d.message||'Ma’lumot yo’q');
  return d.values.slice().reverse().map(function(v){return{t:v.datetime,o:+v.open,h:+v.high,l:+v.low,c:+v.close}});
}
function analyze(b,p){
  var n=b.length,k=p.win;if(n<k*4+5)return null;
  var lows=[];
  for(var i=k;i<n-k;i++){var ok=true;for(var j=i-k;j<=i+k;j++){if(b[j].l<b[i].l){ok=false;break}}if(ok)lows.push(i)}
  for(var q=lows.length-1;q>=1;q--){
    var ib=lows[q],ia=lows[q-1];
    if(n-1-ib>p.rec)break;
    if(ib-ia<k+2)continue;
    var La=b[ia].l,Lb=b[ib].l,diff=Math.abs(La-Lb)/Math.min(La,Lb)*100;
    if(diff>p.tol)continue;
    var ip=-1,pk=-1;
    for(var m=ia+1;m<ib;m++){if(b[m].h>pk){pk=b[m].h;ip=m}}
    var base=Math.max(La,Lb),depth=(pk-base)/base*100;
    if(depth<p.dep)continue;
    if(Math.min.apply(0,b.slice(ib).map(function(x){return x.l}))<Lb*0.998)continue;
    var last=b[n-1].c,ds=(last-Lb)/Lb*100;
    if(last>pk)return{ia:ia,ib:ib,ip:ip,La:La,Lb:Lb,pk:pk,diff:diff,depth:depth,last:last,st:'Breakout',cls:'t3',dist:ds,gap:(last-pk)/pk*100};
    if(last>Lb*(1+p.nr/100))continue;
    return{ia:ia,ib:ib,ip:ip,La:La,Lb:Lb,pk:pk,diff:diff,depth:depth,last:last,st:'Minimumda',cls:'t1',dist:ds};
  }
  var a2=lows.length?lows[lows.length-1]:-1;
  if(a2>=0&&n-1-a2<=p.rec*3){
    var A=b[a2].l,i2=-1,k2=-1;
    for(var u=a2+1;u<n;u++){if(b[u].h>k2){k2=b[u].h;i2=u}}
    if(i2-a2>=k&&n-1-i2>=2){
      var j2=i2+1;for(var v=i2+1;v<n;v++){if(b[v].l<b[j2].l)j2=v}
      var B=b[j2].l,df=Math.abs(A-B)/Math.min(A,B)*100,dp=(k2-Math.max(A,B))/Math.max(A,B)*100,ls2=b[n-1].c;
      if(df<=p.tol&&dp>=p.dep&&ls2<=B*(1+p.nr/100))return{ia:a2,ib:j2,ip:i2,La:A,Lb:B,pk:k2,diff:df,depth:dp,last:ls2,st:'2-minimum shakllanmoqda',cls:'t2',dist:(ls2-B)/B*100};
    }
  }
  return null;
}
function ema(c,p){var k=2/(p+1),e=c[0];return c.map(function(v,i){e=i?v*k+e*(1-k):v;return e})}
function rsi(c,p){if(c.length<p+1)return null;var g=0,l=0,i,d;for(i=1;i<=p;i++){d=c[i]-c[i-1];d>0?g+=d:l-=d}g/=p;l/=p;for(i=p+1;i<c.length;i++){d=c[i]-c[i-1];g=(g*(p-1)+(d>0?d:0))/p;l=(l*(p-1)+(d<0?-d:0))/p}return l===0?100:100-100/(1+g/l)}
function fmt(v){return v>=100?v.toFixed(2):v>=1?v.toFixed(3):v.toPrecision(4)}
function cndl(b,r){
  var n=b.length,s=Math.max(0,Math.min(r.ia-12,n-120)),d=b.slice(s),m=d.length,W=640,H=280,pd=14;
  var cl=b.map(function(x){return x.c}),e20=ema(cl,20),e50=ema(cl,50);
  var mn=Math.min.apply(0,d.map(function(x){return x.l})),mx=Math.max.apply(0,d.map(function(x){return x.h}));
  var X=function(i){return pd+(i-s+.5)/m*(W-2*pd)},Y=function(v){return H-pd-(v-mn)/(mx-mn||1)*(H-2*pd)};
  var bw=Math.max(2,(W-2*pd)/m*.6),o='';
  d.forEach(function(x,i){var c=x.c>=x.o?'#22c55e':'#ef4444',xx=X(s+i).toFixed(1);
    o+='<line x1="'+xx+'" x2="'+xx+'" y1="'+Y(x.h).toFixed(1)+'" y2="'+Y(x.l).toFixed(1)+'" stroke="'+c+'"/><rect x="'+(xx-bw/2).toFixed(1)+'" y="'+Y(Math.max(x.o,x.c)).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+Math.max(1,Math.abs(Y(x.o)-Y(x.c))).toFixed(1)+'" fill="'+c+'"/>'});
  var ln=function(a,c){return '<polyline fill="none" stroke="'+c+'" stroke-width="1.6" points="'+a.slice(s).map(function(v,i){return X(s+i).toFixed(1)+','+Y(v).toFixed(1)}).join(' ')+'"/>'};
  var pt=function(i,v,t,c,dy){return '<circle cx="'+X(i).toFixed(1)+'" cy="'+Y(v).toFixed(1)+'" r="5" fill="'+c+'" stroke="#070d1a" stroke-width="2"/><text x="'+X(i).toFixed(1)+'" y="'+(Y(v)+dy).toFixed(1)+'" fill="'+c+'" font-size="12" font-weight="700" text-anchor="middle">'+t+'</text>'};
  return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="4 soatlik sham grafigi">'+o+ln(e20,'#38bdf8')+ln(e50,'#fb923c')+
   '<line x1="'+X(r.ip).toFixed(1)+'" x2="'+(W-pd)+'" y1="'+Y(r.pk).toFixed(1)+'" y2="'+Y(r.pk).toFixed(1)+'" stroke="#f59e0b" stroke-dasharray="5 4"/>'+
   '<text x="'+(W-pd)+'" y="'+(Y(r.pk)-6).toFixed(1)+'" fill="#f59e0b" font-size="12" text-anchor="end">Neckline '+fmt(r.pk)+'</text>'+
   pt(r.ia,r.La,'1-min','#22c55e',20)+pt(r.ib,r.Lb,'2-min','#22c55e',20)+pt(r.ip,r.pk,'Max','#f59e0b',-10)+'</svg>'+
   '<div class="mu" style="margin-top:4px"><span style="color:#38bdf8">● EMA 20</span> &nbsp; <span style="color:#fb923c">● EMA 50</span></div>';
}
function detail(x){
  var r=x.r,b=x.b,n=b.length,prev=b[n-2]?b[n-2].c:r.last,chg=(r.last-prev)/prev*100,rs=rsi(b.map(function(y){return y.c}),14);
  var asof=typeof b[n-1].t==='string'?b[n-1].t:'namuna ma’lumot';
  var ins=r.st==='Breakout'?'Narx neckline ('+fmt(r.pk)+') ustida yopilgan, naqsh tasdiqlangan. '+fmt(r.Lb)+' dan pastga tushsa, signal bekor bo’ladi.':'Narx ikkinchi minimumga ('+fmt(r.Lb)+') '+(r.dist<=0.3?'yetgan.':'yaqin ('+r.dist.toFixed(1)+'% yuqorida).')+' '+fmt(r.Lb)+' dan pastga yopilsa, naqsh bekor bo’ladi. Neckline: '+fmt(r.pk)+'.';
  return '<div class="card"><div class="hd"><span class="tk">'+x.nm+'</span><span class="tag '+r.cls+'">'+r.st+'</span></div>'+
  '<div class="hd" style="margin-top:6px"><span class="pr">'+fmt(r.last)+'</span><span class="'+(chg>=0?'up':'dn')+'">'+(chg>=0?'▲ +':'▼ ')+chg.toFixed(2)+'% (4 soat)</span></div><div class="mu">Oxirgi sham: '+asof+'</div>'+
  '<div class="kp"><div class="k k0"><small>Naqsh</small><b>Double Bottom</b><span class="up">'+r.st+'</span></div>'+
  '<div class="k k1"><small>Minimumlar</small><b>'+fmt(r.La)+' / '+fmt(r.Lb)+'</b><span class="up">farq '+r.diff.toFixed(1)+'%</span></div>'+
  '<div class="k k2"><small>Neckline (maksimum)</small><b>'+fmt(r.pk)+'</b><span class="up">balandlik '+r.depth.toFixed(1)+'%</span></div>'+
  '<div class="k k3"><small>'+(r.st==='Breakout'?'Neckline ustida':'Minimumdan masofa')+'</small><b>'+(r.st==='Breakout'?'+'+r.gap.toFixed(1):r.dist.toFixed(1))+'%</b><span class="mu">'+(r.st==='Breakout'?'necklinedan yuqori':'2-minimum ustida')+'</span></div></div></div>'+
  '<div class="gd"><div class="card"><h2>Texnik tahlil <span class="tag t1" style="font-size:11px;vertical-align:middle">4 soatlik</span></h2>'+cndl(b,r)+'<div class="ins">'+ins+'</div></div>'+
  '<div class="card"><h2>Ko’rsatkichlar</h2><div class="ind"><div><span>RSI (14)</span><b>'+(rs?rs.toFixed(1):'–')+'</b></div><div><span>Chart naqshi</span><b>Double Bottom</b></div><div><span>Support (2-min)</span><b>'+fmt(r.Lb)+'</b></div><div><span>Resistance (neckline)</span><b>'+fmt(r.pk)+'</b></div></div></div></div>';
}
function render(){
  var res=S.res.slice().sort(function(a,b){var x=a.r.st==='Breakout',y=b.r.st==='Breakout';return x!==y?x-y:(x?a.r.gap-b.r.gap:a.r.dist-b.r.dist)});
  res=res.filter(function(x){return S.f==='all'||(S.f==='br')===(x.r.st==='Breakout')});
  [].forEach.call(document.querySelectorAll('.fl button'),function(x){x.style.borderColor=x.dataset.f===S.f?'var(--gr)':''});
  var cur=res.filter(function(x){return x.nm===S.nm})[0]||res[0];
  if(cur)S.nm=cur.nm;
  $('det').innerHTML=cur?detail(cur):'<div class="card mu">Hozircha minimumda yoki breakoutda aksiya topilmadi.</div>';
  $('list').innerHTML=res.map(function(x){return '<div class="li'+(x.nm===S.nm?' on':'')+'" data-n="'+x.nm+'"><b>'+x.nm+'</b><span class="mu">'+fmt(x.r.last)+(x.r.st==='Breakout'?' · neckline ustida +'+x.r.gap.toFixed(1)+'%':' · minimumdan '+x.r.dist.toFixed(1)+'%')+'</span><span class="tag '+x.r.cls+'">'+x.r.st+'</span></div>'}).join('')+(S.errs.length?'<div class="er">Xatolar: '+S.errs.join('; ')+'</div>':'');
}
document.querySelector('.fl').onclick=function(e){var f=e.target.dataset.f;if(f){S.f=f;render()}};
$('list').onclick=function(e){var t=e.target.closest('.li');if(t){S.nm=t.dataset.n;render();location.hash='#det'}};
async function scan(list,single){
  if(running)return;running=true;S.res=[];S.errs=[];
  ls('syms',$('syms').value);
  list=list||$('syms').value.split(/[\s,;]+/).map(function(s){return s.trim().toUpperCase()}).filter(Boolean);
  for(var i=0;i<list.length&&running;i++){
    $('st').textContent='Tekshirilmoqda: '+list[i]+' ('+(i+1)+'/'+list.length+')';
    try{var b=await fetchBars(list[i]),r=analyze(b,P());if(r)S.res.push({nm:list[i],b:b,r:r});else if(single)S.errs.push(list[i]+' – shart bajarilmagan yoki naqsh yo’q')}catch(e){S.errs.push(list[i]+' – '+e.message)}
    render();
    if(i<list.length-1)await sleep(8200);
  }
  var was=running;running=false;
  $('st').textContent=(was?'Tugadi':'To’xtatildi')+': '+new Date().toLocaleTimeString()+' · '+S.res.length+' ta aksiya topildi';
  clearTimeout(timer);
  if(was&&!single&&$('auto').checked)timer=setTimeout(function(){scan()},300000);
}
$('go').onclick=function(){clearTimeout(timer);scan()};
$('stop').onclick=function(){running=false;clearTimeout(timer)};
$('q').onkeydown=function(e){if(e.key==='Enter'&&$('q').value.trim()){clearTimeout(timer);scan([$('q').value.trim().toUpperCase()],true)}};
function mk(w,sc,ph){var n=220,c=[];for(var i=0;i<n;i++){var j=1;while(w[j][0]<i)j++;var a=w[j-1],b=w[j];c.push((a[1]+(b[1]-a[1])*(i-a[0])/(b[0]-a[0]))*(1+Math.sin(i*1.7+ph)*0.003)*sc)}return c.map(function(v,i){var o=i?c[i-1]:v;return{t:i,o:o,h:Math.max(o,v)*1.003,l:Math.min(o,v)*0.997,c:v}})}
function demo(){
  running=false;clearTimeout(timer);S.res=[];S.errs=[];S.nm=null;
  [['NAMUNA A',mk([[0,100],[110,118],[140,98],[165,112],[195,98.8],[219,100.8]],1.85,0.4)],['NAMUNA B',mk([[0,100],[110,118],[140,98],[165,112],[217,99.0],[219,98.6]],0.42,1.3)],['NAMUNA C',mk([[0,100],[110,118],[140,98],[165,112],[195,98.8],[219,115]],3.1,2.1)]].forEach(function(x){var r=analyze(x[1],P());if(r)S.res.push({nm:x[0],b:x[1],r:r})});
  render();$('st').textContent='Bu sun’iy namuna: haqiqiy narxlar emas. Haqiqiy skaner uchun API kalit kiriting.';
}
$('demo').onclick=demo;
load();
</script>
</body>
</html>

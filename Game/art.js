/* Game of Loans — art layer 0.9.0 (Research supervisor 000, 7 Dec 2026).
 * Dusk-lit Louisiana civic district, drawn in code. Replaces only drawing methods of
 * GOL_WORLD.World; movement, collision, targets and routing are untouched.
 */
(function(){
"use strict";
const G=window.GOL_WORLD,D=window.GOL_DATA;if(!G||!G.World)return;
const W=G.World.prototype;
const hash=(x,y,k=0)=>{let a=Math.imul(x+101,374761393)^Math.imul(y+41,668265263)^Math.imul(k+3,1274126177);a=Math.imul(a^(a>>>13),1274126177);return ((a^(a>>>16))>>>0)/4294967296};
const isRoad=(x,y)=>(x>=10&&x<19)||(y>=11&&y<14)||(y>=17&&y<19)||(x>=25&&x<28)||(x>=3&&x<5)||(y>=24&&y<26)||(x>=17&&x<20&&y>=4);
function shade(hex,amt){
 const n=parseInt(hex.slice(1,7),16);let r=n>>16,g=n>>8&255,b=n&255;
 const t=amt<0?0:255,f=Math.abs(amt);r=Math.round(r+(t-r)*f);g=Math.round(g+(t-g)*f);b=Math.round(b+(t-b)*f);
 return "#"+((1<<24)|(r<<16)|(g<<8)|b).toString(16).slice(1);
}
const STYLE={
 council:{mat:"stone",portico:true},
 sheriff:{mat:"brick",awning:true,star:true},
 auditor:{mat:"stone",bands:true},
 state:{mat:"stone",portico:true,flag:"la"},
 governor:{mat:"stone",portico:true,flag:"la",pal:["#dcd5c6","#bdb6a7","#56676a"]},
 senate:{mat:"stone",portico:true,flag:"us"},
 president:{mat:"stone",portico:true,flag:"us",pal:["#e4dfd2","#c7c2b5","#4f6265"]}
};
const LAMPS=[[10.2,15.0],[18.7,15.1],[10.2,20.6],[18.7,20.6],[4.1,9.0],[4.1,17.0],[4.1,25.0],[25.4,10.8],[25.4,18.2],[31.0,25.3]];

W.vgrad=function(q,top,bottom){const ys=q.map(v=>v.y),g=this.ctx.createLinearGradient(0,Math.min(...ys),0,Math.max(...ys));g.addColorStop(0,top);g.addColorStop(1,bottom);return g};
W.glow=function(x,y,rx,ry,col,a){const c=this.ctx,g=c.createRadialGradient(x,y,0,x,y,Math.max(rx,1));g.addColorStop(0,col+a);g.addColorStop(1,col+"00");c.save();c.translate(x,y);c.scale(1,ry/Math.max(rx,1));c.beginPath();c.arc(0,0,rx,0,Math.PI*2);c.fillStyle=g;c.translate(-x,-y);c.fill();c.restore()};

// Keep the language and state available to drawing methods.
const baseRender=W.render;
W.render=function(state,dt,routePoints,active,lang){this.lang=lang||"en";this.st=state;const r=baseRender.call(this,state,dt,routePoints,active,lang);if(state.area==="sheriff")this.matBubbles(state);return r};

W.drawGround=function(state){
 const c=this.ctx,s=this.zoom,d=G.dims(state.area),indoor=state.area!=="town";
 const bg=c.createLinearGradient(0,0,0,this.H);
 if(indoor){bg.addColorStop(0,"#1c2c31");bg.addColorStop(1,"#121f23")}else{bg.addColorStop(0,"#14232c");bg.addColorStop(.5,"#1d3540");bg.addColorStop(1,"#15252b")}
 c.fillStyle=bg;c.fillRect(0,0,this.W,this.H);
 const joints=new Path2D(),curbs=new Path2D(),lightJ=new Path2D();
 const seg=(path,a,b)=>{path.moveTo(a.x,a.y);path.lineTo(b.x,b.y)};
 const P=(x,y,z)=>this.project(x,y,z);
 for(let y=0;y<d.height;y++)for(let x=0;x<d.width;x++){
  const p=P(x+.5,y+.5);if(!this.visible(p,110))continue;
  const f=hash(x,y);
  if(indoor){
   if(state.area==="sheriff"){
    const k=(x+y)%2;this.tile(x,y,k?(f>.5?"#8f948f":"#888d88"):(f>.5?"#959a93":"#8c918b"),"#6b716d");
   }else{
    const wood=["#7a5a43","#81604a","#76573f","#856650"][Math.floor(f*4)];this.tile(x,y,wood,"#5a4434");
    for(const t of [.33,.66])seg(joints,P(x,y+t),P(x+1,y+t));
    seg(joints,P(x+(f>.5?.3:.7),y),P(x+(f>.5?.3:.7),y+.33));
    if(x>=3&&x<11&&y>=6&&y<10)this.tile(x,y,((x+y)%2)?"#6a3f3b":"#734643","#a8875a");
   }
  }else if(x<3){
   const deep=["#183743","#1d404b","#244a54"][x];this.tile(x,y,f>.5?deep:shade(deep,.04),deep);
   const w=hash(x,y,2),wave=P(x+.14+w*.35,y+.45+.10*Math.sin(this.t*.9+y));
   this.line({x:wave.x-12*s,y:wave.y},{x:wave.x+17*s,y:wave.y-1*s},"#8fbdb54a",1.2);
   if(f>.86){const sp=P(x+.3+w*.4,y+.3),a=.25+.25*Math.sin(this.t*2.4+x*3+y);this.ellipse(sp.x,sp.y,1.6*s,.8*s,"rgba(255,226,170,"+a.toFixed(2)+")")}
  }else if(isRoad(x,y)){
   const cols=["#6e706a","#76776f","#6b6e6a","#7a796f","#717369"];this.tile(x,y,cols[Math.floor(f*5)],"#4d5352");
   for(const t of [.34,.67])seg(joints,P(x,y+t),P(x+1,y+t));
   for(let r=0;r<3;r++){const off=(r%2)*.25+(f>.5?.12:0);for(let u=off;u<1;u+=.5)seg(joints,P(x+u,y+r/3),P(x+u,y+(r+1)/3))}
   seg(lightJ,P(x+.05,y+.05),P(x+.95,y+.05));
   for(const [dx,dy,a,b] of [[0,-1,[0,0],[1,0]],[0,1,[0,1],[1,1]],[-1,0,[0,0],[0,1]],[1,0,[1,0],[1,1]]]){
    const nx=x+dx,ny=y+dy;if(nx>=3&&nx<d.width&&ny>=0&&ny<d.height&&!isRoad(nx,ny))seg(curbs,P(x+a[0],y+a[1]),P(x+b[0],y+b[1]));
   }
  }else{
   const cols=["#4d6853","#557059","#59735a","#4a6551","#5d785c"];this.tile(x,y,cols[Math.floor(f*5)],"#45604f");
   this.poly([P(x,y),P(x+1,y),P(x+.5,y+.5)],"rgba(255,240,200,0.035)");
   if(f>.8){const a=P(x+.3+f*.3,y+.55);this.line({x:a.x-3*s,y:a.y+2*s},{x:a.x,y:a.y-5*s},"#93ad84aa",1.1);this.line({x:a.x+1*s,y:a.y+2*s},{x:a.x+4*s,y:a.y-4*s},"#7f9c74aa",1)}
   if(f<.035){const a=P(x+.6,y+.4);this.ellipse(a.x,a.y,1.6*s,1.1*s,"#eadcae");this.ellipse(a.x+4*s,a.y+2*s,1.4*s,1*s,"#d9a7a0")}
  }
 }
 c.save();c.lineWidth=Math.max(.5,.7*s);c.strokeStyle=indoor?"#3e2f2470":"#40464570";c.stroke(joints);c.strokeStyle="#c9c6b42a";c.lineWidth=Math.max(.5,.8*s);c.stroke(lightJ);c.strokeStyle="#c1baa3";c.lineWidth=Math.max(1.2,2.4*s);c.stroke(curbs);c.restore();
 if(!indoor){
  for(let y=0;y<d.height;y++){
   const p=P(3,y+.5);if(!this.visible(p,100))continue;
   this.poly([P(2.87,y,0),P(3.1,y,0),P(3.1,y+1,0),P(2.87,y+1,0)],"#a69b84","#5b625b",.8);
   this.poly([P(2.87,y,0),P(2.87,y+1,0),P(2.87,y+1,-7),P(2.87,y,-7)],"#6d6a5d","#4b504a",.6);
  }
  for(const y of [6,14,23]){
   this.poly([P(.7,y,0),P(3.12,y,0),P(3.12,y+1.25,0),P(.7,y+1.25,0)],"#6a5546","#3a3b38",1.4);
   for(let k=.8;k<3;k+=.32)this.line(P(k,y),P(k,y+1.25),"#a39072",1);
   for(const k of [.75,1.6,2.45])for(const yy of [y,y+1.25])this.line(P(k,yy,0),P(k,yy,-10),"#3f342b",2.4*s);
  }
  // Warm pools of lamp light on the ground.
  for(const [lx,ly] of LAMPS){if(!G.passable("town",lx,ly))continue;const q=P(lx,ly);if(!this.visible(q,160))continue;this.glow(q.x,q.y,70*s,35*s,"#f6d699","38")}
 }else{
  const w=d.width,h=d.height;
  const back=[P(0,0,0),P(w,0,0),P(w,0,70),P(0,0,70)],left=[P(0,0,0),P(0,h,0),P(0,h,70),P(0,0,70)];
  this.poly(back,this.vgrad(back,"#3d575c","#2c4247"),"#182f34",1.6);
  this.poly(left,this.vgrad(left,"#4c6667","#344c4f"),"#263a40",1.6);
  this.poly([P(0,0,0),P(w,0,0),P(w,0,22),P(0,0,22)],state.area==="sheriff"?"#46585a":"#5e4535");
  this.poly([P(0,0,0),P(0,h,0),P(0,h,22),P(0,0,22)],state.area==="sheriff"?"#3e5052":"#553e30");
  this.line(P(0,0,22),P(w,0,22),"#c9b58a",1.4);this.line(P(0,0,22),P(0,h,22),"#c9b58a",1.4);
  for(let i=1;i<w;i+=2.8)this.wallWindow(i,0,1.25,28,60,"x");
  if(state.area==="sheriff")this.floorMats(state);
 }
};

// Overcrowding: people sleeping on thin mats in the aisles between bunks. No pillow.
const MAT_SPOTS=(()=>{const out=[];for(let y=14.4;y>=1.2;y-=1.0)for(const x of [11.25,12.45,13.65])out.push({x,y});for(const cell of D.jail.cells)for(let x=cell.x+.1;x<cell.x+cell.w-1;x+=1.2)out.push({x,y:15.05});return out})();
W.floorMats=function(state){
 const list=(G.floorSleepers?G.floorSleepers(state):[]).slice(0,MAT_SPOTS.length),s=this.zoom,P=(x,y,z)=>this.project(x,y,z||0);
 list.forEach((n,i)=>{
  const m=MAT_SPOTS[i],x=m.x,y=m.y,w=1.05,h=.8;
  this.poly([P(x+.04,y+.08),P(x+w+.06,y+.08),P(x+w+.06,y+h+.08),P(x+.04,y+h+.08)],"#0e1c1d44");
  this.poly([P(x,y),P(x+w,y),P(x+w,y+h),P(x,y+h)],"#76837a","#3f4b46",1);
  this.poly([P(x+.04,y+.05,1),P(x+w-.04,y+.05,1),P(x+w-.04,y+h-.05,1),P(x+.04,y+h-.05,1)],"#8a978d");
  const head=P(x+.2,y+.42,4),a=P(x+.36,y+.42,5),b=P(x+.98,y+.42,5);
  this.line(a,b,"#6d6152",11*s);this.line(a,b,"#8b7c66",8*s);
  this.line({x:a.x,y:a.y-1.5*s},{x:b.x,y:b.y-1.5*s},"#a39276",2*s);
  this.ellipse(head.x,head.y,4.6*s,4*s,n.skin||"#8d5a3f","#3a2b22",.8);
  this.ellipse(head.x-1*s,head.y-2*s,3.4*s,2*s,n.hair||"#302e2d");
 });
};
W.bubble=function(px,py,text,dark){
 const c=this.ctx,s=this.zoom,fs=Math.max(10,Math.round(11*Math.min(1.2,s+.25)));
 c.save();c.font="600 "+fs+"px system-ui,sans-serif";
 const lines=[];let cur="";for(const w of text.split(" ")){const tryS=cur?cur+" "+w:w;if(c.measureText(tryS).width>200&&cur){lines.push(cur);cur=w}else cur=tryS}lines.push(cur);
 const bw=Math.max(...lines.map(l=>c.measureText(l).width))+16,bh=lines.length*(fs+3)+10,x=px-bw/2,y=py-18-bh;
 c.beginPath();c.roundRect(x,y,bw,bh,7);c.moveTo(px-6,y+bh);c.lineTo(px,y+bh+8);c.lineTo(px+6,y+bh);c.closePath();
 c.fillStyle=dark?"#1d3a3ef2":"#f4ecdcf2";c.fill();c.strokeStyle=dark?"#c9a663":"#7b5a45";c.lineWidth=1.2;c.stroke();
 c.fillStyle=dark?"#f1dfb4":"#2b2420";c.textAlign="center";c.textBaseline="top";lines.forEach((l,j)=>c.fillText(l,px,y+5+j*(fs+3)));
 c.restore();
};
W.matBubbles=function(state){
 const list=(G.floorSleepers?G.floorSleepers(state):[]).slice(0,MAT_SPOTS.length),pool=G.floorComplaints||[];if(!list.length||!pool.length)return;
 const lang=this.lang==="es"?"es":"en",phase=this.t/3.5,beat=Math.floor(phase),late=phase-beat>.5,shown=Math.min(2,list.length);
 const safe=list.map((_,i)=>i).filter(i=>{const m=MAT_SPOTS[i],h=this.project(m.x+.2,m.y+.42,4);return h.x>300&&h.x<this.W-300&&h.y>190&&h.y<this.H-190});
 if(late&&G.staffReplies?.length){const d=G.dims("sheriff").desk,q=this.project(d.x,d.y,70);this.bubble(q.x,q.y,(lang==="es"?"Agente: ":"Deputy: ")+G.staffReplies[beat%G.staffReplies.length][lang],true)}
 for(let k=0;k<shown;k++){
  if(late&&k>0)break;
  if(!safe.length)break;
  const i=safe[(beat*3+k*Math.max(1,Math.floor(safe.length/2)))%safe.length],m=MAT_SPOTS[i],head=this.project(m.x+.2,m.y+.42,4);
  this.bubble(head.x,head.y,pool[(beat+k*4+i)%pool.length][lang],false);
 }
};
W.winArt=function(x,y,w,lo,hi,axis,lit){
 const P=(t,z)=>axis==="x"?this.project(x+t,y,z):this.project(x,y+t,z);
 if(lit)this.poly([P(-.1,lo-4),P(w+.1,lo-4),P(w+.1,hi+4),P(-.1,hi+4)],"rgba(255,196,110,0.13)");
 this.poly([P(0,lo),P(w,lo),P(w,hi),P(0,hi)],"#d9ceb5","#3b4646",.8);
 const q=[P(.07,lo+2.5),P(w-.07,lo+2.5),P(w-.07,hi-2.5),P(.07,hi-2.5)];
 this.poly(q,lit?this.vgrad(q,"#ffe4a3","#df9a4b"):this.vgrad(q,"#536e74","#2a3c42"));
 if(!lit)this.poly([P(.1,hi-3),P(w*.42,hi-3),P(w*.2,lo+3),P(.1,lo+3)],"rgba(255,255,255,0.09)");
 this.line(P(w/2,lo+2),P(w/2,hi-2),"#3b4646",1.1);this.line(P(.07,(lo+hi)/2),P(w-.07,(lo+hi)/2),"#3b4646",1);
 this.line(P(-.06,lo-1),P(w+.06,lo-1),"#ece2c8",1.7);
};

W.flag=function(px,py,kind){
 const c=this.ctx,s=this.zoom,top={x:px,y:py-48*s};
 this.line({x:px,y:py},top,"#d8d2c2",1.8*s);this.ellipse(top.x,top.y,2*s,2*s,"#d6b76f");
 const fw=24*s,fh=15*s,wv=i=>Math.sin(this.t*3.2+i*1.3)*1.7*s;
 const pts=[];for(let i=0;i<=4;i++)pts.push({x:top.x+fw*i/4,y:top.y+2*s+wv(i)});
 const bot=pts.map(p=>({x:p.x,y:p.y+fh}));
 const quad=(i0,i1,f0,f1,col)=>{const a=pts[i0],b=pts[i1],ay=a.y+(bot[i0].y-a.y)*f0,by=b.y+(bot[i1].y-b.y)*f0,ay2=a.y+(bot[i0].y-a.y)*f1,by2=b.y+(bot[i1].y-b.y)*f1;this.poly([{x:a.x,y:ay},{x:b.x,y:by},{x:b.x,y:by2},{x:a.x,y:ay2}],col)};
 for(let i=0;i<4;i++){
  if(kind==="us"){for(let k=0;k<5;k++)quad(i,i+1,k/5,(k+1)/5,k%2?"#f1ece2":"#b33a3f");if(i<2)quad(i,i+1,0,.6,"#2e3f6e")}
  else{quad(i,i+1,0,1,"#2b4f86")}
 }
 if(kind==="la"){const m={x:(pts[1].x+pts[3].x)/2,y:(pts[2].y+bot[2].y)/2};this.ellipse(m.x,m.y,4*s,3.4*s,"#f0ead8","#c9a663",.8)}
};

W.building=function(o){
 const p=(x,y,z=0)=>this.project(x,y,z),c=this.ctx,s=this.zoom,x=o.x,y=o.y,w=o.w,h=o.h,z=86+o.rank*6,F=y+h,R=x+w;
 if(!this.visible(p(x+w*.5,y+h*.5,z/2),440))return;
 const st=STYLE[o.id]||{},pal=st.pal||[o.colors[1],o.colors[0],o.colors[2]];
 const lang=this.lang==="es"?"es":"en";
 // Soft cast shadow toward the lower right.
 this.poly([p(x+.1,y+.1),p(R+1.0,y+.1),p(R+1.0,F+1.0),p(x+.1,F+1.0)],"#0a1d2030");
 this.poly([p(x+.1,y+.1),p(R+.55,y+.1),p(R+.55,F+.55),p(x+.1,F+.55)],"#0a1d2045");
 const fq=[p(x,F,0),p(R,F,0),p(R,F,z),p(x,F,z)],sq=[p(R,y,0),p(R,F,0),p(R,F,z),p(R,y,z)];
 this.poly(fq,this.vgrad(fq,shade(pal[0],.12),shade(pal[0],-.14)),"#2e3b3c",1.1);
 this.poly(sq,this.vgrad(sq,shade(pal[1],.03),shade(pal[1],-.24)),"#2e3b3c",1.1);
 // Masonry.
 const m=new Path2D(),L=(a,b)=>{m.moveTo(a.x,a.y);m.lineTo(b.x,b.y)};
 const step=st.mat==="brick"?6:14;
 for(let k=step,r=0;k<z-10;k+=step,r++){
  L(p(x,F,k),p(R,F,k));L(p(R,y,k),p(R,F,k));
  const off=(r%2)*(st.mat==="brick"?.25:.5),gap=st.mat==="brick"?.5:1;
  for(let t=off+gap;t<w;t+=gap)L(p(x+t,F,k),p(x+t,F,k-step));
  for(let t=off+gap;t<h;t+=gap)L(p(R,y+t,k),p(R,y+t,k-step));
 }
 c.save();c.strokeStyle=st.mat==="brick"?"rgba(45,22,12,0.20)":"rgba(255,255,255,0.10)";c.lineWidth=Math.max(.5,.7*s);c.stroke(m);c.restore();
 if(st.bands)for(const k of [44,46])this.line(p(x,F,k),p(R,F,k),"#e9e1cc88",1.4);
 // Plinth and cornice.
 this.poly([p(x,F,0),p(R,F,0),p(R,F,7),p(x,F,7)],"rgba(20,30,30,0.35)");
 this.poly([p(R,y,0),p(R,F,0),p(R,F,7),p(R,y,7)],"rgba(20,30,30,0.40)");
 this.poly([p(x-.06,F+.06,z-9),p(R+.06,F+.06,z-9),p(R+.06,F+.06,z),p(x-.06,F+.06,z)],shade(pal[0],.22),"#5d6764",.8);
 this.poly([p(R+.06,y-.06,z-9),p(R+.06,F+.06,z-9),p(R+.06,F+.06,z),p(R+.06,y-.06,z)],shade(pal[1],.08),"#5d6764",.8);
 // Windows: two floors, some lit.
 for(let f=0;f<2;f++){
  const lo=f?z-43:14,hi=f?z-17:36;
  for(let i=.45;i<w-.65;i+=1.22){if(!f&&Math.abs(x+i+.36-o.door.x)<(st.portico?1.9:.9))continue;this.winArt(x+i,F,.73,lo,hi,"x",hash(o.rank*7+f,Math.round(i*10),1)>.4)}
  for(let i=.45;i<h-.65;i+=1.22)this.winArt(R,y+i,.73,lo,hi,"y",hash(o.rank*7+f,Math.round(i*10),2)>.5);
 }
 // Roof with overhang, parapet and details.
 const roof=[p(x-.14,y-.14,z+5),p(R+.14,y-.14,z+5),p(R+.14,F+.14,z+5),p(x-.14,F+.14,z+5)];
 this.poly(roof,this.vgrad(roof,shade(pal[2],.14),shade(pal[2],-.08)),"#d8cba97c",1.8);
 this.poly([p(x+.25,y+.25,z+6),p(R-.25,y+.25,z+6),p(R-.25,F-.25,z+6),p(x+.25,F-.25,z+6)],shade(pal[2],-.12),"#87978b",1);{const sm=new Path2D();for(let i=.55;i<h-.3;i+=.55){const a1=p(x+.3,y+i,z+6),b1=p(R-.3,y+i,z+6);sm.moveTo(a1.x,a1.y);sm.lineTo(b1.x,b1.y)}c.save();c.strokeStyle="rgba(200,215,205,0.10)";c.lineWidth=1;c.stroke(sm);c.restore();this.line(p(x-.14,F+.14,z+5),p(R+.14,F+.14,z+5),"#efe3c4aa",1.6);this.line(p(R+.14,y-.14,z+5),p(R+.14,F+.14,z+5),"#efe3c466",1.4)}
 if(o.id==="council"||o.id==="state"||o.id==="senate"||o.id==="president"){
  const a=x+w*.5,b=y+h*.5,Rr={x:a-.74,y:b-.74,w:1.48,h:1.48},top=z+26,low=(xx,yy)=>p(xx,yy,z+6);
  const f1=[low(Rr.x,Rr.y+Rr.h),low(Rr.x+Rr.w,Rr.y+Rr.h),p(Rr.x+Rr.w,Rr.y+Rr.h,top),p(Rr.x,Rr.y+Rr.h,top)];
  this.poly(f1,this.vgrad(f1,"#d5ccb8","#a39b88"),"#596765",1.1);
  this.poly([low(Rr.x+Rr.w,Rr.y),low(Rr.x+Rr.w,Rr.y+Rr.h),p(Rr.x+Rr.w,Rr.y+Rr.h,top),p(Rr.x+Rr.w,Rr.y,top)],"#8a8a80","#596765",1.1);
  for(let t=.18;t<1.4;t+=.3){this.line(p(Rr.x+t,Rr.y+Rr.h,z+9),p(Rr.x+t,Rr.y+Rr.h,top-3),"#f2ecdc",2.2*s)}
  const dome=p(a,b,top+5),g=c.createRadialGradient(dome.x-10*s,dome.y-12*s,2,dome.x,dome.y,34*s);
  g.addColorStop(0,"#b9d2c8");g.addColorStop(.55,"#6f918a");g.addColorStop(1,"#3f5d59");
  c.save();c.beginPath();c.ellipse(dome.x,dome.y,31*s,18*s,0,Math.PI,0);c.lineTo(dome.x+31*s,dome.y+3*s);c.ellipse(dome.x,dome.y+3*s,31*s,7*s,0,0,Math.PI);c.closePath();c.fillStyle=g;c.fill();c.strokeStyle="#c7d0bb";c.lineWidth=1.3;c.stroke();c.restore();
  this.line({x:dome.x,y:dome.y-26*s},{x:dome.x,y:dome.y-14*s},"#c5a369",2);
  this.ellipse(dome.x,dome.y-27*s,4*s,4*s,"#e2c37b","#8e6f3a",.8);
 }else{
  for(let k=0;k<2;k++){const a=x+1.1+k*(w-2.2),b=y+1.1,z0=z+6,z1=z+15;this.poly([p(a,b+.6,z0),p(a+.6,b+.6,z0),p(a+.6,b+.6,z1),p(a,b+.6,z1)],"#8d8b80","#55584f",1);this.poly([p(a+.6,b,z0),p(a+.6,b+.6,z0),p(a+.6,b+.6,z1),p(a+.6,b,z1)],"#6f6e66","#55584f",1);this.poly([p(a,b,z1),p(a+.6,b,z1),p(a+.6,b+.6,z1),p(a,b+.6,z1)],"#a7a497","#55584f",1)}
 }
 if(st.flag){const fp=p(x+.55,F-.4,z+6);this.flag(fp.x,fp.y,st.flag)}
 // Entrance: recessed doorway with warm interior light.
 const d=o.door.x,dx=d-.52;
 const spill=p(d,F+.9,0);this.glow(spill.x,spill.y,46*s,20*s,"#f3c77a","30");
 this.poly([p(dx,F,1),p(dx+1.04,F,1),p(dx+1.04,F,38),p(dx,F,38)],"#1b2729","#dfc69b",2);
 const inner=[p(dx+.1,F,2),p(dx+.94,F,2),p(dx+.94,F,24),p(dx+.1,F,24)];this.poly(inner,this.vgrad(inner,"#f5cf86","#c98a46"));
 this.line(p(d,F,2),p(d,F,36),"#6f6853",1.4);
 this.poly([p(dx-.22,F,0),p(dx+1.26,F,0),p(dx+1.26,F+.27,0),p(dx-.22,F+.27,0)],"#bbb29e","#6a756d",1);
 this.poly([p(dx-.33,F+.27,0),p(dx+1.37,F+.27,0),p(dx+1.37,F+.48,0),p(dx-.33,F+.48,0)],"#9a978a","#626f69",1);
 if(st.awning){
  for(let k=0;k<6;k++){const a0=dx-.25+k*.26,a1=a0+.26;this.poly([p(a0,F,44),p(a1,F,44),p(a1,F+.42,34),p(a0,F+.42,34)],k%2?"#e8dcc0":"#7d3a35","#4a3a33",.6)}
 }
 let signZ=47;
 if(st.portico){
  const xs=[d-1.55,d-.85,d+.85,d+1.55].filter(v=>v>x+.25&&v<R-.25),x0=Math.min(...xs)-.32,x1=Math.max(...xs)+.32,Y=F+.34;
  this.poly([p(x0,F,1),p(x1,F,1),p(x1,Y+.12,1),p(x0,Y+.12,1)],"#cfc8b6","#7c7d72",.8);
  for(const cx of xs){
   const b0=p(cx,Y,2),t0=p(cx,Y,50);
   this.line(b0,t0,"#9f998a",8*s);this.line({x:b0.x-1.2*s,y:b0.y},{x:t0.x-1.2*s,y:t0.y},"#f1ebdc",5*s);
   this.ellipse(t0.x,t0.y,5.5*s,2.4*s,"#e7e0cf","#8f8a7b",.6);this.ellipse(b0.x,b0.y,5.5*s,2.4*s,"#d4cdbc","#8f8a7b",.6);
  }
  this.poly([p(x0,Y,50),p(x1,Y,50),p(x1,Y,58),p(x0,Y,58)],"#e1d9c8","#8f8a7b",1);
  this.poly([p(x0,Y,58),p(x1,Y,58),p((x0+x1)/2,Y,74)],"#e9e2d2","#8f8a7b",1.1);
  this.poly([p(x0+.5,Y,60),p(x1-.5,Y,60),p((x0+x1)/2,Y,70)],"#d4ccba");
  signZ=54;
 }
 // Name sign, screen-aligned so it stays readable.
 if(s>=.55){
  const name=o.name[lang]||o.name.en,sp=p(d,F+(st.portico?.36:.02),signZ),fs=Math.max(9,Math.round(10.5*s));
  c.save();c.font="700 "+fs+"px Georgia,serif";const tw=c.measureText(name).width+14*s,th=fs+7*s;
  c.beginPath();c.roundRect(sp.x-tw/2,sp.y-th/2,tw,th,3*s);c.fillStyle="#132a2ee8";c.fill();c.strokeStyle="#c9a663";c.lineWidth=1.2;c.stroke();
  c.fillStyle="#f1dfb4";c.textAlign="center";c.textBaseline="middle";c.fillText(name,sp.x,sp.y+.5);
  if(st.star){const sx=sp.x-tw/2-8*s,sy=sp.y,pts=[];for(let i=0;i<10;i++){const a=-Math.PI/2+i*Math.PI/5,r=i%2?2.4*s:5.6*s;pts.push({x:sx+Math.cos(a)*r,y:sy+Math.sin(a)*r})}this.poly(pts,"#f2d27a","#8b6429",.7)}
  c.restore();
 }
};

W.tree=function(x,y){
 const p=this.project(x,y),c=this.ctx,seed=hash(Math.round(x*10),Math.round(y*10),5),s=this.zoom*(.85+seed*.35);
 this.ellipse(p.x+9*s,p.y+1*s,32*s,12*s,"#0b1d1f40");
 c.save();c.lineCap="round";
 if(seed<.28){
  this.line(p,{x:p.x,y:p.y-18*s},"#4b3b2d",6*s);
  const g=c.createRadialGradient(p.x-8*s,p.y-44*s,2,p.x,p.y-34*s,28*s);g.addColorStop(0,"#5e8a6a");g.addColorStop(.6,"#2f5a46");g.addColorStop(1,"#1d3b32");
  this.ellipse(p.x,p.y-36*s,21*s,24*s,g,"#1d3a31",1);
  for(let i=0;i<5;i++){const a=hash(i,Math.round(seed*97),8);this.ellipse(p.x+(-14+a*28)*s,p.y+(-50+hash(i,3,Math.round(seed*50))*28)*s,2.6*s,2*s,"#f2ecdc")}
  c.restore();return;
 }
 this.line(p,{x:p.x+2*s,y:p.y-26*s},"#4a3a2c",8*s);
 this.line({x:p.x+1*s,y:p.y-19*s},{x:p.x-15*s,y:p.y-33*s},"#4a3a2c",4.5*s);
 this.line({x:p.x+2*s,y:p.y-21*s},{x:p.x+17*s,y:p.y-35*s},"#4a3a2c",4.5*s);
 c.restore();
 for(const [bx,by,rx,ry] of [[-19,-40,17,11],[17,-41,18,11],[0,-48,23,15],[-7,-35,15,9],[10,-33,14,9]]){
  const g=c.createRadialGradient(p.x+(bx-7)*s,p.y+(by-7)*s,1,p.x+bx*s,p.y+by*s,rx*1.25*s);
  g.addColorStop(0,"#8ba877");g.addColorStop(.55,"#4c7351");g.addColorStop(1,"#2a4b3c");
  this.ellipse(p.x+bx*s,p.y+by*s,rx*s,ry*s,g);
 }
 for(let i=0;i<8;i++){
  const mx=p.x+(-24+i*7)*s,my=p.y+(-31-Math.abs(i-3.5)*1.5)*s,len=(8+hash(i,Math.round(seed*100),7)*11)*s,sw=Math.sin(this.t*1.3+i+seed*6)*1.6*s;
  this.line({x:mx,y:my},{x:mx+sw,y:my+len},"#aab8a2b5",1.4*s);
 }
};

W.lamp=function(x,y){
 const p=this.project(x,y),s=this.zoom;
 this.ellipse(p.x,p.y,8*s,3.5*s,"#0d1e1d80");
 this.poly([{x:p.x-4*s,y:p.y},{x:p.x+4*s,y:p.y},{x:p.x+2.5*s,y:p.y-8*s},{x:p.x-2.5*s,y:p.y-8*s}],"#27312f");
 this.line({x:p.x,y:p.y-8*s},{x:p.x,y:p.y-54*s},"#27312f",3.2*s);
 this.ellipse(p.x,p.y-14*s,3*s,1.4*s,"#c7a466");
 this.line({x:p.x-10*s,y:p.y-52*s},{x:p.x+10*s,y:p.y-52*s},"#27312f",2*s);
 for(const k of [-10,10]){
  const q={x:p.x+k*s,y:p.y-47*s};
  this.glow(q.x,q.y,24*s,24*s,"#ffd99a","bb");
  this.poly([{x:q.x-3.5*s,y:q.y-6*s},{x:q.x+3.5*s,y:q.y-6*s},{x:q.x+2.5*s,y:q.y+4*s},{x:q.x-2.5*s,y:q.y+4*s}],"#ffe6ad","#3d4643",1);
  this.poly([{x:q.x-4.5*s,y:q.y-6*s},{x:q.x+4.5*s,y:q.y-6*s},{x:q.x,y:q.y-10*s}],"#27312f");
 }
};

// Characters: softer contact shadow and a faint rim of lamp light beneath each figure.
const baseHuman=W.human;
W.human=function(a,isPlayer=false,state){
 const pos=this.project(a.x,a.y);
 if(this.visible(pos,100)&&state&&state.area==="town"){const s=this.zoom*(isPlayer?1.1:.94);this.glow(pos.x,pos.y+1*s,22*s,8*s,"#06141a","55")}
 return baseHuman.call(this,a,isPlayer,state);
};
})();

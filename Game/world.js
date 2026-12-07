/* Isometric renderer + deterministic navigation. No network/dependencies.
   Coordinates are in tiles; movement/collision are independent of the artwork. */
(function(){
"use strict";
const D=window.GOL_DATA;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const hash=(x,y,k=0)=>{let a=Math.imul(x+101,374761393)^Math.imul(y+41,668265263)^Math.imul(k+3,1274126177);a=Math.imul(a^(a>>>13),1274126177);return ((a^(a>>>16))>>>0)/4294967296};
const roomFurniture=[
{x:1.0,y:1.1,w:2.2,h:.72,kind:"bookshelf"},
{x:10.6,y:1.1,w:2.2,h:.72,kind:"bookshelf"},
{x:4.1,y:3.1,w:5.8,h:1.8,kind:"desk"},
{x:1.0,y:6.2,w:2.1,h:1.3,kind:"table"},
{x:10.6,y:6.2,w:2.1,h:1.3,kind:"table"}
];
const room={width:14,height:12,spawn:{x:7.5,y:10},exit:{x:7.5,y:11.05},desk:{x:7.5,y:6}};
const jailRoom={width:26,height:20,spawn:{x:12.5,y:18.5},exit:{x:12.5,y:19.05},desk:{x:12.5,y:17.65}};
function dims(area){return area==="town"?D.world:area==="sheriff"?jailRoom:room}
const jailBunks=D.jail.cells.flatMap(cell=>Array.from({length:25},(_,i)=>({id:cell.id+"-bunk-"+i,wing:cell.wing,index:i,x:cell.x+(i%5)*2,y:cell.y+Math.floor(i/5)*3,w:1.05,h:1.8,kind:"cell"})));
const jailFurniture=[...jailBunks,{x:10.3,y:15.8,w:4.5,h:1.05,kind:"desk"},{x:3,y:17.2,w:2.4,h:1.1,kind:"table"},{x:21,y:17.2,w:2.4,h:1.1,kind:"table"}];
function obstacles(area){return area==="town"?D.offices:area==="sheriff"?jailFurniture:roomFurniture}
function passable(area,x,y,r=.23){
 const d=dims(area);
 if(x-r<(area==="town"?3.02:.30)||x+r>d.width-.10||y-r<(area==="town"?.10:.30)||y+r>d.height-.10)return false;
 for(const b of obstacles(area))if(x+r>b.x&&x-r<b.x+b.w&&y+r>b.y&&y-r<b.y+b.h)return false;
 return true;
}
function jailBunkBeds(b,state){
 const j=state.jail||{};
 return [0,1].map(tier=>{
  const local=b.index<2&&tier===0,localId=j.reviewed?.[b.wing*2+b.index];
  let resident=null;
  if(local)resident=j.released?.includes(localId)?((localId===D.jail.paroleId&&j.extras?.length)?j.extras[0]:null):D.jail.residents.find(n=>n.id===localId)||null;
  else if(j.imported){const slot=b.index<2?b.index:b.index*2+tier-2;resident=D.jail.transferRoster[b.wing*48+slot]||null;}
  return {id:b.id+"-"+tier,bunkId:b.id,x:b.x,y:b.y,w:b.w,h:b.h,tier,z:tier?39:7,resident};
 });
}
function jailBayBeds(cell,state){return jailBunks.filter(b=>b.wing===cell.wing).flatMap(b=>jailBunkBeds(b,state));}
// The beds are furniture. Each booked resident has one separate standing sprite.
function dormPeople(state){
 return D.jail.cells.flatMap(cell=>jailBayBeds(cell,state)).filter(b=>b.resident).map(b=>({...b.resident,x:b.x+1.52,y:b.y+(b.tier===0?.35:1.46),color:"#cc9b66",dorm:true,moving:false}));
}
const SUSPECT_FIRST=["Andre","Calvin","Darius","Isaac","Jerome","Kevin","Lionel","Malcolm","Nathan","Owen","Reggie","Samuel","Terrell","Victor","Wesley","Curtis","Derek","Gerald","Howard","Julian"];
const SUSPECT_LAST=["Allen","Banks","Carter","Dawson","Ellis","Foster","Grant","Hayes","Irving","Jordan","Keller","Lane","Monroe","Nash","Owens","Porter","Rhodes","Simmons","Tate","Wells"];
const SUSPECT_FILES=[["reason not recorded","motivo sin registrar"],["review pending","revisión pendiente"],["missing supporting record","falta documento de respaldo"],["on the club's list","en la lista del club"]];
function suspectProfile(seq){
 const s=Math.max(0,Math.floor(seq)||0),f=SUSPECT_FIRST[(s*7+3)%SUSPECT_FIRST.length],l=SUSPECT_LAST[(s*11+5)%SUSPECT_LAST.length],file=SUSPECT_FILES[s%SUSPECT_FILES.length],no=String(s+5).padStart(2,"0");
 const skins=["#8d5a3f","#ad7854","#a56e4c","#76503b","#6b4533","#956347"],hair=["#302e2d","#47382d","#302c2a","#3a2f28"],cloth=["#856c54","#567c7b","#986c69","#6d778e","#7a6f55","#5f6f68"];
 return {id:"suspect-"+s,name:D.tr(f+" "+l,f+" "+l),file:D.tr("File "+no+" · "+file[0],"Expediente "+no+" · "+file[1]),skin:skins[s%skins.length],hair:hair[s%hair.length],color:cloth[(s*5+1)%cloth.length],castRace:"Black",castGender:"male",company:false};
}
const floorComplaints=[
 ["Floor again. The concrete's cold all night.","Otra vez el piso. El concreto está frío toda la noche."],
 ["No pillow. Not even a real blanket.","Sin almohada. Ni una manta de verdad."],
 ["They keep packing us in like sardines.","Nos siguen amontonando como sardinas."],
 ["My back's done. A week on this mat.","Tengo la espalda destrozada. Una semana en esta colchoneta."],
 ["Somebody stepped on me going to the toilet.","Alguien me pisó camino al baño."],
 ["They get paid for a bed I ain't got.","Les pagan por una cama que no tengo."],
 ["Lights never go off out here in the aisle.","Aquí en el pasillo nunca apagan la luz."],
 ["I asked for a bed. They said jail ain't supposed to be fun.","Pedí una cama. Me dijeron que la cárcel no tiene que ser divertida."],
 ["Filed a grievance. Still on the floor.","Puse una queja. Sigo en el piso."]
].map(([en,es])=>D.tr(en,es));
const staffReplies=[
 ["Jail ain't supposed to be fun.","La cárcel no tiene que ser divertida."],
 ["You'll be okay.","Vas a estar bien."],
 ["It's only temporary.","Es solo temporal."],
 ["Should've thought about that before you did what you did.","Lo hubieras pensado antes de hacer lo que hiciste."],
 ["No beds. Tough luck.","No hay camas. Mala suerte."]
].map(([en,es])=>D.tr(en,es));
function floorSleepers(state){
 const j=state?.jail||{},ex=j.extras||[];
 return ex.slice((j.released||[]).includes(D.jail.paroleId)&&ex.length?1:0);
}
const wander={};
function suspectsOnStreet(state){return state?.rank===1&&state.jail?.imported&&!(state.jail.released?.length&&!state.jail.paroleRefused)?(state.jail.suspects||[]):[]}
function wanderXY(n){const w=wander[n.id];return w?{x:w.x,y:w.y,moving:w.moving,facing:w.facing}:{}}
function clearPath(a,tx,ty){for(let k=1;k<=6;k++){const u=k/6;if(!passable("town",a.x+(tx-a.x)*u,a.y+(ty-a.y)*u,.3))return false}return true}
function updateWander(dt,state,frozen){
 if(!state||state.area!=="town")return;
 for(const n of [...D.extras,...suspectsOnStreet(state)]){
  let w=wander[n.id];if(!w||w.hx!==n.x||w.hy!==n.y)w=wander[n.id]={hx:n.x,hy:n.y,x:n.x,y:n.y,tx:n.x,ty:n.y,wait:1+Math.random()*3,moving:false,facing:1};
  if(frozen||Math.hypot(state.x-w.x,state.y-w.y)<3){w.moving=false;continue}
  if(w.wait>0){w.wait-=dt;w.moving=false;continue}
  const dx=w.tx-w.x,dy=w.ty-w.y,d=Math.hypot(dx,dy);
  if(d<.05){
   for(let k=0;k<8;k++){const a=Math.random()*Math.PI*2,r=.4+Math.random()*1.2,tx=n.x+Math.cos(a)*r,ty=n.y+Math.sin(a)*r;if(passable("town",tx,ty,.3)&&!D.offices.some(o=>Math.hypot(o.door.x-tx,o.door.y-ty)<1.2)&&clearPath(w,tx,ty)){w.tx=tx;w.ty=ty;break}}
   w.wait=1.5+Math.random()*3.5;w.moving=false;continue;
  }
  const step=Math.min(d,.75*dt);w.x+=dx/d*step;w.y+=dy/d*step;w.moving=true;w.facing=(dx-dy)>=0?1:-1;
 }
}
function streetPeople(state){
 const cases=state&&state.rank>=1&&state.jail?.started?D.jail.residents
 .filter(n=>!state.jail.reviewed.includes(n.id)||(state.jail.released?.includes(n.id)&&state.jail.releaseWalk?.area!=="sheriff"))
 .map(n=>{const released=!!state.jail.released?.includes(n.id),walk=released&&n.id===D.jail.paroleId?state.jail.releaseWalk:null;return {...n,...(walk?{x:walk.x,y:walk.y,moving:!walk.done,facing:walk.facing||1}:{}),released,custodyCase:!released}}): [];
 return state?.rank===1&&state.jail?.imported&&state.jail?.released?.length&&!state.jail.paroleRefused?cases.filter(n=>n.id===D.jail.paroleId):[...D.extras.map(n=>({...n,...wanderXY(n)})),...cases,...suspectsOnStreet(state).map(n=>({...n,...wanderXY(n),suspect:true,custodyCase:false}))];
}
// Conservative screen-space visibility bounds, independent of camera and zoom.
// Every interactive actor uses the same geometry; character identity is irrelevant.
function silhouetteOverlap(depth,box,person,isPlayer=false){
 if(depth<=person.x+person.y)return false;
 const px=(person.x-person.y)*45,py=(person.x+person.y)*22.5;
 const side=isPlayer?25:22,up=isPlayer?88:78;
 return px+side>box.left&&px-side<box.right&&py+8>box.top&&py-up<box.bottom;
}
function buildingCoversActor(o,person,isPlayer=false){
 const {x,y,w,h}=o,z=86+o.rank*6;
 return silhouetteOverlap(x+y+w+h-.15,{
  left:(x-y-h)*45-12,right:(x+w-y)*45+12,
  top:(x+y)*22.5-z-65,bottom:(x+w+y+h)*22.5+16
 },person,isPlayer);
}
function propCoversActor(kind,x,y,depth,person,isPlayer=false){
 const px=(x-y)*45,py=(x+y)*22.5,tree=kind==="tree",side=tree?29:13;
 return silhouetteOverlap(depth,{left:px-side,right:px+side,top:py-(tree?65:60),bottom:py+8},person,isPlayer);
}
// Interior visibility uses the same conservative projection bounds as the street.
function furnitureCoversActor(b,person,isPlayer=false){
 const {x,y,w,h}=b,cell=b.kind==="cell";
 const top=cell?53:b.kind==="bookshelf"?81:b.kind==="desk"?62:29;
 const pad=b.kind==="desk"?17:8;
 return silhouetteOverlap(x+y+w+h-(cell?.15:.1),{
  left:(x-y-h)*45-pad,right:(x+w-y)*45+pad,
  top:(x+y)*22.5-top,bottom:(x+w+y+h)*22.5+9
 },person,isPlayer);
}
function targets(area,state){
 if(area==="town")return [...D.offices.map(o=>({id:o.id,type:"door",x:o.door.x,y:o.door.y,name:o.name,rank:o.rank,office:o})),...streetPeople(state).map(n=>({...n,type:"npc"}))];
 const o=D.offices.find(o=>o.id===area);
 const r=dims(area);
 return [{id:"case",type:"case",x:r.desk.x,y:r.desk.y,name:area==="sheriff"?(state.rank>=2?D.successor.name:D.tr("Jail desk","Registro de la cárcel")):D.quests[area].npc,office:o,...(area==="sheriff"&&state.rank>=2?D.successor:{})},{id:"exit",type:"exit",...r.exit,name:D.tr("Return to district","Volver al distrito")}];
}
function nearestCell(area,x,y){
 const d=dims(area);let best=null,bd=Infinity;
 for(let yy=Math.max(0,Math.floor(y)-4);yy<Math.min(d.height,Math.floor(y)+5);yy++)for(let xx=Math.max(0,Math.floor(x)-4);xx<Math.min(d.width,Math.floor(x)+5);xx++){
 const cx=xx+.5,cy=yy+.5;let v=(cx-x)**2+(cy-y)**2;
 if(v<bd&&passable(area,cx,cy)){best={x:xx,y:yy};bd=v;}
 }return best
}
function route(area,from,to){
 const d=dims(area),a=nearestCell(area,from.x,from.y),b=nearestCell(area,to.x,to.y);
 if(!a||!b)return [];
 const key=(x,y)=>y*d.width+x, decode=k=>({x:k%d.width,y:Math.floor(k/d.width)});
 const start=key(a.x,a.y),goal=key(b.x,b.y);
 // BFS on cardinal tile steps. A small finite map makes this deterministic.
 const queue=[start],parent=new Map([[start,-1]]);let n=0;
 while(n<queue.length){let k=queue[n++];if(k===goal)break;const p=decode(k);
  for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){
   let x=p.x+dx,y=p.y+dy,v=key(x,y);
   if(x<0||y<0||x>=d.width||y>=d.height||parent.has(v)||!passable(area,x+.5,y+.5))continue;
   parent.set(v,k);queue.push(v)
  }
 }
 if(!parent.has(goal))return [];
 const points=[];let k=goal;
 while(k!==start){const p=decode(k);points.push({x:p.x+.5,y:p.y+.5});k=parent.get(k);}
 points.reverse();
 // Move to the start-cell center first when necessary to avoid cutting building corners.
 const center={x:a.x+.5,y:a.y+.5};
 if(Math.hypot(from.x-center.x,from.y-center.y)>.10)points.unshift(center);
 if(passable(area,to.x,to.y)&&Math.hypot(to.x-(b.x+.5),to.y-(b.y+.5))<.85)points.push({x:to.x,y:to.y});
 return points;
}
function isRoad(x,y){
 return (x>=10&&x<19)||(y>=11&&y<14)||(y>=17&&y<19)||(x>=25&&x<28)||(x>=3&&x<5)||(y>=24&&y<26)||(x>=17&&x<20&&y>=4);
}
const costumeProfiles=[
 {jacket:"#416d6a",pants:"#263b43",tie:"#34575a",hair:"#504138",lapel:"#345454",shirt:"#dbcfb4",kind:"civilian"},
 {jacket:"#c6a66f",pants:"#344943",tie:"#30483d",hair:"#504138",lapel:"#344943",shirt:"#e4c28c",kind:"sheriff"},
 {jacket:"#526471",pants:"#2b3743",tie:"#7d3440",hair:"#75685a",lapel:"#394b59",shirt:"#e6e4d7",kind:"auditor"},
 {jacket:"#5c6268",pants:"#353b40",tie:"#547b5a",hair:"#514539",lapel:"#3a484d",shirt:"#e9e6da",kind:"state"},
 {jacket:"#253c55",pants:"#273746",tie:"#75a1c1",hair:"#53493f",lapel:"#172c42",shirt:"#f0eadd",kind:"governor"},
 {jacket:"#334a64",pants:"#243646",tie:"#a67845",hair:"#9b9a8d",lapel:"#24374c",shirt:"#f1ebdd",kind:"senate"},
 {jacket:"#1f3358",pants:"#1e2b43",tie:"#bf363b",hair:"#cdb46e",lapel:"#162844",shirt:"#fff2e4",kind:"president"}
];
class World{
 constructor(canvas,mini){this.canvas=canvas;this.ctx=canvas.getContext("2d");this.mini=mini;this.mc=mini.getContext("2d");this.camera={x:D.world.start.x,y:D.world.start.y};this.area="town";this.jailOverview=true;this.t=0;this.W=1280;this.H=720;this.zoom=1;this.resize();}
 resize(){
  const r=this.canvas.getBoundingClientRect();this.W=Math.max(1,r.width);this.H=Math.max(1,r.height);this.dpr=Math.min(window.devicePixelRatio||1,1.6);
  this.canvas.width=Math.round(this.W*this.dpr);this.canvas.height=Math.round(this.H*this.dpr);
  this.updateZoom();
 }
 updateZoom(){
  if(this.area==="sheriff"&&this.jailOverview!==false){
   const wide=this.W>=1020&&this.H>=650;
   const aw=wide?this.W-510:this.W-20,ah=wide?this.H-240:this.H*.60;
   this.zoom=Math.max(.12,Math.min(aw/(45*(jailRoom.width+jailRoom.height)),ah/(22.5*(jailRoom.width+jailRoom.height)+70)));
  }else this.zoom=clamp(Math.min(this.W/1000,this.H/630),.70,1.14);
  this.tw=90*this.zoom;this.th=45*this.zoom;
 }
 resetCamera(p,area){this.area=area;this.updateZoom();this.camera.x=area==="sheriff"&&this.jailOverview!==false?jailRoom.width/2:p.x;this.camera.y=area==="sheriff"&&this.jailOverview!==false?jailRoom.height/2:p.y;}
 setJailOverview(show,p){this.jailOverview=!!show;this.resetCamera(p,this.area)}
 project(x,y,z=0){return {x:this.W*.5+(x-y-this.camera.x+this.camera.y)*this.tw*.5,y:this.H*.55+(x+y-this.camera.x-this.camera.y)*this.th*.5-z*this.zoom}}
 unproject(sx,sy){let a=(sx-this.W*.5)/(this.tw*.5),b=(sy-this.H*.55)/(this.th*.5);return {x:(a+b)/2+this.camera.x,y:(b-a)/2+this.camera.y}}
 poly(pts,fill,stroke=null,lw=1){
  const c=this.ctx;c.beginPath();c.moveTo(pts[0].x,pts[0].y);for(let i=1;i<pts.length;i++)c.lineTo(pts[i].x,pts[i].y);c.closePath();
  if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=lw;c.stroke()}
 }
 line(a,b,col,w=1){const c=this.ctx;c.beginPath();c.moveTo(a.x,a.y);c.lineTo(b.x,b.y);c.strokeStyle=col;c.lineWidth=w;c.stroke()}
 ellipse(x,y,rx,ry,fill,stroke=null,lw=1){const c=this.ctx;c.beginPath();c.ellipse(x,y,Math.max(.1,rx),Math.max(.1,ry),0,0,Math.PI*2);if(fill){c.fillStyle=fill;c.fill()}if(stroke){c.strokeStyle=stroke;c.lineWidth=lw;c.stroke()}}
 tile(x,y,fill,stroke,z=0){this.poly([this.project(x,y,z),this.project(x+1,y,z),this.project(x+1,y+1,z),this.project(x,y+1,z)],fill,stroke,.65)}
 visible(p,m=140){return p.x>-m&&p.x<this.W+m&&p.y>-m&&p.y<this.H+m}
 drawGround(state){
  const c=this.ctx;let grad=c.createLinearGradient(0,0,0,this.H);grad.addColorStop(0,"#233b40");grad.addColorStop(1,"#182b31");c.fillStyle=grad;c.fillRect(0,0,this.W,this.H);
  const d=dims(state.area),indoor=state.area!=="town";
  for(let y=0;y<d.height;y++)for(let x=0;x<d.width;x++){
    const p=this.project(x+.5,y+.5);
    if(!this.visible(p,100))continue;
    const f=hash(x,y);
    if(indoor){
      const k=(x+y)%2;
      this.tile(x,y,k?(f>.5?"#b0a18b":"#a89983"):(f>.5?"#9d9180":"#a49885"),"#6e746e");
      if(state.area!=="sheriff"&&x>=3&&x<11&&y>=6&&y<10)this.tile(x,y,((x+y)%2)?"#694c45":"#71514a","#b29662");
    }else if(x<3){
      const colors=["#244954","#2b5560","#28515a","#305c64"];this.tile(x,y,colors[Math.floor(f*4)],"#244953");
      let w=hash(x,y,2),wave=this.project(x+.14+w*.35,y+.45+.10*Math.sin(this.t*.9+y));
      this.line({x:wave.x-12*this.zoom,y:wave.y},{x:wave.x+17*this.zoom,y:wave.y-1*this.zoom},"#78a7a146",1.2);
    }else if(isRoad(x,y)){
      const colors=["#777d78","#858a80","#80857f","#8e9083","#747e7b"];this.tile(x,y,colors[Math.floor(f*5)],"#555f5f");
      const a=this.project(x+.1,y+.5),b=this.project(x+.9,y+.5);
      this.line(a,b,"#c2c4b333",.7);
      if((x+y)%2===0){const p1=this.project(x+.5,y+.08),p2=this.project(x+.5,y+.47);this.line(p1,p2,"#4d595b80",.7)}
    }else{
      const colors=["#526c5e","#5e7560","#5b715b","#64785c","#536b61"];this.tile(x,y,colors[Math.floor(f*5)],"#4b6356");
      if(f>.88){let a=this.project(x+.45,y+.4);this.line({x:a.x-3,y:a.y+2},{x:a.x+2,y:a.y-5},"#a4b18b66",1)}
    }
  }
  if(!indoor){
   // Stone seawall and timber piers, continuous along the harbor.
   for(let y=0;y<d.height;y++){
    const p=this.project(3,y+.5);if(!this.visible(p,100))continue;
    this.poly([this.project(2.87,y,0),this.project(3.1,y,0),this.project(3.1,y+1,0),this.project(2.87,y+1,0)],"#9c927d","#5b625b",.8);
   }
   for(const y of [6,14,23]){
    this.poly([this.project(.7,y,0),this.project(3.12,y,0),this.project(3.12,y+1.25,0),this.project(.7,y+1.25,0)],"#655246","#3a3b38",1.4);
    for(let k=.8;k<3;k+=.32)this.line(this.project(k,y),this.project(k,y+1.25),"#a39072",1);
   }
  }else{
   const w=d.width,h=d.height;
   this.poly([this.project(0,0,0),this.project(w,0,0),this.project(w,0,70),this.project(0,0,70)],"#334b50","#182f34",1.6);
   this.poly([this.project(0,0,0),this.project(0,h,0),this.project(0,h,70),this.project(0,0,70)],"#435b5c","#263a40",1.6);
   for(let i=1;i<w;i+=2.8)this.wallWindow(i,0,1.25,18,54,"x");
  }
 }
 wallWindow(x,y,w,lo,hi,axis="x",shade="#344a50"){
  const P=(t,z)=>axis==="x"?this.project(x+t,y,z):this.project(x,y+t,z);
  this.poly([P(0,lo),P(w,lo),P(w,hi),P(0,hi)],shade,"#303b3d",1.3);
  this.poly([P(.08,lo+3),P(w-.08,lo+3),P(w-.08,hi-3),P(.08,hi-3)],"#7b9297");
  this.poly([P(.10,lo+4),P(w-.10,lo+4),P(w-.10,lo+12),P(.10,lo+12)],"#d5b77a");
  this.line(P(w/2,lo+1),P(w/2,hi-1),"#333f42",1.8);this.line(P(0,(lo+hi)/2),P(w,(lo+hi)/2),"#475759",1.3)
 }
 prism(b,h,cols,stroke="#374648"){
  const {x,y,w}=b,dd=b.h,p=(a,b,z)=>this.project(a,b,z);
  this.poly([p(x,y+dd,0),p(x+w,y+dd,0),p(x+w,y+dd,h),p(x,y+dd,h)],cols[0],stroke,1.2);
  this.poly([p(x+w,y,0),p(x+w,y+dd,0),p(x+w,y+dd,h),p(x+w,y,h)],cols[1],stroke,1.2);
  this.poly([p(x,y,h),p(x+w,y,h),p(x+w,y+dd,h),p(x,y+dd,h)],cols[2],stroke,1.1);
 }
 drawBuilding(o){
  const p=(x,y,z=0)=>this.project(x,y,z),x=o.x,y=o.y,w=o.w,h=o.h,z=83+o.rank*5;
  if(!this.visible(p(x+w*.5,y+h*.5,z/2),400))return;
  const c=this.ctx;
  this.poly([p(x+.16,y+.1),p(x+w+.65,y+.10),p(x+w+.65,y+h+.65),p(x+.16,y+h+.65)],"#11242655");
  this.prism(o,z,[o.colors[1],o.colors[0],o.colors[2]]);
  for(const k of [9,36,z-12]){
   this.line(p(x,y+h,k),p(x+w,y+h,k),"#d4cbb055",2);
   this.line(p(x+w,y,k),p(x+w,y+h,k),"#122d3450",2);
  }
  for(let f=0;f<2;f++){
   let lo=f?z-39:13,hi=f?z-17:35;
   for(let i=.50;i<w-.65;i+=1.25){
    if(!f&&Math.abs(x+i+.35-o.door.x)<.9)continue;
    this.wallWindow(x+i,y+h,.7,lo,hi,"x");
   }
   for(let i=.48;i<h-.6;i+=1.25)this.wallWindow(x+w,y+i,.7,lo,hi,"y","#263b42");
  }
  // Cornice and a roof with raised brass-edged skylight.
  this.prism({x:x-.13,y:y-.13,w:w+.26,h:h+.26},z+3,[o.colors[1],o.colors[0],o.colors[2]]);
  // The cornice prism above would hide the facade if solid down to ground;
  // redraw face details above, then use a roof-only border.
 }
 building(o){
  // Roof and faces, rather than a full-height cornice box.
  const p=(x,y,z=0)=>this.project(x,y,z),x=o.x,y=o.y,w=o.w,h=o.h,z=86+o.rank*6;
  if(!this.visible(p(x+w*.5,y+h*.5,z/2),410))return;
  this.poly([p(x+.14,y+.12),p(x+w+.56,y+.12),p(x+w+.56,y+h+.58),p(x+.14,y+h+.58)],"#0d23265c");
  this.prism(o,z,[o.colors[1],o.colors[0],o.colors[2]],"#485453");
  for(const k of [7,39,z-10]){
   this.line(p(x,y+h,k),p(x+w,y+h,k),"#dacbad77",2.2);
   this.line(p(x+w,y,k),p(x+w,y+h,k),"#1b343b70",2.2);
  }
  for(let f=0;f<2;f++){
   const lo=f?z-43:14,hi=f?z-17:36;
   for(let i=.45;i<w-.65;i+=1.22){
    if(!f&&Math.abs(x+i+.36-o.door.x)<.9)continue;
    this.wallWindow(x+i,y+h,.73,lo,hi,"x");
   }
   for(let i=.45;i<h-.65;i+=1.22)this.wallWindow(x+w,y+i,.73,lo,hi,"y","#263b42");
  }
  // Roof overhang at constant height, with parapet and ridge.
  const roof=[p(x-.14,y-.14,z+5),p(x+w+.14,y-.14,z+5),p(x+w+.14,y+h+.14,z+5),p(x-.14,y+h+.14,z+5)];
  this.poly(roof,o.colors[2],"#d4c7a67c",1.8);
  this.poly([p(x+.25,y+.25,z+6),p(x+w-.25,y+.25,z+6),p(x+w-.25,y+h-.25,z+6),p(x+.25,y+h-.25,z+6)],"#2e484d","#87978b",1);
  for(let i=.4;i<h;i+=.55)this.line(p(x+.3,y+i,z+6),p(x+w-.3,y+i,z+6),"#8ea09b26",1);
  // Central elevated roof structure; senate and statehouse silhouettes differ.
  if(o.id==="council"||o.id==="state"||o.id==="senate"||o.id==="president"){
   let a=x+w*.5,b=y+h*.5;
   const R={x:a-.74,y:b-.74,w:1.48,h:1.48},top=z+26;
   const low=(xx,yy)=>p(xx,yy,z+6);
   this.poly([low(R.x,R.y+R.h),low(R.x+R.w,R.y+R.h),p(R.x+R.w,R.y+R.h,top),p(R.x,R.y+R.h,top)],"#b2aa96","#596765",1.1);
   this.poly([low(R.x+R.w,R.y),low(R.x+R.w,R.y+R.h),p(R.x+R.w,R.y+R.h,top),p(R.x+R.w,R.y,top)],"#777b74","#596765",1.1);
   const dome=p(a,b,top+5);
   this.ellipse(dome.x,dome.y,31*this.zoom,18*this.zoom,"#62817d","#b5c1a8",1.4);
   this.line({x:dome.x,y:dome.y-24*this.zoom},{x:dome.x,y:dome.y-12*this.zoom},"#c5a369",2);
   this.ellipse(dome.x,dome.y-25*this.zoom,3.8*this.zoom,3.8*this.zoom,"#d6b76f");
  }else{
   for(let k=0;k<2;k++){
    const a=x+1.1+k*(w-2.2),b=y+1.1;
    this.poly([p(a,b,z+9),p(a+.6,b,z+9),p(a+.6,b+.6,z+9),p(a,b+.6,z+9)],"#9b8870","#c4b496",1);
   }
  }
  // Recessed entrance, two short stone stairs, brass sign.
  const dx=o.door.x-.52,front=y+h;
  this.poly([p(dx,front,1),p(dx+1.04,front,1),p(dx+1.04,front,37),p(dx,front,37)],"#203335","#dfc69b",2);
  this.line(p(dx+.52,front,2),p(dx+.52,front,35),"#7d765f",1.4);
  this.poly([p(dx-.22,front,0),p(dx+1.26,front,0),p(dx+1.26,front+.27,0),p(dx-.22,front+.27,0)],"#b5ac98","#6a756d",1);
  this.poly([p(dx-.33,front+.27,0),p(dx+1.37,front+.27,0),p(dx+1.37,front+.48,0),p(dx-.33,front+.48,0)],"#918f80","#626f69",1);
  for(const xx of [dx-.12,dx+1.15]){
   const a=p(xx,front,0),b=p(xx,front,42);
   this.line(a,b,"#c3b99f",5.5*this.zoom);
  }
  const sign=p(o.door.x,front,48);
  this.ellipse(sign.x,sign.y,10*this.zoom,5*this.zoom,"#c4a267","#4f5346",1);
 }
 furniture(b){
  const p=(a,z)=>this.project(a[0],a[1],z),c=this.ctx;
  const h=b.kind==="bookshelf"?75:b.kind==="desk"?30:23;
  this.prism(b,h,["#725444","#4f443c","#92745a"],"#3d3c36");
  if(b.kind==="bookshelf"){
   for(let i=0;i<3;i++){
    const z=9+i*20;this.line(this.project(b.x,b.y+b.h,z),this.project(b.x+b.w,b.y+b.h,z),"#c3a97b",1.5);
    for(let k=.12;k<b.w-.15;k+=.25){
     this.poly([this.project(b.x+k,b.y+b.h,z),this.project(b.x+k+.15,b.y+b.h,z),this.project(b.x+k+.15,b.y+b.h,z+14),this.project(b.x+k,b.y+b.h,z+14)],["#8c6257","#85917c","#b7a16e"][Math.floor(hash(k*10|0,i)*3)]);
    }
   }
  }else{
   for(let k=0;k<3;k++){
    let x=b.x+.32+k*(b.w-.65)/3,y=b.y+.3;
    this.poly([this.project(x,y,h+1),this.project(x+.55,y,h+1),this.project(x+.55,y+.40,h+1),this.project(x,y+.40,h+1)],k===1?"#b28c54":"#e3d1ae","#4d443d",1.3);
   }
   if(b.kind==="desk"){
    let q=this.project(b.x+b.w-1,b.y+.9,h+2);
    this.line(q,{x:q.x,y:q.y-25*this.zoom},"#b49a60",3);
    this.ellipse(q.x,q.y-24*this.zoom,12*this.zoom,5*this.zoom,"#d8b971","#604b36",1.3);
   }
  }
 }
 tree(x,y){
  const p=this.project(x,y),c=this.ctx,s=this.zoom;
  this.ellipse(p.x+5*s,p.y,18*s,9*s,"#172c2d44");
  this.line(p,{x:p.x,y:p.y-30*s},"#6c5540",6*s);
  const grad=c.createRadialGradient(p.x-6*s,p.y-42*s,2,p.x,p.y-34*s,26*s);grad.addColorStop(0,"#8caa76");grad.addColorStop(.65,"#537c62");grad.addColorStop(1,"#315e50");
  this.ellipse(p.x,p.y-36*s,23*s,25*s,grad,"#385c51",1);
  this.ellipse(p.x-7*s,p.y-48*s,12*s,10*s,"#9cb48344");
 }
 lamp(x,y){let p=this.project(x,y),s=this.zoom,c=this.ctx;
  this.ellipse(p.x,p.y,9*s,4*s,"#172a2b66");this.line(p,{x:p.x,y:p.y-48*s},"#3b4846",4*s);
  let g=c.createRadialGradient(p.x,p.y-51*s,1,p.x,p.y-51*s,27*s);g.addColorStop(0,"#f6d699bb");g.addColorStop(1,"#f6d69900");this.ellipse(p.x,p.y-51*s,27*s,27*s,g);
  this.ellipse(p.x,p.y-51*s,5.5*s,8*s,"#f4daa0","#4e594f",1.5);this.line({x:p.x-8*s,y:p.y-60*s},{x:p.x+8*s,y:p.y-60*s},"#53615a",2)
 }
 human(a,isPlayer=false,state){
  const pos=this.project(a.x,a.y),c=this.ctx,s=this.zoom*(isPlayer?1.1:a.dorm?.72:.94);
  if(!this.visible(pos,100))return;
  const sheriff=(isPlayer&&state.rank===1)||(!isPlayer&&a.uniform==="sheriff"), auditor=isPlayer&&state.rank===2;
  const suit=costumeProfiles[Math.min(6,Math.max(0,Number(state.rank)||0))],formal=isPlayer&&state.rank>=2;
  const patrol=isPlayer&&state.rank===1&&state.area==="town"&&state.jail?.started;
  const moving=isPlayer?state.moving:!!a.moving,phase=moving&&!patrol?Math.sin(this.t*13):0;
  const flip=isPlayer?(state.facing||1):(a.facing||1),step=moving?phase*4:0,bob=moving?Math.abs(phase)*2:Math.sin(this.t*2.2+(a.x+a.y))*.6;
  c.save();c.translate(pos.x,pos.y-bob*s);c.scale(s,s);
  this.ellipse(0,2,18,7,"#101f2269");
  if(isPlayer)this.ellipse(0,0,20,10,"#dcba6f1f","#e4c681",1.8);
  if(patrol){
   // Cartoon patrol motorcycle, attached to the moving avatar.
   c.save();c.scale(flip,1);
   this.ellipse(-18,-5,10,10,"#1b2427","#0b1519",2);
   this.ellipse(19,-5,10,10,"#1b2427","#0b1519",2);
   this.ellipse(-18,-5,4.3,4.3,"#aeb8b5","#4b6465",1);
   this.ellipse(19,-5,4.3,4.3,"#aeb8b5","#4b6465",1);
   this.line({x:-18,y:-5},{x:2,y:-17},"#c9bda2",5);
   this.line({x:2,y:-17},{x:19,y:-5},"#829a9b",5);
   this.line({x:19,y:-5},{x:13,y:-25},"#bdc8be",3);
   this.line({x:13,y:-25},{x:22,y:-27},"#4c5c60",3);
   this.poly([{x:-21,y:-20},{x:3,y:-25},{x:14,y:-17},{x:5,y:-10},{x:-19,y:-10}],"#374e52","#bec0ac",1.2);
   this.poly([{x:-20,y:-25},{x:-7,y:-25},{x:-7,y:-12},{x:-20,y:-12}],"#d5bc86","#504d40",1);
   this.ellipse(22,-22,4.2,4.2,"#f3dc94","#536a69",1);
   this.ellipse(-18,-28,4,3.3,"#d4615d","#674b45",1);
   c.restore();c.translate(0,-14);
  }
  // legs and boots. Each foot has its own phase; no sprite sliding in idle.
  this.line({x:-5,y:-19},{x:-8+step,y:-3},sheriff?"#344943":isPlayer?suit.pants:"#263b43",sheriff?7:6);
  this.line({x:6,y:-19},{x:8-step,y:-3},sheriff?"#30433d":isPlayer?suit.pants:"#26343b",sheriff?7:6);
  this.ellipse(-8+step,-2,6,3,"#202a2c");this.ellipse(8-step,-2,6,3,"#202a2c");
  const color=sheriff?"#c6a66f":isPlayer?suit.jacket:(a.color||"#746b59");
  this.poly([{x:-11,y:-44},{x:-15,y:-21},{x:-4,y:-18},{x:3,y:-21},{x:12,y:-18},{x:15,y:-40},{x:7,y:-46}],color,"#263d43",1.2);
  if(sheriff){
   this.poly([{x:-9,y:-44},{x:-2,y:-37},{x:0,y:-42},{x:4,y:-37},{x:9,y:-44}],"#e4c28c","#7d6a4c",.7);
   this.poly([{x:-2,y:-40},{x:2,y:-40},{x:3,y:-27},{x:0,y:-25},{x:-3,y:-27}],"#30483d");
   this.poly([{x:-11,y:-44},{x:-5,y:-44},{x:-5,y:-41},{x:-12,y:-41}],"#394c41");
   this.poly([{x:6,y:-44},{x:12,y:-43},{x:12,y:-40},{x:6,y:-41}],"#394c41");
   // Two chest pockets and a gold sheriff badge, plus a visible duty belt.
   this.poly([{x:-10,y:-33},{x:-4,y:-33},{x:-4,y:-28},{x:-10,y:-28}],"#b79965","#82704e",.6);
   this.poly([{x:5,y:-33},{x:11,y:-33},{x:11,y:-28},{x:5,y:-28}],"#b79965","#82704e",.6);
   const star=[];for(let i=0;i<10;i++){let a=-Math.PI/2+i*Math.PI/5,r=i%2?1.35:3.6;star.push({x:-7+Math.cos(a)*r,y:-37+Math.sin(a)*r})}
   this.poly(star,"#f5d77d","#8b6429",.6);
   this.poly([{x:-14,y:-22},{x:13,y:-22},{x:13,y:-18},{x:-13,y:-18}],"#34463e","#253a34",.7);
   this.poly([{x:-2,y:-22},{x:3,y:-22},{x:3,y:-18},{x:-2,y:-18}],"#ddb36b","#7f653e",.7);
  }else if(formal){
   this.poly([{x:-8,y:-44},{x:0,y:-26},{x:8,y:-44}],suit.shirt,"#53616a",.65);
   this.poly([{x:-2,y:-42},{x:2,y:-42},{x:3,y:-38},{x:1.6,y:-36},{x:3.5,y:-23},{x:0,y:-19},{x:-3.5,y:-23},{x:-1.6,y:-36},{x:-3,y:-38}],suit.tie,"#39404a",.5);
   this.poly([{x:-9,y:-44},{x:-1,y:-27},{x:-11,y:-30},{x:-7,y:-35},{x:-12,y:-39}],suit.lapel,"#263a45",.6);
   this.poly([{x:9,y:-44},{x:1,y:-27},{x:11,y:-30},{x:7,y:-35},{x:12,y:-39}],suit.lapel,"#263a45",.6);
   this.line({x:7,y:-30},{x:12,y:-30},suit.shirt,1.4);
   if(state.rank>=4){this.ellipse(-8,-36,1.9,1.5,state.rank===4?"#c8bc7c":"#dfc7a0","#52555c",.5);}
  }else{
   this.poly([{x:-8,y:-43},{x:0,y:-29},{x:7,y:-43}], "#d3c6aa","#4b5753",.8);
   this.poly([{x:-7,y:-42},{x:-1,y:-26},{x:-10,y:-30}],"#234849");
   this.poly([{x:7,y:-42},{x:0,y:-26},{x:10,y:-30}],"#31575a");
  }
  for(let i=0;i<2;i++)this.ellipse(2,-29+i*5,1.2,1.2,"#d4b975");
  for(const k of [-1,1]){
    const bend=k*step*.8;this.line({x:k*11,y:-41},{x:k*14+bend,y:-24},color,6.2);
    this.ellipse(k*14+bend,-22,3.4,4.2,a.skin||(isPlayer&&state.rank===6?"#d5a078":"#d2a17d"),"#705a4b",.55);
  }
  this.ellipse(0,-52,10,11,a.skin||(isPlayer&&state.rank===6?"#deaa78":"#d4a382"),"#624d42",1);
  this.poly([{x:-10,y:-56},{x:-9,y:-64},{x:1,y:-65},{x:9,y:-60},{x:10,y:-51},{x:5,y:-56},{x:0,y:-59},{x:-8,y:-53}],a.hair||(isPlayer?suit.hair:"#504138"));
  if(isPlayer&&state.rank===6){this.poly([{x:-10,y:-57},{x:-12,y:-62},{x:-8,y:-67},{x:7,y:-66},{x:13,y:-61},{x:6,y:-59},{x:-3,y:-62}],suit.hair,"#8d794d",.6);this.line({x:-8,y:-63},{x:6,y:-64},"#efda9d",1.1);}
  this.ellipse(flip*4,-53,1.5,1.6,"#263439");
  this.line({x:flip*4,y:-48},{x:flip*7,y:-48},"#916752",.8);
  if(sheriff){
   // Broad-brimmed campaign hat, rather than the tiny company top hat.
   this.ellipse(0,-63,16,4.3,"#a99059","#5b513a",1);
   this.poly([{x:-10,y:-65},{x:-7,y:-74},{x:7,y:-74},{x:10,y:-65}],"#bda46c","#695638",1);
   this.line({x:-10,y:-66},{x:10,y:-66},"#3e5042",2.2);
   this.ellipse(0,-70,2.8,2.4,"#e6c66e","#8e6838",.6);
  }else if(auditor){
   this.line({x:-5,y:-53},{x:6,y:-53},"#263438",2.1);
   this.poly([{x:9,y:-36},{x:17,y:-38},{x:18,y:-22},{x:10,y:-20}],"#d3bd8c","#554c3d",1);
   this.line({x:11,y:-32},{x:16,y:-33},"#7b7058",.8);
  }else if(formal){
   if(state.rank===5){this.line({x:-6,y:-53},{x:7,y:-53},"#4d5158",1.7);this.ellipse(-3,-53,3.1,2.6,"#d6e3df66","#414f55",.9);this.ellipse(5,-53,3.1,2.6,"#d6e3df66","#414f55",.9);}
   if(state.rank===3){this.poly([{x:10,y:-22},{x:19,y:-22},{x:20,y:-7},{x:9,y:-7}],state.rank===3?"#8c6d48":"#483d38","#2a3031",1);this.line({x:12,y:-22},{x:12,y:-25},"#c3a374",1.6);this.line({x:17,y:-22},{x:17,y:-25},"#c3a374",1.6);this.line({x:12,y:-25},{x:17,y:-25},"#c3a374",1.6);}
  }else if(!isPlayer&&a.company){
   this.poly([{x:-9,y:-63},{x:-8,y:-73},{x:4,y:-74},{x:7,y:-62}],"#202f34","#a28651",.9);
   this.ellipse(-1,-62,13,2.7,"#233238","#b69a5f",.9);
   this.line({x:-7,y:-65},{x:6,y:-65},"#c6ab69",1.7);
  }
  c.restore();
 }
 marker(t,state,active,lang,near=false){
  const p=this.project(t.x,t.y);if(!this.visible(p,80))return;
  const c=this.ctx,locked=t.type==="door"&&t.rank>state.rank,cur=active===t.id;
  const docket=state.rank===1&&state.jail?.started&&(t.custodyCase||t.suspect||(t.released&&state.jail.imported&&!state.jail.returned));
  const color=docket?"#ff565a":cur?"#e6c47c":locked?"#7f928d":t.type==="exit"?"#9dccc0":"#a9c1b1",s=this.zoom;
  this.ellipse(p.x,p.y,16*s,8*s,docket?"#b72b333b":cur?"#e9c67e22":"#09242d33",color,docket?3.5:cur?2:1);
  if(docket)this.ellipse(p.x,p.y,21*s,11*s,null,"#f14b5566",1.7);
  const m={x:p.x,y:p.y-(cur?39:26)*s+(cur?Math.sin(this.t*3)*3:0)};
  this.poly([{x:m.x,y:m.y-7*s},{x:m.x+7*s,y:m.y},{x:m.x,y:m.y+7*s},{x:m.x-7*s,y:m.y}],color,"#162c31",1.2);
  if(cur||near||t.type==="exit"){
   let label=t.name[lang]+(locked?(lang==="es"?" · cerrado":" · locked"):"");
   c.font=(cur?"bold ":"")+"12px system-ui";let w=c.measureText(label).width+18;
   c.fillStyle="#16282be9";c.strokeStyle=color;c.lineWidth=1;
   const x=m.x-w/2,y=m.y-30;c.beginPath();c.roundRect(x,y,w,20,4);c.fill();c.stroke();c.fillStyle="#f0dfba";c.textAlign="center";c.textBaseline="middle";c.fillText(label,m.x,y+10);
  }
 }
 drawJailCell(bunk,_resident,state){
  const P=(x,y,z=0)=>this.project(x,y,z),{x,y,w,h}=bunk,z=this.zoom;
  if(!this.visible(P(x+w/2,y+h/2,22),110))return;
  const x1=x+w,y1=y+h,steel="#455a60",light="#b5c6ca";
  const deck=(height)=>{
   const bottom=height-4;
   this.poly([P(x,y1,bottom),P(x1,y1,bottom),P(x1,y1,height),P(x,y1,height)],"#687d81",steel,.9);
   this.poly([P(x1,y,bottom),P(x1,y1,bottom),P(x1,y1,height),P(x1,y,height)],"#50676d",steel,.9);
   this.poly([P(x,y,height),P(x1,y,height),P(x1,y1,height),P(x,y1,height)],"#aebdb5",steel,.8);
   this.poly([P(x+.1,y+.08,height+1),P(x1-.1,y+.08,height+1),P(x1-.1,y+.42,height+1),P(x+.1,y+.42,height+1)],"#eee4ce","#82918a",.6);

  };
  this.poly([P(x-.08,y-.05),P(x1+.08,y-.05),P(x1+.08,y1+.12),P(x-.08,y1+.12)],"#172f3547");
  deck(7);
  for(const [a,b] of [[x,y],[x1,y],[x,y1],[x1,y1]])this.line(P(a,b,0),P(a,b,46),steel,Math.max(1.1,2.4*z));
  deck(39);
  // Near-side lower mattress, visible beneath the upper bunk.
  this.line(P(x1,y,9),P(x1,y1,9),"#d4ded5",Math.max(1.4,3.6*z));
  for(const h0 of [42,47]){
   this.line(P(x,y,h0),P(x1,y,h0),light,Math.max(.85,1.8*z));
   this.line(P(x,y1,h0),P(x1,y1,h0),light,Math.max(.85,1.8*z));
  }
  const lx=x1+.035,ly=y1-.48;
  this.line(P(lx,ly,0),P(lx,ly,44),light,Math.max(.85,1.7*z));this.line(P(lx,y1,0),P(lx,y1,44),light,Math.max(.85,1.7*z));
  for(const k of [9,18,27,36,44])this.line(P(lx,ly,k),P(lx,y1,k),light,Math.max(.8,1.4*z));
 }
 render(state,dt,routePoints,active,lang){
  this.t+=dt;const c=this.ctx;
  if(this.area!==state.area)this.resetCamera(state,state.area);
  let a=1-Math.exp(-8*Math.min(dt,.10));if(state.area!=="sheriff"||this.jailOverview===false){this.camera.x+=(state.x-this.camera.x)*a;this.camera.y+=(state.y-this.camera.y)*a;}else{this.camera.x=jailRoom.width/2;this.camera.y=jailRoom.height/2;}
  c.setTransform(this.dpr,0,0,this.dpr,0,0);
  this.drawGround(state);
  if(routePoints.length){
   const pts=[{x:state.x,y:state.y},...routePoints];for(let i=1;i<pts.length;i++){
    const a=this.project(pts[i-1].x,pts[i-1].y),b=this.project(pts[i].x,pts[i].y);
    c.save();c.setLineDash([4,7]);this.line(a,b,"#f5db926d",2.4);c.restore();
   }
   const last=pts[pts.length-1],p=this.project(last.x,last.y);this.ellipse(p.x,p.y,11,6,"#e3be6744","#e6c47d",1.5);
  }
  let objects=[];
  // Cut away any scenery that would cover a person, including the walking player.
  // A character is painted once above the faded obstruction, never lost behind it.
  const people=state.area==="town"?streetPeople(state):[];
  const indoorClerk=state.area==="town"?null:{...targets(state.area,state)[0],color:state.area==="sheriff"&&state.rank>=2?D.successor.color:"#8a735e"};
  const walk=state.jail?.releaseWalk,walker=state.area==="sheriff"&&walk?.area==="sheriff"&&state.jail.released.length?{...D.jail.residents.find(n=>n.id===D.jail.paroleId),x:walk.x,y:walk.y,moving:!walk.done,facing:walk.facing}:null;
  const actors=state.area==="town"?[...people,state]:[indoorClerk,state,...(walker?[walker]:[])];
  const dorm=state.area==="sheriff"?dormPeople(state):[];
  const reveal=new Set();
  function fading(test){
   let covered=false;
   for(const person of actors)if(test(person,person===state)){reveal.add(person);covered=true;}
   return covered;
  }
  if(state.area==="town"){
   for(const o of D.offices)objects.push({z:o.x+o.y+o.w+o.h-.15,kind:"building",data:o,fade:fading((person,isPlayer)=>buildingCoversActor(o,person,isPlayer))});
   for(let y=2;y<25;y+=2)for(let x=4;x<35;x+=2){
    if(!isRoad(x,y)&&hash(x,y,9)>.62&&passable("town",x+.5,y+.5,.48))objects.push({z:x+y+1,kind:"tree",x:x+.5,y:y+.5,fade:fading((person,isPlayer)=>propCoversActor("tree",x+.5,y+.5,x+y+1,person,isPlayer))});
   }
   for(const [x,y] of [[10.2,15.0],[18.7,15.1],[10.2,20.6],[18.7,20.6],[4.1,9.0],[4.1,17.0],[4.1,25.0],[25.4,10.8],[25.4,18.2],[31.0,25.3]])if(passable("town",x,y))objects.push({z:x+y,kind:"lamp",x,y,fade:fading((person,isPlayer)=>propCoversActor("lamp",x,y,x+y,person,isPlayer))});
   for(const n of people)objects.push({z:n.x+n.y,kind:"npc",data:n})
  }else{
   if(state.area==="sheriff"){
    for(const b of jailBunks)objects.push({z:b.x+b.y+b.w+b.h-.15,kind:"cell",data:b,fade:fading((person,isPlayer)=>furnitureCoversActor(b,person,isPlayer))});
   }
   for(const b of (state.area==="sheriff"?jailFurniture.filter(x=>x.kind!=="cell"):roomFurniture))objects.push({z:b.x+b.y+b.w+b.h-.1,kind:"furniture",data:b,fade:fading((person,isPlayer)=>furnitureCoversActor(b,person,isPlayer))});
   objects.push({z:indoorClerk.x+indoorClerk.y,kind:"npc",data:indoorClerk});if(walker)objects.push({z:walker.x+walker.y,kind:"npc",data:walker});
  }
  objects.push({z:state.x+state.y,kind:"player",data:state});
  objects.sort((a,b)=>a.z-b.z);
  for(const o of objects){
   if((o.kind==="npc"||o.kind==="player")&&(state.area==="sheriff"||reveal.has(o.data)))continue;
   if(o.fade){c.save();c.globalAlpha*=.22;}
   switch(o.kind){case "cell":this.drawJailCell(o.data,o.resident,state);break;case "building":this.building(o.data);break;case "tree":this.tree(o.x,o.y);break;case "lamp":this.lamp(o.x,o.y);break;case "furniture":this.furniture(o.data);break;case "player":this.human(o.data,true,state);break;case "npc":this.human(o.data,false,state);break;}
   if(o.fade)c.restore();
  }
  if(state.area==="sheriff"){for(const person of [...dorm,...actors].sort((a,b)=>(a.x+a.y)-(b.x+b.y)))this.human(person,person===state,state);}
  else for(const o of objects)if((o.kind==="npc"||o.kind==="player")&&reveal.has(o.data))this.human(o.data,o.kind==="player",state);
  for(const t of targets(state.area,state)){
   const dist=Math.hypot(t.x-state.x,t.y-state.y);
   this.marker(t,state,active,lang,dist<2.1);
  }
  this.drawMini(state,active)
 }
 drawMini(state,active){
  const c=this.mc,w=this.mini.width,h=this.mini.height,d=D.world;
  c.clearRect(0,0,w,h);c.fillStyle="#526c5d";c.fillRect(0,0,w,h);let sx=w/d.width,sy=h/d.height;
  c.fillStyle="#2c535d";c.fillRect(0,0,3*sx,h);
  for(let y=0;y<d.height;y++)for(let x=3;x<d.width;x++)if(isRoad(x,y)){c.fillStyle="#87938a";c.fillRect(x*sx,y*sy,sx+.2,sy+.2)}
  for(const o of D.offices){c.fillStyle=o.rank>state.rank?"#52615c":o.colors[1];c.fillRect(o.x*sx,o.y*sy,o.w*sx,o.h*sy);c.strokeStyle="#354d4e";c.strokeRect(o.x*sx,o.y*sy,o.w*sx,o.h*sy);
    if(o.id===active){const x=o.door.x*sx,y=o.door.y*sy;c.fillStyle="#f0cd7e";c.beginPath();c.moveTo(x,y-4);c.lineTo(x+4,y);c.lineTo(x,y+4);c.lineTo(x-4,y);c.closePath();c.fill()}
  }
  let p=state.area==="town"?state:D.offices.find(o=>o.id===state.area).door;
  c.beginPath();c.arc(p.x*sx,p.y*sy,3.8,0,Math.PI*2);c.fillStyle="#f8e5c2";c.fill();c.strokeStyle="#152d31";c.lineWidth=1.5;c.stroke();
 }
}
window.GOL_WORLD={staffReplies,floorComplaints,suspectProfile,floorSleepers,updateWander,World,costumeProfiles,dormPeople,jailBayBeds,jailBunkBeds,jailBunks,passable,route,targets,dims,room,nearestCell,buildingCoversActor,furnitureCoversActor,interiorFurniture:area=>area==="sheriff"?jailFurniture:roomFurniture};
})();
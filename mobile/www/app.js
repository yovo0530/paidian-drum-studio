import { registerPlugin } from './capacitor-core.js';
const videoStore=registerPlugin('VideoStore');
const $=id=>document.getElementById(id), canvas=$('stage'),ctx=canvas.getContext('2d');
const project={rows:[]};let tick=0,started=0,playing=false,raf=0,ac=null,base=0,nextClick=0,recording=null;
function settings(){return {title:$('title').value.trim()||'新曲目',bpm:+$('bpm').value||120,prep:+$('prep').value||0,span:+$('span').value||0,volume:+$('volume').value/100,accent:$('accent').checked}}
function message(s){$('message').textContent=s}
function loadImage(src){return new Promise((ok,fail)=>{let im=new Image;im.onload=()=>ok(im);im.onerror=fail;im.src=src})}
function fileData(file){return new Promise((ok,fail)=>{let r=new FileReader;r.onload=()=>ok(r.result);r.onerror=fail;r.readAsDataURL(file)})}
function clamp(v,a,b){return Math.max(a,Math.min(b,v))}
function detectRows(im){
 let c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d',{willReadFrequently:true}).drawImage(im,0,0);
 let a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,h=c.height,w=c.width,mass=[];
 for(let y=0;y<h;y++){let n=0;for(let x=Math.floor(w*.04);x<w*.96;x+=2){let i=(y*w+x)*4;if(a[i]+a[i+1]+a[i+2]<540)n++}mass[y]=n}
 let peaks=[];for(let y=2;y<h-2;y++)if(mass[y]>w*.18&&mass[y]>=mass[y-1]&&mass[y]>mass[y+1])peaks.push(y);
 let groups=[];for(let y of peaks){let g=groups.at(-1);if(!g||y-g.at(-1)>Math.max(14,w*.025))groups.push([y]);else g.push(y)}
 let result=[];for(let g of groups){if(g.length<4)continue;let top=clamp(g[0]-Math.max(24,g.at(-1)-g[0]),0,h-1),bot=clamp(g.at(-1)+Math.max(38,g.at(-1)-g[0]),top+1,h);result.push([top,bot,g])}
 if(!result.length)result=[[0,h,[]]];
 return result.map(([top,bot,g])=>{
  let row=document.createElement('canvas');row.width=w;row.height=bot-top;row.getContext('2d').drawImage(im,0,top,w,bot-top,0,0,w,row.height);
  let ys=g.length?g.slice(0,5).map(y=>y-top):[row.height*.4,row.height*.5,row.height*.6];
  let ink=[];for(let x=0;x<w;x++){let n=0;for(let y=Math.max(0,Math.floor(ys[0]-7));y<=Math.min(row.height-1,Math.ceil(ys.at(-1)+7));y+=2){let i=((top+y)*w+x)*4;if(a[i]+a[i+1]+a[i+2]<520)n++}ink[x]=n}
  let candidates=[];for(let x=Math.floor(w*.07);x<w*.96;x++){if(ink[x]>ys.length*3&&ink[x]>=ink[x-1]&&ink[x]>ink[x+1])candidates.push(x)}
  let bars=[];for(let x of candidates)if(!bars.length||x-bars.at(-1)>Math.max(12,w*.016))bars.push(x);
  if(bars.length<2)bars=[Math.floor(w*.06),Math.floor(w*.96)];
  if(bars[0]>w*.2)bars.unshift(Math.floor(w*.06));
  if(bars.at(-1)<w*.8)bars.push(Math.floor(w*.96));
  let median=bars.length>2?(bars.at(-1)-bars[0])/(bars.length-1):w*.24;
  bars=bars.filter((v,i)=>i===0||i===bars.length-1||v< w*.97-Math.max(8,median*.08));
  return {src:row.toDataURL('image/jpeg',.87),bars,rest:0}
 })
}
function measures(){let m=[];project.rows.forEach((r,row)=>{for(let b=0;b<r.bars.length-1;b++){let count=r.rest&&r.bars.length===2?r.rest:1;for(let k=0;k<count;k++)m.push({row,left:r.bars[b],right:r.bars[b+1],part:k,count})}});return m}
function drawRowEditor(i){
 let r=project.rows[i],host=document.createElement('div');host.className='row';let title=document.createElement('h3');title.textContent=`第 ${i+1} 行`;host.append(title);
 let c=document.createElement('canvas');host.append(c);
 let controls=document.createElement('div');controls.className='buttons';controls.innerHTML='<button data-action="split">分割小节</button><button data-action="remove">删除选中线</button><button data-action="up">上移</button><button data-action="down">下移</button><button data-action="delete">删除行</button><small>连休小节</small><input type="number" min="0" max="99" value="'+r.rest+'">';
 host.append(controls);$('rows').append(host);let selected=-1,im;
 function paint(){if(!im)return;c.width=im.width;c.height=im.height;let g=c.getContext('2d');g.drawImage(im,0,0);for(let k=0;k<r.bars.length;k++){let x=r.bars[k];g.strokeStyle=k===selected?'#ff6a22':'#008b80';g.lineWidth=Math.max(2,c.width/500);g.beginPath();g.moveTo(x,0);g.lineTo(x,c.height);g.stroke();g.fillStyle=g.strokeStyle;g.fillRect(x-9,0,18,Math.min(19,c.height))}}
 loadImage(r.src).then(v=>{im=v;paint()});
 let drag=-1;
 c.onpointerdown=e=>{let x=(e.clientX-c.getBoundingClientRect().left)/c.getBoundingClientRect().width*c.width;let nearest=r.bars.reduce((best,v,k)=>Math.abs(v-x)<Math.abs(r.bars[best]-x)?k:best,0);selected=nearest;drag=nearest;c.setPointerCapture(e.pointerId);paint()};
 c.onpointermove=e=>{if(drag<0)return;let x=(e.clientX-c.getBoundingClientRect().left)/c.getBoundingClientRect().width*c.width;r.bars[drag]=Math.round(clamp(x,drag?r.bars[drag-1]+8:0,drag<r.bars.length-1?r.bars[drag+1]-8:c.width));paint()};
 c.onpointerup=()=>{drag=-1;drawStage()};
 controls.onclick=e=>{let act=e.target.dataset.action;if(!act)return;if(act==='split'){let a=selected<0?0:Math.min(selected,r.bars.length-2);r.bars.splice(a+1,0,Math.round((r.bars[a]+r.bars[a+1])/2))}
 if(act==='remove'&&r.bars.length>2&&selected>=0){r.bars.splice(selected,1);selected=-1}
 if(act==='delete')project.rows.splice(i,1);
 if(act==='up'&&i>0)[project.rows[i-1],project.rows[i]]=[r,project.rows[i-1]];
 if(act==='down'&&i<project.rows.length-1)[project.rows[i+1],project.rows[i]]=[r,project.rows[i+1]];
 refresh()};
 controls.querySelector('input').onchange=e=>{r.rest=clamp(+e.target.value||0,0,99);drawStage()}
}
function refresh(){$('rows').replaceChildren();project.rows.forEach((_,i)=>drawRowEditor(i));drawStage()}
let loaded=[];
async function ensureImages(){if(loaded.length===project.rows.length&&loaded.every((x,i)=>x.src===project.rows[i].src))return;loaded=await Promise.all(project.rows.map(async r=>({src:r.src,im:await loadImage(r.src)})))}
function drawStage(beatPos=0){
 const s=settings(),mm=measures(),g=ctx,W=canvas.width,H=canvas.height;g.fillStyle='#fff';g.fillRect(0,0,W,H);g.fillStyle='#112335';g.fillRect(0,0,W,78);g.fillStyle='#fff';g.font='bold 31px system-ui';g.fillText(s.title,24,49);
 let active=Math.floor(Math.max(0,(beatPos-s.prep*4)/4));active=clamp(active,0,Math.max(0,mm.length-1));
 let row=mm[active]?.row||0,first=Math.max(0,row-2),shift=0;
 if(row>=3){let enter=mm.findIndex(m=>m.row===row);let elapsed=(beatPos-s.prep*4)-enter*4;shift=s.span?clamp(elapsed/s.span,0,1):1;first=Math.max(0,row-3)}
 let top=90,rowH=155;
 for(let n=0;n<Math.min(5,project.rows.length-first);n++){let idx=first+n,im=loaded[idx]?.im;if(!im)continue;let yy=top+n*rowH-shift*rowH;let scale=Math.min((W-36)/im.width,(rowH-14)/im.height);let dw=im.width*scale,dx=(W-dw)/2;g.drawImage(im,dx,yy+5,dw,im.height*scale);g.strokeStyle='#d7e1e5';g.beginPath();g.moveTo(16,yy+rowH);g.lineTo(W-16,yy+rowH);g.stroke();g.fillStyle='#006d63';g.font='bold 19px system-ui';g.fillText(String(idx+1),7,yy+28);
 if(idx===row&&mm[active]){let m=mm[active],within=clamp((beatPos-s.prep*4-active*4)/4,0,1),x=dx+(m.left+(m.right-m.left)*(m.part+within)/m.count)*scale;g.fillStyle='#b7f1e380';g.fillRect(x,yy+2,Math.max(3,(m.right-m.left)/m.count*scale*(1-within)),rowH-6);g.strokeStyle='#ef5c31';g.lineWidth=4;g.beginPath();g.moveTo(x,yy+2);g.lineTo(x,yy+rowH-4);g.stroke()}}
 if(beatPos<s.prep*4){g.fillStyle='#007667';g.font='bold 39px system-ui';g.fillText('预备  '+(Math.floor(beatPos/4)+1)+' / '+s.prep,20,H-28)}
 $('playingTitle').textContent=s.title;$('beat').textContent=beatPos<s.prep*4?'预备':'小节 '+(active+1)+' / '+mm.length;$('clock').textContent=`${Math.floor(beatPos*60/s.bpm/60)}:${String(Math.floor(beatPos*60/s.bpm%60)).padStart(2,'0')}`;
}
function clickAt(time,accent){if(!ac)return;let s=settings(),osc=ac.createOscillator(),gain=ac.createGain();osc.frequency.value=accent&&s.accent?1100:850;gain.gain.setValueAtTime(0,time);gain.gain.linearRampToValueAtTime(s.volume*.2,time+.003);gain.gain.exponentialRampToValueAtTime(.001,time+.07);osc.connect(gain).connect(ac.destination);if(recording)gain.connect(recording.audio);osc.start(time);osc.stop(time+.08)}
function stop(){playing=false;cancelAnimationFrame(raf);if(recording?.rec.state==='recording')recording.rec.stop();$('play').textContent='播放';$('cancel').hidden=true}
function frame(){if(!playing)return;let s=settings(),total=(measures().length+s.prep)*4,beat=(ac.currentTime-base)*s.bpm/60;if(beat>=total){drawStage(total);stop();return}while(nextClick<=beat+.12&&nextClick<total){clickAt(base+nextClick*60/s.bpm,nextClick%4===0);nextClick++}drawStage(beat);if(recording)$('progress').textContent=`导出 ${Math.min(100,Math.round(beat/total*100))}%`;raf=requestAnimationFrame(frame)}
async function play(exporting=false){if(!project.rows.length){message('请先导入谱图');return}stop();await ensureImages();ac??=new AudioContext();await ac.resume();let s=settings();if(s.bpm<30||s.bpm>300){message('速度范围为 30 到 300 BPM');return}if(exporting){
 if(!canvas.captureStream||!window.MediaRecorder){message('当前设备不支持视频录制');return}
 let stream=canvas.captureStream(30),dest=ac.createMediaStreamDestination();stream.addTrack(dest.stream.getAudioTracks()[0]);let mime=['video/mp4','video/webm;codecs=vp9,opus','video/webm;codecs=vp8,opus','video/webm'].find(MediaRecorder.isTypeSupported);
 if(!mime){message('当前设备没有可用的视频编码格式');return}
 let rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:3500000}),chunks=[],native=window.Capacitor?.isNativePlatform?.()?videoStore:null,chain=Promise.resolve(),ext=mime.includes('mp4')?'mp4':'webm',filename=s.title.replace(/[\\/:*?"<>|]/g,'_')+'.'+ext;
 if(native)await native.begin({filename,mime});
 async function storeChunk(blob){let bytes=new Uint8Array(await blob.arrayBuffer());for(let start=0;start<bytes.length;start+=524288){let part=bytes.subarray(start,start+524288),binary='';for(let i=0;i<part.length;i++)binary+=String.fromCharCode(part[i]);await native.append({data:btoa(binary)})}}
 rec.ondataavailable=e=>{if(!e.data.size)return;if(native)chain=chain.then(()=>storeChunk(e.data));else chunks.push(e.data)};
 rec.onerror=e=>{message('录制失败：'+e.error?.message);stop()};
 rec.onstop=async()=>{stream.getTracks().forEach(t=>t.stop());try{if(native){await chain;await native.finish();$('progress').textContent='视频已存入“电影/拍点”'}else{let blob=new Blob(chunks,{type:mime}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);$('progress').textContent='已生成 '+ext.toUpperCase()+' 视频'}}catch(err){message('保存视频失败：'+err.message)}recording=null};
 recording={rec,audio:dest};rec.start(1000);$('cancel').hidden=false;message('正在实时录制，请保持页面打开。') }
 playing=true;base=ac.currentTime+.08;nextClick=0;$('play').textContent='暂停';frame()}
$('files').onchange=async e=>{let fs=[...e.target.files];for(let f of fs){try{let im=await loadImage(await fileData(f));project.rows.push(...detectRows(im));message(`已导入 ${project.rows.length} 行。请检查小节线。`)}catch(err){message('读取 '+f.name+' 失败：'+err.message)}}loaded=[];refresh();e.target.value=''};
$('saveProject').onclick=async()=>{let json=JSON.stringify({settings:settings(),rows:project.rows}),filename=settings().title.replace(/[\\/:*?"<>|]/g,'_')+'.paidian.json';try{if(window.Capacitor?.isNativePlatform?.()){await videoStore.begin({filename,mime:'application/json'});let bytes=new TextEncoder().encode(json);for(let start=0;start<bytes.length;start+=524288){let part=bytes.subarray(start,start+524288),binary='';for(let i=0;i<part.length;i++)binary+=String.fromCharCode(part[i]);await videoStore.append({data:btoa(binary)})}await videoStore.finish();message('工程已存入“下载/拍点”')}else{let blob=new Blob([json],{type:'application/json'}),a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}}catch(err){message('保存工程失败：'+err.message)}};
$('openProject').onchange=async e=>{try{let p=JSON.parse(await e.target.files[0].text());if(!Array.isArray(p.rows))throw Error('工程格式错误');project.rows=p.rows;for(let k of ['title','bpm','prep','span','volume','accent'])if(p.settings?.[k]!==undefined)$(k)[k==='accent'?'checked':'value']=k==='volume'?p.settings[k]*100:p.settings[k];loaded=[];refresh();message('工程已打开')}catch(err){message(err.message)}};
$('play').onclick=()=>playing?stop():play();$('stop').onclick=()=>{stop();drawStage()};$('export').onclick=()=>play(true);$('cancel').onclick=stop;
for(let k of ['title','bpm','prep','span'])$(k).oninput=()=>drawStage();
drawStage();

// node render.cjs film.html framesDir from to [step] [WxH]   frames that exist are skipped
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const [,,html,dir,a,b,step,size]=process.argv;fs.mkdirSync(dir,{recursive:true});const [w,h]=(size||'1920x1080').split('x').map(Number);
const todo=[];for(let i=+a;i<+b;i+=+(step||1)){const f=`${dir}/${String(i).padStart(5,'0')}.jpg`;if(!fs.existsSync(f))todo.push([i,f])}if(!todo.length)return console.log('nothing to do');
const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await br.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>{if(m.type()=='error')console.log(m.text().slice(0,500))});
await p.goto('file://'+require('path').resolve(html)+'?capture=1');await p.waitForFunction(()=>window.ready,{timeout:110000});const t0=Date.now();let n=0;
for(const [i,f] of todo){await p.evaluate(i=>filmFrame(i/30),i);const s=await p.screenshot({type:'jpeg',quality:97,timeout:100000});fs.writeFileSync(f+'.tmp',s);fs.renameSync(f+'.tmp',f);n++}
console.log('done',n,'frames',((Date.now()-t0)/n|0)+' ms each');await br.close()})().catch(e=>{console.log('FAIL',e.message.slice(0,500));process.exit(1)})

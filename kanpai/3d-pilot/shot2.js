const p=require('puppeteer-core');(async()=>{const b=await p.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
for(const a of process.argv.slice(2)){const [s,d]=a.split(':');const pg=await b.newPage();await pg.setViewport({width:1280,height:720});pg.on('pageerror',e=>console.log('ERR',e.message));
await pg.goto(`http://127.0.0.1:8765/scene2.html?s=${s}${d?'&d=1':''}`);await pg.waitForFunction('window.DONE',{timeout:20000});const c=await pg.$('canvas');await c.screenshot({path:`${d?'depth':'grey2'}_${s}.png`});console.log('ok',s)}
await b.close()})();

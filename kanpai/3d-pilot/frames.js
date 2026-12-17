const p=require('puppeteer-core');(async()=>{const b=await p.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const pg=await b.newPage();await pg.setViewport({width:1280,height:720});
for(let f=0;f<125;f++){await pg.goto(`http://127.0.0.1:8765/scene.html?s=izakaya11&f=${f}`);await pg.waitForFunction('window.DONE');const c=await pg.$('canvas');await c.screenshot({path:`fr/${String(f).padStart(3,'0')}.png`});}
await b.close()})();
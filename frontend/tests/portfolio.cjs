// Run from frontend with a locally provisioned browser. No server needed.
const path=require('node:path'),fs=require('node:fs');
const engine=process.env.FOCUS_ENGINE||'chromium';
if(!['chromium','firefox','webkit'].includes(engine))throw Error('Unsupported browser engine');
const browser=require('@playwright/test')[engine];
const url=require('node:url').pathToFileURL(path.resolve(__dirname,'../demo/index.html')).href;
const start=()=>browser.launch(engine==="chromium"?{executablePath:process.env.FOCUS_BROWSER||undefined,headless:true,chromiumSandbox:process.platform==="win32",args:['--disable-background-networking','--no-proxy-server','--disable-sync','--disable-component-update','--host-resolver-rules=MAP * ~NOTFOUND','--disable-features=OptimizationHints,MediaRouter,OptimizationGuideModelDownloading,msEdgeShoppingAssistant,Translate','--no-first-run','--disable-extensions','--disable-domain-reliability','--disable-breakpad','--metrics-recording-only','--disable-pings']}:{headless:true});
(async()=>{let br=await start();try{
let ctx=await br.newContext({offline:true,serviceWorkers:'block'}),p=await ctx.newPage(),errors=[];
p.on('pageerror',e=>{errors.push(e.message);console.error(e.stack?.slice(0,320))});
p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))});
p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
p.setDefaultTimeout(5500);
const check=require('node:assert/strict');
await p.goto(url);
const run = async action => {
 const button = p.locator('[data-action="'+action+'"]').first();
 await button.evaluate(e=>{if(e.disabled) throw Error(e.dataset.action);e.click()});
};

const parity=await p.evaluate(()=>{
 const {local,scenarios}=window.focusRules;
 const cases=scenarios.flat();
 return cases.map(ex=>{
  const result=local(ex.text);
  return ['topic','priority','risk','route','reason'].every(key=>key in result&&ex[key]===result[key])
 });
});
check.equal(parity.length,12);
check.ok(parity.every(Boolean));
check.equal(await p.locator('.skip').count(),1);
await p.keyboard.press('Tab');
check.ok(await p.locator('.skip').evaluate(e=>e===document.activeElement));
await p.keyboard.press('Enter');
check.ok(await p.locator('main').evaluate(e=>e===document.activeElement));
await p.reload();

await run('page:overview');

const go=async id=>{await run('page:tickets');await run('ticket:'+id)}
const submit=async(name)=>{
 if(name==='draft')await p.selectOption('[name=screening]','checked');
 return p.locator('[data-form="'+name+'"] button.primary').click()};
const vote=async (v='approve',checked=true)=>{await p.locator('[name=reason]').fill('Controllato.');if(checked&&await p.locator('[name=verified]').count())await p.locator('[name=verified]').check();await p.locator('[value="'+v+'"]').click()};

const has=async name=>await p.locator('main [data-action="'+name+'"],main [name="'+name+'"]').count()>0;
const confirm=async()=>{await run('send');check.equal(await p.locator('dialog[open]').count(),1);await p.locator('[data-action="confirmSend"]').click()};
const dialogClose=async()=>{await p.keyboard.press('Escape');await p.locator("dialog").waitFor({state:'hidden'})}
if(process.env.FOCUS_CAPTURE==='1'&&engine==='chromium'){
 const folder=path.resolve(__dirname,'../../docs/images/focus')
 fs.mkdirSync(folder,{recursive:true})
 for(const [device,width,height] of [['desktop',1440,960],['mobile',390,844]]){
  await p.setViewportSize({width,height})
  await p.reload()
  const capture=async name=>{
   await p.evaluate(async()=>{await document.fonts.ready;window.scrollTo(0,0)})
   check.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
   await p.screenshot({path:path.join(folder,device+'-'+name+'.png'),fullPage:true,animations:'disabled'})
  }
  await capture('access')
  await run('page:overview');await capture('overview')
  await run('page:tickets');await capture('tickets')
  await run('ticket:1248');await capture('ticket')
  await submit('draft')
  check.equal(await p.locator('[data-form=review]').count(),1)
  await capture('review')
  await run('page:metrics');await capture('analytics')
 }
 await p.reload()
 await p.setViewportSize({width:1280,height:840})
 await run('page:overview')
}
await go(1248);
await p.locator('[data-form="draft"]').evaluate(f=>f.requestSubmit());check.equal(await p.locator('[name=vote]').count(),0);
await p.locator('main [data-action=queue]').click();await p.locator('#queueRows button').first().waitFor();
await p.locator('dialog input').fill('1246');check.equal(await p.locator('dialog .queue-row').count(),1);await dialogClose();check.ok(await p.locator('[data-action=queue]').evaluate(e=>e===document.activeElement));
await run('article:shipping');await dialogClose();
await submit('draft');await vote('approve',false);check.ok(!await has('send'));
await vote();check.ok(await has('send'));await run('send');await dialogClose();await run('edit');
check.ok(!await has('send'));check.ok(await has('reply'));
await p.fill('#reply','Test libero');await submit('draft');check.equal(await p.locator('[value=approve]').count(),0);
await vote('reject',false);check.ok(!await has('send'));await run('restore');await submit('draft');await vote();await confirm();
check.ok(!await has('send'));check.ok(!await has('reply'));
await go(1247);check.ok(!(await has('reply')));await p.fill('[name=reason]','Verifiche manuali');await submit('manual');check.ok(!(await has('send')));
check.ok(await has('resolve'));
check.equal(await p.locator('form[data-form="manual"]').count(),0);
await run('resolve');
check.ok(!(await has('resolve')) && !(await has('send')));
check.match(await p.locator('main h1 + .status').innerText(),/Risolto/);
await run('reset');
await p.keyboard.press('Escape');
check.ok((await p.locator('main').innerText()).includes('Risolto'));

await run('page:settings');await run('role');await go(1244);await submit('draft');check.equal(await p.locator('[name=vote]').count(),0);
await run('page:settings');await run('role');await go(1244);await run('recheck');await submit('draft');await vote('reject');check.ok(!await has('send'));
await run('page:tickets');await run('page:new');await p.fill('[name=subject]','Test <img onerror=alert() >');await p.fill('[name=text]','test@example.invalid');await submit('new');check.ok(await has('subject'));
await p.fill('[name=text]','Quanto costa la spedizione standard?');await submit('new');check.ok(await has('run'));await run('run');check.equal(await p.locator('main img').count(),0);
await run('queue');await p.locator('dialog [data-action="ticket:1246"]').click();check.ok(!await p.locator('dialog').isVisible());check.ok(await has('reply'));
await run('language');check.equal(await p.locator('.request').getAttribute('lang'),'it');
await run('page:tickets');await p.fill('main input[type=search]','!!!');check.equal(await p.locator('.ticket-row').count(),0);
await run('reset');await p.locator('[data-action=resetOk]').click();check.ok(!(await p.locator('main').innerText()).includes('1249'));
await go(1243);await run('run');check.ok(await has('reply'));
await go(1248);await p.selectOption('[name=screening]','refer');await p.locator('[data-form="draft"]').evaluate(f=>f.requestSubmit());check.ok(!await has('reply'));check.ok(!await has('send'));
await run('page:settings');await run('logout');await p.locator('[data-action=logoutOk]').click();
await run('page:overview');await p.setViewportSize({width:320,height:710});
await run('menu');await p.locator('dialog [data-action="page:tickets"]').click();check.ok(await has('page:new'));
await p.reload();
check.ok(await has('page:overview'));
await run('page:overview');await p.setViewportSize({width:1280,height:840});
await go(1248);await submit('draft');await vote();await run('page:settings');await run('role');await go(1248);check.ok(!await has('send'));
await run('page:settings');await run('role');await go(1248);check.ok(await has('send'));await run('edit');
await run('recheck');check.ok(!await has('send'));
await run('page:tickets');await run('page:new');await p.fill('[name=subject]','Case demo');await p.fill('[name=text]','Example local only');await submit('new');
const fresh=await ctx.newPage();await fresh.goto(url);await fresh.locator('[data-action="page:overview"]').click();await fresh.locator('main [data-action="page:tickets"]').click();check.ok(!(await fresh.locator('main').innerText()).includes("Case demo"));await fresh.close();
check.equal(await p.evaluate(()=>localStorage.length+sessionStorage.length),0);
check.ok(await p.evaluate(()=>document.fonts.check('700 18px "Manrope"')&&document.fonts.check('400 15px "DM Sans"')));
check.deepEqual(errors,[]);console.log('PASS',br.version());
const axeSource=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
await p.evaluate(axeSource);
await run('page:overview');
const sizes=[320,360,390,430,768,780,781,1024,1440,1920];
let audits=0,scanned=0,over=[],viol=new Map();
for(let ui of ['it','en']){
 if(ui==='en')await run('language');
 for(let width of sizes){
 await p.setViewportSize({width,height:890});
 for(let a of ['page:overview','page:tickets','page:review','page:kb','page:metrics','page:settings','page:tickets','page:new','page:tickets','ticket:1247','back','ticket:1246','back','ticket:1243','back','ticket:1248','draft']){
 if(a==='draft')await submit('draft');else await run(a);
 if(a.startsWith('ticket:'))check.ok((await p.locator('main').innerText()).includes(a.split(':')[1]));
 if(a.startsWith('page:'))check.ok(await p.locator('main h1').count()===1);
 let measure=await p.evaluate(()=>[document.documentElement.scrollWidth,document.querySelector('main').innerText.match(/undefined|\[object Object\]|NaN/g),document.querySelector('h1')?.innerText]);
 if(measure[0]>width||measure[1])over.push([width,a,measure]);scanned++;
 if([320,780,781,1440].includes(width)&&a!=='back'){
 audits++;const v=await p.evaluate(async()=>(await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']},preload:false})).violations.map(v=>[v.id,v.nodes.slice(0,2).map(n=>n.target)]));
 for(let [k,n] of v){if(!viol.has(k))viol.set(k,[a,n])}
 }
 }
 }
}

check.ok(audits>0);
check.equal(await p.locator('form[data-form=review]').count(),1);
check.deepEqual(over,[]);
check.deepEqual([...viol],[]);
check.deepEqual(errors,[]);
console.log({scanned,audits,engine:br.version()});

await p.reload();
await p.evaluate(axeSource);
await run('page:overview');
await go(1248);
await p.locator('[data-action=queue]').click();
await p.keyboard.press('Escape');
await p.locator('[data-action=queue]').focus();
await p.keyboard.press('Enter');
check.ok(await p.locator('dialog').isVisible());
await p.keyboard.press('Tab');
check.ok(await p.evaluate(()=>document.querySelector('dialog').contains(document.activeElement)));
await p.keyboard.press('Escape');
check.ok(await p.locator('[data-action=queue]').evaluate(e=>e===document.activeElement));
for (const action of ['queue','article:shipping','reset','menu','help','logout']){
 if(action==='menu')await p.setViewportSize({width:320,height:780});
 if(action==='help')await run('page:settings');
 await run(action);
 check.ok(await p.locator('dialog').isVisible());
 const dialog=await p.evaluate(async()=>{
  const modal=document.querySelector('dialog');
  const result=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']},preload:false});
  return [modal.scrollWidth<=modal.clientWidth,result.violations.map(v=>v.id)];
 });
 check.deepEqual(dialog,[true,[]]);
 await p.keyboard.press('Escape');
}
check.deepEqual(errors,[]);
console.log('PASS: routing parity on 12 synthetic samples, six dialogs, keyboard and session controls');

}finally{await br.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
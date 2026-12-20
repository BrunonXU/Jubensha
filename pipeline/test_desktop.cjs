const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),fs=require('fs');
process.chdir(path.resolve(__dirname,'..'));
fs.mkdirSync('output/playwright',{recursive:true});
(async()=>{
const b=await chromium.launch({headless:true,channel:'chrome'});
try{
const ctx=await b.newContext({viewport:{width:1366,height:768}});
const p=await ctx.newPage(),errors=[];
await p.addInitScript(()=>{
  const proto=CanvasRenderingContext2D.prototype,clear=proto.clearRect;
  window.rainDraws=0;
  proto.clearRect=function(...args){
    if(this.canvas.id==='rain')window.rainDraws++;
    return clear.apply(this,args);
  };
});
async function expectDrizzle(running){
  const count=await p.evaluate(async()=>{
    const start=window.rainDraws;
    await new Promise(r=>setTimeout(r,240));
    return window.rainDraws-start;
  });
  assert.equal(count>0,running,'Unexpected cover animation activity');
}
p.on('pageerror',e=>{errors.push(String(e));console.error(e)});
p.on('console',msg=>{if(msg.type()==='error')console.error(msg.text())});
p.setDefaultTimeout(3500);
let url=require('url').pathToFileURL(path.resolve('index.html')).href;
const click=sel=>p.locator('#'+sel).click();
const snap=async(name)=>{await p.waitForTimeout(200);await p.screenshot({path:'output/playwright/'+name+'.jpg',quality:90,fullPage:true});};
const fits=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'horizontal page overflow');
const text=id=>p.locator('#'+id).textContent();
const shot=snap;
const local=fs.existsSync('studio/sound/cue.js');
const picture=local?'rain-silent.mp4':'rain-preview.mp4';
await p.goto(url);
console.log((await p.locator('body').ariaSnapshot()).slice(0,450));
await shot('title');
await expectDrizzle(true);
await p.emulateMedia({reducedMotion:'reduce'});await p.waitForTimeout(100);await expectDrizzle(false);
await p.emulateMedia({reducedMotion:'no-preference'});await expectDrizzle(true);
await click('sounds');await click('sounds');
await click('settings');await shot('music');
assert.equal(await text('mr-track'),local?'JVKE · this is what sadness feels like':'合成雨声 · 远雷');
await click('mr-listen');
await p.waitForFunction(()=>document.querySelector('#mr-current').textContent!=='00:00.0');
await click('mr-listen');assert.equal(await text('mr-listen'),'继续');
await click('mr-listen');assert.equal(await text('mr-listen'),'暂停');
if(local)await click('mr-rain');
assert.match(await text('mr-track'),/雨声/);
await click('mr-listen');await p.waitForTimeout(200);await p.keyboard.press('Escape');
await click('watch');await p.waitForFunction(()=>document.querySelector('video')?.currentTime>.3);
await expectDrizzle(false);
assert(await p.locator('video').evaluate((v,src)=>v.muted&&v.currentSrc.includes(src),picture));
await click('skip');await expectDrizzle(true);await click('settings');
if(local){
await p.locator('#mr-file').setInputFiles(path.resolve('studio/sound/JVKE-127-140.wav'));
await p.waitForFunction(()=>document.querySelector('#mr-track').textContent.includes('127-140'));
assert.match(await text('mr-state'),/3 秒合成雨声/);await click('mr-clear');
await click('mr-song');
}else{
assert(await p.locator('#mr-song').isHidden());
assert.equal(await p.locator('a[href="story.html"]').count(),0);
assert(fs.statSync('film-study/night/hall-preview.mp4').size>10000);
}
await p.keyboard.press('Escape');
await click('begin');await shot('intro');await expectDrizzle(false);await click('enter');await shot('room');await expectDrizzle(false);
console.log((await p.locator('body').ariaSnapshot()).slice(0,750));
await fits();
for(const i of [0,3,1,4,2,5]){
  await click('pin'+i);
  if(i===3)await shot('clue');
  if(i===4){
    await click('tryTimer');await click('checkTime');
    assert.match(await text('timeTip'),/晚 14 分钟/);
    await click('earlier');assert.equal(await text('clockTime'),'23:39');
    await p.keyboard.press('Escape');
  }else await click('closeClue');
}
assert.match(await text('collected'),/6 \/ 6/);
await p.reload();await click('begin');await click('think');
for(const i of [1,0,2]){
if(i===0){
  assert.equal(await text('clockTime'),'23:39');
  await click('c4');await p.keyboard.press('Escape');
  await click('helpTime');assert.match(await text('timeTip'),/往回拨四格/);
  await p.locator('#setTime').press('Home');await click('checkTime');assert.match(await text('timeTip'),/早 26 分钟/);
  for(let n=0;n<6;n++)await p.locator('#setTime').press('PageUp');
  await click('later');await click('later');
  assert.equal(await text('clockTime'),'23:26');await fits();await shot('timer');await click('checkTime');
  await p.reload();await click('begin');assert.match(await text('recheckTime'),/记录吻合/);
  await click('recheckTime');await click('checkTime');assert.match(await text('timeTip'),/正好播出/);await click('checkTime');
}
await click('a'+((i+1)%3));await click('c3');await p.keyboard.press('Escape');
if(i===0)await shot('puzzle');
await click('a'+i);
}
await shot('reveal');await click('skipEnd');await shot('end');
assert(fs.statSync('film/'+picture).size>10000,'Missing video');
{
await click('again');await p.waitForFunction(()=>document.querySelector('video')?.currentTime>.5);await shot('film');
assert(await p.locator('video').evaluate((v,hasLocal)=>v.muted===!hasLocal&&decodeURIComponent(v.currentSrc).includes(hasLocal?'JVKE试剪':'rain-preview.mp4')&&Math.abs(v.duration-16)<.01,local));
await p.waitForFunction(()=>document.querySelector('video')?.currentTime>3.3,undefined,{timeout:6500});
assert.match(await p.locator('.subtitle').textContent(),/码头/);
console.log(await p.locator('video').evaluate(el=>[el.currentTime,el.duration]));
await p.locator('.cinema').waitFor({state:'detached',timeout:20000});await click('cover');await click('watch');await click('skip');await click('begin');
}
await click('reset');await click('sure');await click('enter');
await click('pin4');await click('tryTimer');
assert.equal(await text('clockTime'),'23:40');
await p.keyboard.press('Escape');await click('home');
if(local){
await p.goto(url.replace('index.html','story.html'));await p.screenshot({path:'output/playwright/story.jpg'});
assert(!(await p.locator('#end').isVisible()));await p.locator('#notice button').click();
assert(await p.locator('#end').isVisible());
await p.goto(url+'#music');assert(await p.locator('#mr-song').isVisible());
assert.match(await text('mr-cut'),/00:00.*00:03.*02:07.*02:20/);
}else{
await p.goto('about:blank');await p.goto(url+'#music');
assert(await p.locator('#mr-song').isHidden());
assert.match(await text('mr-track'),/雨声/);
}
console.log('Page size',await p.evaluate(()=>[document.body.scrollWidth,innerWidth]));assert.deepEqual(errors,[]);console.log('PASS desktop')
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

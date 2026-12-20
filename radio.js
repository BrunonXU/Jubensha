'use strict';
const $=selector=>document.querySelector(selector);
const scene=$('#scene'),panel=$('#panel'),inside=$('#inside');
const icon=id=>'<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const btn=(id,label,cls='quiet')=>'<button id="'+id+'" class="'+cls+'">'+label+'</button>';
const on=(id,fn)=>{document.getElementById(id).onclick=fn};
const paragraphs=lines=>lines.map(s=>'<p class="copy">'+s+'</p>').join('');
let closeAction=null, rainy=false, filmStop=null;
function dismiss(){
  if(!panel.open)return;
  panel.close();
  const last=closeAction;closeAction=null;if(last)last();
  inside.innerHTML='';
}
window.modal=(label,title,body,cleanup)=>{
  dismiss();
  closeAction=cleanup;
  inside.innerHTML='<button aria-label="关闭" class="panelclose">'+icon('close')+'</button><div class="kicker">'+label+'</div><h2 id="panelTitle">'+title+'</h2>'+body;
  $('.panelclose').onclick=dismiss;
  panel.showModal();panel.scrollTop=0;
};
panel.oncancel=e=>{e.preventDefault();dismiss()};
panel.onclick=e=>{if(e.target===panel)dismiss()};
on('sounds',()=>{
  rainy=!rainy;
  score.rain(rainy);
  $('#sounds').setAttribute('aria-pressed',rainy);
  $('#rainLabel').textContent='雨声 '+(rainy?'开':'关');
});
on('settings',()=>openMusic());
on('home',()=>cover());

const key='mistRadio-case-1-v2';
const airMinute=40,delayMinutes=14;
let read=new Set(),step=0,started=false,minute=airMinute,verified=false;
try{
  const saved=JSON.parse(localStorage.getItem(key));
  if(saved&&Array.isArray(saved.read)){
    read=new Set(saved.read.filter(n=>Number.isInteger(n)&&n>=0&&n<6));
    step=read.size===6&&[1,2,3].includes(saved.step)?saved.step:0;
    verified=read.has(4)&&saved.verified===true;
    if(Number.isInteger(saved.minute)&&saved.minute>=0&&saved.minute<=airMinute)minute=saved.minute;
    started=true;
  }
}catch{}
function save(){
  try{localStorage.setItem(key,JSON.stringify({read:[...read],step,minute,verified}))}catch{}
}
function screen(view,html){
  dismiss();
  document.body.dataset.view=view;
  syncDrizzle();
  scene.innerHTML=html;
  window.scrollTo(0,0);
  $('#announcer').textContent=scene.querySelector('h1,h2')?.textContent||'';
}
function cover(){
  screen('home','<section class="cover"><div class="eyebrow">单人推理　/　约 5 分钟</div>'+
    '<h1>雨夜停播<span class="seal">雾港</span></h1>'+
    '<p class="hook">电台停播前的最后一夜，<br>你收到了一封迟到十年的有声信。</p>'+
    '<div class="actions">'+btn('begin',(step===3?'回看结局':started?'继续调查':'开始调查')+icon('arrow'),'primary')+
    btn('watch',icon('play')+'观看短片')+'</div></section>'+
    '<footer><span>FM　87.6</span><div class="dial" aria-hidden="true">'+['86','87','87.6','89','90','91','92','93','94'].map((n,i)=>'<span class="'+(i===2?'active':'')+'">'+n+'</span>').join('')+'</div>'+
    (window.filmCue ? '<a href="story.html" target="_blank" rel="noopener">'+icon('book')+'原作复盘</a>'
                    : '<a href="film-study/night/hall-preview.mp4" target="_blank" rel="noopener">'+icon('play')+'长廊小样</a>')+'</footer>');
  on('begin',()=>{if(step===3)ending();else if(step)deduce();else if(started)room();else intro()});
  on('watch',()=>film(false,cover));
}
function intro(){
  screen('paper','<section class="entry"><div class="kicker">1998.09.17　/　雾港　23:40</div><h2>“小满，伞再举高些。”</h2>'+
    paragraphs(['十年前，姐姐林晚坐末班船离开雾港。临走前我们大吵了一架。我举着红伞一路追到码头，没听见她回答。','今晚，雾港电台就要停播。我是来收拾旧物的林小满。收音机里忽然传来姐姐的这句话，接着就是台里的告别曲。','23:30 起，直播间的门一直贴着封条。今晚能进直播间的只有台长邵平、记者贺川和档案员顾遥。<strong>是谁让这句话准时播出的？又是谁让它迟了十年？</strong>'])+
    '<div class="below">'+btn('enter','进入直播间 '+icon('arrow'),'primary')+btn('back','回到封面')+'</div></section>');
  on('enter',()=>{started=true;save();room()});on('back',cover);
}
const clues=[
  ['开盘机',16,45,'磁带边缘的字','机内还有一盘六毫米磁带，白色引带上写着 <strong>1988.09.17　船岸来信　林晚</strong>。转轴停在第 16 秒，起点贴着红色胶带。','前 3 秒是我听见的那句话。后面十三秒，在播出时被告别曲盖住了。磁带本身完好，等查清来历就能从头听。'],
  ['话筒',47,35,'拔掉的插头','记者贺川在拆机清单上写道，“22:50，我拔掉了直播话筒和电话接入线。23:05 起，我和邵台长在码头主持停播晚会，直到 23:45。”','密封的插头仍在纸盒里。混音台只有两个输入亮着灯，分别是<strong>开盘机</strong>和<strong>自动音乐机</strong>。'],
  ['码头',79,29,'没有剪辑的录像','窗外是候船厅。晚会摄影师交来的长镜头里，贺川和邵平从 23:05 到 23:45 一直同框。电子钟就在他们身后。','候船厅的工作人员说，每年九月十七日，末班船都会多留一张回程票。订票人姓林，总是坐靠窗那一排。'],
  ['耳机',33,64,'两条独立的声轨','你分开听了今晚的监听记录。左路的船笛先短后长，右路的告别曲在 23:40:03 准时淡入。','贺川的港史专栏记着，<strong>先短后长</strong>的汽笛在 1991 年就停用了。现在的末班船只鸣一声长笛。'],
  ['值班簿',53,77,'只有一次预约','面板上的机械定时器只能在直播间内手动启动，<strong>固定延迟十四分钟</strong>，不能遥控。计数器仅走过一次，指针停在“已触发”。播出记录显示开盘机于 23:40 启动。','今夜领过钥匙的只有三人。顾遥签领的时段是 23:20 到 23:30。她说自己只进来取了花。“我离开时，门上就贴好封条了。”'],
  ['山茶花信封',82,76,'一张旧撤播单','1988 年 9 月 17 日的撤播单上写着，“船岸来信改播赞助商广告。来信入库，不补播。”编号 0917，<strong>批准人签章为 A–01</strong>。','信封背面附着当年的印章领用表。A–01 只交台长邵平本人保管，B–02 属于记者贺川。档案员顾遥 1996 年才入职。花瓣下还压着两张今晚的船票。']
];
function clue(n){
  const [name,x,y,title,...lines]=clues[n];
  read.add(n);save();
  const pin=$('#pin'+n);
  if(pin){pin.classList.add('read');pin.setAttribute('aria-label',name+'，已查阅');updateRoom()}
  const timerLink=n===4&&!$('#timer')?btn('tryTimer',verified?'查看定时器 · 23:26':'试拨定时器'):'';
  const closeLabel=pin?'收好线索':'返回推理';
  modal('物证 0'+(n+1)+'　/　'+name,title,paragraphs(lines)+'<div class="below">'+btn('closeClue',closeLabel,'primary')+timerLink+(read.size===6&&pin?btn('solve','开始推理 '+icon('arrow')):'')+'</div>');
  // Crop the same desk illustration around the object that was inspected.
  const detail=document.createElement('div');
  detail.className='closeup';
  detail.style.backgroundPosition=[[1,40],[46,39],[100,24],[21,64],[54,84],[100,84]][n].map(v=>v+'%').join(' ');
  inside.prepend(detail);
  if(timerLink)on('tryTimer',openTimer);
  on('closeClue',dismiss);if($('#solve'))on('solve',deduce);
}
function room(){
  screen('inside','<section class="room"><div class="roomhead"><h2>二楼 · 直播间</h2><p>查看六处标记，找出谁在播放来信。</p></div>'+
    '<div class="pins">'+clues.map(([name,x,y],i)=>'<button aria-label="'+name+(read.has(i)?'，已查阅':'')+'" id="pin'+i+'" class="pin '+(read.has(i)?'read':'')+'" style="--x:'+x+'%;--y:'+y+'%"><i aria-hidden="true"></i><span>'+name+'</span></button>').join('')+'</div>'+
    '<div class="roomfoot">'+btn('memo',icon('book')+'案情')+'<span class="counter" id="collected"></span>'+btn('think','开始推理','primary')+'</div></section>');
  clues.forEach((_,i)=>on('pin'+i,()=>clue(i)));
  on('memo',()=>modal('1998.09.17　/　23:40','一封迟到的有声信',paragraphs(['你是林小满。十年前，姐姐林晚坐最后一班船离开。今晚 23:40，封条完好的直播间播出了她留给你的话，三秒后就被告别曲盖住。','调查声音的来源、今晚安排播出的人，以及十年前让节目撤播的人。三名相关者是邵平、贺川和顾遥。'])));
  on('think',()=>step===3?ending():deduce());updateRoom();
}
function updateRoom(){
  $('#collected').textContent='线索　'+read.size+' / 6';
  $('#think').disabled=read.size!==6;
  $('#think').innerHTML=(step===3?'回看结局':read.size===6?'开始推理':'继续搜证')+icon('arrow');
}
const timeAt=value=>'23:'+String(value).padStart(2,'0');
function timerMarkup(){
  return '<p class="timer-note">开盘机在 <strong>23:40</strong> 启动。按下定时器后固定等十四分钟，试着拨回按键的时刻。</p>'+
    '<div id="timer"><div class="clock">'+
    '<button id="earlier" aria-label="减一分钟">−</button><div>按下定时器<output id="clockTime" for="setTime"></output></div><button id="later" aria-label="加一分钟">＋</button></div>'+
    '<div class="ruler"><input type="range" id="setTime" aria-label="定时器按下时刻" min="0" max="40" step="1" value="'+minute+'"></div>'+
    '<div class="marks" aria-hidden="true"><span>00</span><span>10</span><span>20</span><span>30</span><span>40</span></div></div>'+
    '<p id="timeTip" role="status"></p><div class="timer-actions">'+btn('checkTime','核对记录','primary')+btn('helpTime','给点提示')+'</div>';
}
function useTimer(embedded){
  const slider=$('#setTime'),tip=$('#timeTip');
  function tune(){
    minute=Number(slider.value);
    $('#clockTime').textContent=timeAt(minute);
    slider.setAttribute('aria-valuetext',timeAt(minute));
    $('#earlier').disabled=minute===0;
    $('#later').disabled=minute===airMinute;
    tip.textContent='拖动指针，或用 − / ＋ 微调一分钟。';
    save();
  }
  slider.oninput=tune;
  on('earlier',()=>{slider.stepDown();tune()});
  on('later',()=>{slider.stepUp();tune()});
  on('helpTime',()=>{tip.textContent='从 23:40 往回拨十格到 23:30，再往回拨四格。'});
  on('checkTime',()=>{
    const result=minute+delayMinutes;
    if(result!==airMinute){
      tip.textContent='这样会在 '+timeAt(result)+' 播出，比记录'+(result>airMinute?'晚':'早')+' '+Math.abs(result-airMinute)+' 分钟。';
      return;
    }
    verified=true;save();
    if(embedded)deduce();
    else{
      tip.textContent='记录吻合。23:26 按下定时器，十四分钟后正好播出。';
      $('#checkTime').textContent='收好记录';
      on('checkTime',dismiss);
      $('#helpTime').hidden=true;
      [slider,$('#earlier'),$('#later')].forEach(el=>el.disabled=true);
    }
  });
  tune();
}
function openTimer(){
  if(verified)minute=airMinute-delayMinutes;
  modal('值班簿　/　定时器',verified?'回看定时时刻':'什么时候按下的？',timerMarkup());
  useTimer(false);
}
const puzzles=[
  ['声音从哪里来？',['今晚的船岸电话','十年前的开盘带','直播间的现场朗读'],1,'看看话筒的插头，再听听船笛。哪条输入能带来已经停用的声音？'],
  ['谁设置了今晚的播出？',['档案员顾遥','记者贺川','台长邵平'],0,'看看候船厅的长镜头。23:26 出现在镜头里的两个人，都没法按下定时器。'],
  ['十年前，是谁批准撤播？',['记者贺川','档案员顾遥','台长邵平'],2,'查一查山茶花下面的旧单据。撤播单的章是谁在保管？']
];
function deduce(){
  if(step===3)return ending();
  const [title,options,answer,hint]=puzzles[step];
  const needsTime=step===1&&!verified;
  const timing=step===1?btn('recheckTime','<span>记录吻合　23:26 ＋ 14 分钟 ＝ 23:40</span><small>再看定时器</small>','matchTime'):'';
  screen('paper','<section class="case"><div class="kicker">推理　0'+(step+1)+' / 03</div><h2>'+(needsTime?'什么时候按下的？':title)+'</h2>'+
    (needsTime?timerMarkup():timing+options.map((v,i)=>btn('a'+i,'<b>'+('ABC'[i])+'</b>'+v,'choice')).join('')+
    '<div role="status" id="tip">'+(step===1?'这个时间，谁有钥匙，谁还在码头？':'可以随时翻看已收集的线索。')+'</div>')+
    '<div class="cluebar">'+clues.map(([name],i)=>btn('c'+i,name,'')).join('')+'</div>'+btn('return','← 返回直播间')+'</section>');
  on('return',room);clues.forEach((_,i)=>on('c'+i,()=>clue(i)));
  if(needsTime)return useTimer(true);
  if(step===1)on('recheckTime',openTimer);
  options.forEach((_,i)=>on('a'+i,()=>{
    if(i!==answer){$('#tip').textContent=hint;return}
    step++;save();
    if(step===3)reveal();else deduce();
  }));
}
function reveal(){
  screen('paper','<section class="entry"><div class="kicker">23:51　/　档案员的回信</div><h2>剩下的十三秒</h2>'+
    paragraphs(['顾遥终于笑了。“你果然会回来查这盘带子。”','十年前邵平把姐姐的来信换成了广告。今晚 23:26，顾遥在直播间按下十四分钟定时器。她赶在封门前离开，却没能让自动告别曲晚一点响起。','“你姐姐每年都回来。她以为你听过这封信，只是还没原谅她。”','顾遥把磁带倒回红色标记。现在，可以听完了。'])+
    '<div class="below">'+btn('read','播放片尾 · 16 秒 '+icon('play'),'primary')+btn('tune','选择配乐')+btn('skipEnd','直接读信')+'</div></section>');
  on('tune',()=>openMusic());on('read',()=>film(true,ending));on('skipEnd',ending);
}
const words=['小满，伞再举高些。','看见了。码头上就你一把红伞。','等到明年今天，我们还在这里见。','这次换我等你。'];
function ending(){
  screen('paper','<section class="ending"><div class="kicker">23:56　/　最后一班船</div><h2>这一次，我也看见你了。</h2>'+
    paragraphs(['“'+words.join('')+'”','那晚，我带着两张船票跑下石阶。候船厅靠窗那一排，有人已经等了我十年。她手里拿着一只红纸鹤。','我把伞举高。隔着雨，她也朝我举起了手。'])+
    '<div class="below">'+btn('again',icon('play')+'重播片尾','primary')+btn('facts','案情还原')+btn('reset','重新开始')+btn('cover','回到封面')+'</div></section>');
  on('cover',cover);on('again',()=>film(true,ending));on('facts',reveal);
  on('reset',()=>{modal('重新调查','清除本案进度？','<p class="copy">将从电台门前重新开始。已选择的配乐会保留。</p><div class="below">'+btn('sure','重新开始','primary')+btn('cancel','保留进度')+'</div>');on('cancel',dismiss);on('sure',()=>{read.clear();step=0;started=false;verified=false;minute=airMinute;try{localStorage.removeItem(key)}catch{}intro()})});
}
function film(withLetter,after){
  if(filmStop)return;
  const layer=document.createElement('div');
  layer.className='cinema';
  layer.setAttribute('role','dialog');
  layer.setAttribute('aria-label','等雨停');
  layer.setAttribute('aria-modal','true');
  scene.inert=true;
  layer.innerHTML='<video playsinline preload="auto" aria-label="等雨停短片"></video><p class="subtitle"></p><span class="cinInfo"></span><div class="progress"></div>'+btn('skip',withLetter?'跳过':'返回','skip');
  document.body.appendChild(layer);
  const video=layer.querySelector('video'),caption=layer.querySelector('.subtitle'),bar=layer.querySelector('.progress');
  const soundtrack=cue.mode==='song' && window.filmCue;
  video.muted=!soundtrack;
  video.src=soundtrack?soundtrack.src:(window.filmCue?'film/rain-silent.mp4':'film/rain-preview.mp4');
  layer.querySelector('.cinInfo').textContent='等雨停　/　'+cue.name;
  let frame,active=true,playing=false,context;
  const finish=()=>{
    if(!active)return;
    active=false;filmStop=null;
    cancelAnimationFrame(frame);video.pause();score.stop();score.duck(false);
    layer.remove();scene.inert=false;after();
    document.getElementById(withLetter?'again':'watch')?.focus({preventScroll:true});
  };
  filmStop=finish;
  syncDrizzle();
  on('skip',finish);
  $('#skip').focus();
  if(!soundtrack)try{context=score.unlock()}catch{}
  function tick(){
    if(!active)return;
    const t=video.currentTime;
    bar.style.width=Math.min(100,t*6.25)+'%';
    if(withLetter){
      const cuts=[0,3,8,12,16];
      const line=t<3?0:t<8?1:t<12?2:3;
      caption.textContent=words[line];
      caption.style.opacity=Math.max(0,Math.min(1,(t-cuts[line])*3,(cuts[line+1]-t)*3));
    }
    frame=requestAnimationFrame(tick);
  }
  video.onplaying=()=>{
    if(!active||playing)return;
    playing=true;score.duck(true);
    if(context)score.play(cue.offset,16);
    tick();
  };
  video.onended=finish;
  function unavailable(){
    if(!active)return;
    finish();
    modal('短片','暂时无法播放','<p class="copy">请确认试剪文件及 film 文件夹与网页在一起，或点配乐选用纯雨声。</p>');
  }
  video.onerror=unavailable;video.play().catch(unavailable);
}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&filmStop)filmStop()});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&filmStop)filmStop()});
// Draw only while the cover is visible.
const canvas=$('#rain'),g=canvas.getContext('2d'),reduce=matchMedia('(prefers-reduced-motion: reduce)');
let drops=[],raf=null,prev=0;
function syncDrizzle(){
  const active=document.body.dataset.view==='home' && !document.hidden && !reduce.matches && !filmStop;
  if(active && raf===null){
    if(canvas.width!==innerWidth || canvas.height!==innerHeight || !drops.length)size();
    prev=performance.now();
    raf=requestAnimationFrame(drizzle);
  }else if(!active && raf!==null){
    cancelAnimationFrame(raf);
    raf=null;
    g.clearRect(0,0,canvas.width,canvas.height);
  }
}
function size(){
  canvas.width=innerWidth;canvas.height=innerHeight;
  drops=Array.from({length:Math.min(310,Math.round(innerWidth*innerHeight/4400))},()=>({x:Math.random()*innerWidth,y:Math.random()*innerHeight,v:120+Math.random()*210}));
}
function drizzle(now){
  raf=requestAnimationFrame(drizzle);
  if(now-prev<32)return;
  const dt=Math.min((now-prev)/1000,.06);prev=now;
  g.clearRect(0,0,innerWidth,innerHeight);
  g.strokeStyle='#deeef863';g.lineWidth=.72;g.beginPath();
  for(const d of drops){
    d.y+=d.v*dt;d.x-=d.v*dt*.32;
    if(d.y>innerHeight+20){d.y=-20;d.x=Math.random()*innerWidth}
    if(d.x<0)d.x+=innerWidth;
    g.moveTo(d.x,d.y);g.lineTo(d.x-d.v*.013,d.y+d.v*.041);
  }
  g.stroke();
}
addEventListener('resize',()=>{if(raf!==null)size()});
reduce.addEventListener('change',syncDrizzle);
document.addEventListener('visibilitychange',syncDrizzle);
cover();
if(location.hash==='#music')openMusic();

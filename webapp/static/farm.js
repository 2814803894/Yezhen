const presets={
  理想环境:[24,60,10,4,65],高温干旱:[40,22,15,0,78],连续阴雨:[18,95,3,7,35],
  过度浇水:[23,75,9,14,55],长期缺光:[22,60,1,4,65],密闭温室:[33,92,8,4,5]
};
const factors=[['温度',45,'℃'],['空气湿度',100,'%'],['光照',24,' 小时'],['每周浇水',14,' 次'],['通风',100,'%']];
const clamp=(x,min=0,max=100)=>Math.min(max,Math.max(min,x));
let farmClock;
function seed(crop='番茄',challenge=null){
  const hp=challenge===null?100:70;
  return {crop,challenge,env:[...presets.理想环境],day:0,hp,water:60,size:50,spots:challenge===null?0:55,history:[hp],rescue:null,stress:0};
}
let farm=readSave('leaf-farm-v1',seed());
function startFarm(e){
  farm=seed(e.crop,e.healthy?null:e.class_id);
  route('farm');
}
function careIssues([t,h,l,w,a]){
  return [t>30?'高温':t<18?'低温':'',h>80?'湿度偏高':h<40?'空气干燥':'',
    l<6?'缺光':l>14?'光照过长':'',w>6?'浇水偏多':w<3?'浇水偏少':'',a<35?'通风不足':''].filter(Boolean);
}
function advance(f){
  if(!f.hp)return;
  const [temp,humid,light,water,air]=f.env;
  const suitable=careIssues(f.env).length===0;
  // The intervention record is only for the before/after display.
  if(!suitable) f.rescue=null;
  else if(!f.rescue && (f.hp<100||f.spots)) f.rescue={day:f.day,hp:f.hp};
  f.day++;
  const target=suitable?clamp(60+(water-4)*6-(temp-24)+(humid-60)*.2,42,78):60;
  f.water=clamp(Math.round(suitable?f.water+(target-f.water)*.45:
    f.water+(60-f.water)*.23+(water-4)*3-(temp-24)*.45+(humid-60)*.12));
  const strain=Math.max(0,Math.abs(temp-24)-6)+Math.max(0,Math.abs(humid-60)-20)*.3+
    Math.max(0,Math.abs(light-10)-4)*1.6+Math.max(0,35-air)*.3+Math.max(0,3-water,water-6)*2;
  const residual=Math.max(0,Math.abs(f.water-60)-20);
  f.stress=clamp(Math.round(strain*4+residual));
  const loss=Math.min(15,Math.ceil(strain*.85+residual*.4));
  // Shared fictional challenge score, independent of the selected disease.
  if(f.challenge!==null) f.spots=clamp(f.spots+(suitable?-8:Math.min(10,loss)));
  f.hp=clamp(f.hp+(suitable?(residual?3:6):-loss));
  f.size=clamp(f.size+(suitable?2:-1),25);
  f.history.push(f.hp);if(f.history.length>31)f.history.shift();
}
function plant(f){
  const [temp,,light]=f.env;
  const dead=!f.hp, droop=dead?85:Math.max(0,45-f.water)*1.1+(100-f.hp)*.32;
  const wood=f.crop==='苹果',vine=f.crop==='葡萄';
  const angle=dead?23:Math.min(10,droop*.12);
  const scale=.72+f.size*.0015;
  const shape=vine?'M0 0 Q6 -28 30 -24 L27 -40 51 -25 77 -37 74 -16 108 0 74 16 77 37 51 25 27 40 30 24 Q6 28 0 0':wood?'M0 0 Q33 -59 106 0 Q42 54 0 0':'M0 0 Q5 -20 32 -18 L28 -28 56 -20 57 -26 78 -12 79 -17 113 0 80 16 79 11 56 25 56 19 27 28 32 18 Q5 20 0 0';
  const stem=dead?'#775039':wood?'#80502c':'#427239';
  const stemX=y=>-5*Math.sin(y*Math.PI/-150);
  let leaves='',fruit='';
  for(let i=0;i<12;i++){
    const side=i%2?1:-1, y=-44-i*22, x=stemX(y);
    const reach=65-i*3, rise=30+i;
    const sick=f.spots>i*8, fallen=(dead&&i%3!==1)||(f.spots>75&&i<4);
    const tint=dead?'#906339':f.day&&temp>=36?'#bf842d':(f.water>82&&i<6)||(sick&&f.spots>32)?'#bdad37':f.day&&light<5?'#a6c960':['#297548','#438c43','#529939','#317c40'][i%4];
    const len=(1-i*.038)*(dead?.76:1);
    let marks='';
    for(let j=0;sick&&j<Math.ceil((f.spots-i*7)/10);j++){
      marks+='<circle cx="'+(19+j*23%63)+'" cy="'+(j*7%21-10)+'" r="'+(2+f.spots*.053)+'" fill="#754025" stroke="#eac458" stroke-width="1.7"/>';
    }
    leaves+=`<g transform="translate(${x} ${y}) scale(${side} 1) rotate(${droop*.46})">
      <path d="M0 0 Q${reach*.6} -8 ${reach} ${-rise}" stroke="${stem}" stroke-width="5" fill="none"/>
      ${fallen?'':`<g transform="translate(${reach} ${-rise}) rotate(${12-i*4+droop*.7}) scale(${len} ${len*(f.water<35?.58:1)})">
      <path d="${shape}" fill="${tint}" stroke="${temp>=36&&f.day?'#965024':tint}" stroke-width="3"/>
      <path d="M0 0H100 M23 0l20 -15 M41 0l20 14 M60 0l14 -9 M21 0l16 13" fill="none" stroke="#eef5a4" stroke-opacity=".46" stroke-width="2"/>
      ${marks}</g>`}
    </g>`;
  }
  if(f.hp>24)for(const [x,y,k] of [[-41,-113,1],[38,-167,.87],[20,-83,.7]]){
    fruit+=`<g transform="translate(${x} ${y}) scale(${k})"><path d="M0 0 Q-5 -24 ${-x} -33" fill="none" stroke="${stem}" stroke-width="4"/>`;
    if(vine) for(let i=0;i<10;i++)fruit+=`<circle cx="${[0,-10,10,-16,1,18,-8,10,0,0][i]}" cy="${[0,9,9,22,22,22,34,34,46,14][i]}" r="10" fill="url(#berry)"/>`;
    else fruit+=`<path d="${wood?'M0 -15 C37 -30 24 32 0 23 C-23 32 -38 -28 0 -15':'M0 -18 C34 -23 33 24 0 24 C-33 24 -34 -23 0 -18'}" fill="url(#red)"/><path d="M0 -18q-12 -13 -19 -6l12 6 -8 6 14 -3 9 6 -3 -7 14 -3 -14 -2" fill="#386634"/>`;
    fruit+='</g>';
  }
  return `<svg role="img" aria-label="${f.crop}，健康值 ${f.hp}" viewBox="0 0 480 452">
  <defs>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="${light<5?'#677ea1':temp>35?'#ffce8e':'#bfe4de'}"/><stop offset="1" stop-color="#fffbd8"/></linearGradient>
    <linearGradient id="pot"><stop stop-color="#a44d33"/><stop offset=".45" stop-color="#e28a58"/><stop offset="1" stop-color="#bd5839"/></linearGradient>
    <radialGradient id="red" cx=".3" cy=".25" r=".78"><stop stop-color="#ffae71"/><stop offset=".4" stop-color="#fa5735"/><stop offset="1" stop-color="#b72918"/></radialGradient>
    <radialGradient id="berry" cx=".3" cy=".25" r=".75"><stop stop-color="#ab94be"/><stop offset="1" stop-color="#513968"/></radialGradient>
  </defs>
  <path fill="url(#sky)" d="M-480 -240H960V452H-480Z"/>
  <circle cx="392" cy="82" r="50" fill="#fffbe1" opacity=".36"/><circle cx="392" cy="82" r="33" fill="#fffbd0"/>
  <g transform="translate(-240 0) scale(2 1)"><path d="M0 231Q63 180 224 250T480 193V452H0" fill="#a1c69b"/>
  <path d="M0 304Q158 207 302 277T480 230V452H0" fill="#739d74"/>
  </g><path d="M0 0H480M60 0V331M420 0V331M0 160H480" stroke="#fff" stroke-width="8" opacity=".53"/>
  <path d="M-480 324H960V900H-480" fill="#efdbb8"/><path d="M-480 331H960M-480 398H960" stroke="#d8bf99" stroke-width="2"/>
  <ellipse cx="254" cy="410" rx="112" ry="13" fill="#83613c" opacity=".21"/>
  <path d="M162 336L181 407Q239 422 299 407L318 336" fill="url(#pot)"/>
  <rect x="154" y="330" width="172" height="25" rx="7" fill="#e38854"/>
  <ellipse cx="240" cy="332" rx="82" ry="10" fill="#704c30"/>
  <g transform="translate(240 333) rotate(${angle}) scale(${scale} ${scale*(light<5&&f.day?1.08:1)})"><g class="canopy">
  <path d="M0 0 Q-10 -75 0 -150 T0 -300" stroke="${stem}" stroke-width="${wood?13:8}" stroke-linecap="round" fill="none"/>
  ${leaves}${fruit}</g></g></svg>`;
}

function renderFarm(){
  const view=byId('farm-view'), head=node('div','','tools farm-title'), grid=node('div','','farm-grid');
  const controls=node('section','','panel settings'), center=node('section','','stage'), stats=node('section','','panel stats');
  const cases=catalog.filter(e=>e.crop===farm.crop&&!e.healthy);
  head.append(node('h1','我的虚拟农场'),selector(crops.map(c=>[c,c]),farm.crop,c=>{farm=seed(c);route('farm');},'更换作物并重新种植'),
    selector([['','普通养护'],...cases.map(e=>[e.class_id,'挑战 · '+e.name])],farm.challenge??'',v=>{farm=seed(farm.crop,v===''?null:Number(v));route('farm');},'切换模式并重新种植'));
  controls.append(node('h2','养护环境'));
  const presetsBox=node('div','','presets');
  const scene=node('div','','scene'), buttons=node('div','','tools timeline');
  function stop(){
    clearInterval(farmClock);pause.disabled=true;
    if(farm.rescue && farm.hp && farm.hp<100) paint();
  }
  function run(n){
    stop();
    function tick(){
      advance(farm);paint();
      if(!--n||!farm.hp)stop();
    }
    pause.disabled=false;
    farmClock=setInterval(tick,320);tick();
  }
  const pause=action('暂停',stop);
  pause.disabled=true;
  buttons.append(...[1,7,30].map(n=>action('模拟 '+n+' 天',()=>run(n),n===7?'chip solid':'chip')),pause,
    action('重新种植',()=>{farm=seed(farm.crop,farm.challenge);route('farm');}));
  center.append(scene,buttons);
  const sliders=factors.map(([name,max,unit],i)=>{
    const label=node('label'), value=node('b'), input=node('input');
    input.type='range';input.max=max;input.setAttribute('aria-label',name);
    input.oninput=()=>{farm.env[i]=Number(input.value);paint();};
    label.append(name,value,input);controls.append(label);
    return ()=>{input.value=farm.env[i];value.textContent=farm.env[i]+unit;};
  });
  for(const [name,values] of Object.entries({...presets,随机环境:null})){
    const btn=action(name,()=>{
      farm.env=values?[...values]:factors.map(([,max])=>Math.round(Math.random()*max));paint();
    });
    presetsBox.append(btn);
  }
  controls.append(node('h3','环境预设'),presetsBox);
  grid.append(controls,center,stats);
  view.replaceChildren(head,grid,node('p','教学模拟 · 切换植物或模式将重新种植。挑战从受损状态开始，模拟推进后按养护条件更新，斑点仅为示意，天数与分值不代表实际发病周期或预测结果。','fine'));
  function paint(){
    save('leaf-farm-v1',farm);
    sliders.forEach(sync=>sync());
    for(const btn of presetsBox.children)btn.classList.toggle('selected',presets[btn.textContent]?.join()===farm.env.join());
    const f=farm, challenge=f.challenge!==null, entry=challenge?topic(f.challenge):catalog.find(e=>e.crop===f.crop&&e.healthy);
    const state=!f.hp?'已经枯萎':f.rescue!==null&&f.day>f.rescue.day?(f.hp===100&&!f.spots?'恢复良好':'恢复中'):f.spots>65?'严重受损':f.spots>30?'中度受损':f.spots?'出现斑点':f.water<36?'缺水萎蔫':f.water>82?'下叶黄化':f.stress?'环境胁迫':'健康生长';
    scene.innerHTML=plant(f);
    scene.append(node('span','第 '+f.day+' 天 · '+state));
    for(const b of [...buttons.children].slice(0,3))b.disabled=!f.hp;
    stats.replaceChildren(node('h2','植株状态'));
    for(const [name,val] of [['健康值',f.hp],['土壤水分',f.water],['生长值',f.size],['环境压力',f.stress],...(challenge?[['模拟受损度',f.spots]]:[])]){
      const row=node('div','','gauge'), track=node('div'), fill=node('div');
      fill.style.width=val+'%';fill.style.background=name==='土壤水分'?'#518b9d':name==='环境压力'||name==='模拟受损度'?'#c57535':'#448155';
      track.append(fill);row.append(node('b',String(val)),name,track);stats.append(row);
    }
    const chart=node('div','','trend');
    const points=f.history.map((v,i)=>i*220/Math.max(1,f.history.length-1)+','+(45-v*.4)).join(' ');
    chart.innerHTML=`健康趋势 · 近 ${f.history.length-1} 天<svg viewBox="0 0 220 50"><path d="M0 45H220M0 25H220M0 5H220" stroke="#dde6d8"/><polyline fill="none" stroke="#387952" stroke-width="2.5" points="${f.day?points:points+' 220,'+(45-f.hp*.4)}"/></svg>`;
    const issues=careIssues(f.env);
    const damaged=f.hp<100||f.spots>0;
    const note=!f.hp?'这株植物已枯萎，可重新种植。':issues.length?'请调整环境，当前存在'+issues.join('、')+'。':
      damaged?'环境合适，点击「模拟 7 天」观察恢复。':'环境合适，保持当前养护即可。';
    stats.append(chart,node('h3',challenge?'模拟 · '+entry.name:f.crop+'养护建议'),node('p',note));
    if(f.rescue)stats.append(node('p','干预第 '+(f.day-f.rescue.day)+' 天 · 健康值 '+f.rescue.hp+' → '+f.hp,'delta'));
    if(f.hp&&issues.length)stats.append(action('一键挽救 · 模拟 7 天',()=>{
      stop();f.env=[...presets.理想环境];run(7);
    },'chip solid'));
    stats.append(action('查看图鉴与问答 →',()=>route('entry/'+entry.class_id)));
  }
  paint();
}

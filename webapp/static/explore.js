const crops = ['番茄','苹果','葡萄'];
function readSave(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
}
function save(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* session only */ }
}
const learned = new Set(readSave('leaf-study', []));
function action(text, fn, cls='chip') {
  const button = node('button',text,cls);
  button.type='button';
  button.onclick=fn;
  return button;
}
function selector(options, value, change, title) {
  const el = node('select');
  el.setAttribute('aria-label',title);
  for(const [id,name] of options) el.add(new Option(name,id));
  el.value=value;
  el.onchange=()=>change(el.value);
  return el;
}
const entryName = e => e.healthy ? e.crop+' · 健康叶片' : e.name;
const photo = (e,i=0)=>'/api/v1/gallery/'+e.class_id+'/'+i;
const topic = id => catalog.find(e=>e.class_id===Number(id));
function route(path) {
  if(location.hash==='#'+path) showPage();
  else location.hash=path;
}
function renderCatalog(crop='') {
  const query=byId('library-search').value.trim().toLowerCase();
  const matches=catalog.filter(e=>(!crop||e.crop===crop)&&[e.crop,e.label,e.name,e.symptoms].join(' ').toLowerCase().includes(query));
  const list=byId('library-list');
  list.replaceChildren();
  const status=byId('library-status');
  status.replaceChildren();
  if(crop) status.append(action('← 全部植物',()=>route('library')));
  status.append('  '+(matches.length ? (crop||'全部植物')+' · '+matches.length+' 个类别　已浏览 '+learned.size+'/'+catalog.length : '未找到匹配的条目'));
  const grouped=!crop&&!query;
  const groups=[...new Set(matches.map(e=>e.crop))];
  const items=grouped ? groups.sort((a,b)=>(crops.indexOf(b)>=0)-(crops.indexOf(a)>=0)).map(c=>{
    const all=matches.filter(e=>e.crop===c);
    return all.find(e=>e.healthy)||all[0];
  }) : matches;
  for(const e of items) {
    const all=catalog.filter(t=>t.crop===e.crop);
    const card=action('',()=>route(grouped?'crop/'+all[0].class_id:'entry/'+e.class_id),'plant-card');
    const img=node('img');
    img.src=photo(e); img.alt=entryName(e); img.loading='lazy';
    const info=node('span');
    info.append(node('strong',grouped?e.crop:entryName(e)),node('small',grouped?e.label.split('___')[0].split('_')[0]:e.crop+' · '+(learned.has(e.class_id)?'已浏览':'查看样本 →')));
    if(grouped) info.append(node('small',all.filter(x=>!x.healthy).length+' 种病虫害 · 已看 '+all.filter(x=>learned.has(x.class_id)).length+'/'+all.length));
    card.append(img,info); list.append(card);
  }
}
function studyChat(e) {
  const box=node('section','','panel chat-study');
  const log=node('div'); log.setAttribute('aria-live','polite');
  const form=node('form','','tools'), input=node('input'), send=node('button','提问','chip solid');
  input.placeholder='关于'+entryName(e)+'，还想了解什么？'; input.maxLength=300;
  async function submit(question) {
    if(!question||send.disabled) return;
    send.disabled=true; input.value='';
    const reply=node('p','正在查询…');
    log.append(node('strong',question),reply);
    try {
      const result=await request('/api/v1/study/'+e.class_id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})});
      reply.textContent=result.answer;
      reply.title=result.mode==='ai'?'AI · '+result.model:'本地知识库';
    } catch(error) { reply.textContent=error.message; }
    finally { send.disabled=false; }
  }
  form.onsubmit=ev=>{ev.preventDefault();submit(input.value.trim());};
  form.append(input,send);
  const row=node('div','','tools');
  for(const q of e.questions) row.append(action(q,()=>submit(q)));
  box.append(node('h2','图鉴问答 · '+entryName(e)),row,log,form);
  return box;
}
function renderStudy(e) {
  learned.add(e.class_id);save('leaf-study',[...learned]);
  const view=byId('study-view'), bar=node('div','','tools'), cols=node('div','','samples');
  const zoom=node('input'); zoom.type='range'; zoom.min=1; zoom.max=5; zoom.step=.5;zoom.value=1;
  zoom.setAttribute('aria-label','同步放大');
  const level=node('span','同步放大 1×');
  function magnify(x=50,y=50) {
    for(const img of cols.querySelectorAll('.lens img')) {
      img.style.transformOrigin=x+'% '+y+'%';img.style.transform='scale('+zoom.value+')';
    }
    level.textContent='同步放大 '+zoom.value+'×';
  }
  zoom.oninput=()=>magnify();
  function panel(item) {
    const card=node('article','','panel'), lens=node('div','','lens'), image=node('img'), thumbs=node('div','','tools');
    image.src=photo(item);image.alt=entryName(item);lens.append(image);
    lens.onpointermove=ev=>{
      const r=lens.getBoundingClientRect();
      magnify((ev.clientX-r.left)*100/r.width,(ev.clientY-r.top)*100/r.height);
    };
    lens.onclick=()=>{zoom.value=zoom.value==='1'?3:1;magnify();};
    for(let i=0;i<3;i++){
      const t=action('',()=>{image.src=photo(item,i);},'thumb'), img=node('img');
      img.src=photo(item,i); img.alt='样本 '+(i+1); t.append(img); thumbs.append(t);
    }
    const meta=node('div');
    meta.append(node('h2',entryName(item)),knowledgeFields(item));
    if(crops.includes(item.crop)) {
      const active=farm.crop===item.crop && farm.challenge===(item.healthy?null:item.class_id);
      meta.append(active ? action('继续养护',()=>route('farm'),'chip solid') :
        action(item.healthy?'去农场种植':'体验该挑战',()=>startFarm(item),'chip solid'));
    }
    if(item!==e) meta.append(action('进入此条目',()=>route('entry/'+item.class_id)));
    if(item.class_id===0){
      const link=node('a','查看样本 1 的 Grad-CAM 模型关注区域 ↗');
      link.href='/apple-gradcam.png';link.target='_blank';meta.append(link);
    }
    const media=node('div');media.append(lens,thumbs);
    card.append(media,meta);return card;
  }
  const compare=selector([['','选择对比类别'],...catalog.filter(x=>x!==e).sort((a,b)=>(b.crop===e.crop)-(a.crop===e.crop)).map(x=>[x.class_id,entryName(x)])],'',id=>{
    cols.classList.toggle('paired',id!=='');
    cols.replaceChildren(cols.firstChild);
    if(id!=='') cols.append(panel(topic(id)));
    magnify();
  },'并排对比');
  bar.append(action('← '+e.crop+'图鉴',()=>route('crop/'+e.class_id)),action('回到农场',()=>route('farm')),compare,level,zoom);
  cols.append(panel(e));
  view.replaceChildren(bar,cols,studyChat(e));
}
let loadingCatalog;
async function showPage() {
  clearInterval(farmClock);
  const [path,id]=location.hash.slice(1).split('/');
  const page=({crop:'library',entry:'study',farm:'farm',library:'library'})[path]||'diagnosis';
  for(const key of ['diagnosis','farm','library','study']) {
    byId(key+'-view').hidden=key!==page;
    const btn=byId('open-'+key);
    if(btn) {
      const active=key===page||(page==='study'&&key==='library');
      btn.classList.toggle('active',active);
      if(active)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
    }
  }
  window.scrollTo(0,0);
  if(page==='diagnosis') return;
  try {
    catalog=await (loadingCatalog??=request('/api/v1/knowledge'));
  } catch(error) {
    loadingCatalog=null;byId('library-view').hidden=false;byId('library-status').textContent=error.message;return;
  }
  if(page==='farm') renderFarm();
  if(page==='study') renderStudy(topic(id)||catalog[0]);
  if(page==='library'){
    byId('library-search').value='';
    const crop=topic(id)?.crop||'';
    byId('library-search').oninput=()=>renderCatalog(crop);
    renderCatalog(crop);
  }
}
for(const key of ['diagnosis','farm','library']) byId('open-'+key).onclick=()=>route(key);
window.addEventListener('hashchange',showPage);
window.addEventListener('DOMContentLoaded',showPage);

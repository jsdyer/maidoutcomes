"use strict";
(()=>{
const $=id=>document.getElementById(id);
const txt=(id,value)=>$(id).textContent=value;
const num=n=>n==null?'—':n.toLocaleString('en-CA',{maximumFractionDigits:1});
const pct=n=>n==null?'—':n.toFixed(1)+'%';
const diff=n=>n>0?'+'+num(n):num(n);
const date=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-CA',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'});
const month=s=>s.length===4?s:new Date(s+'-01T12:00:00Z').toLocaleDateString('en-CA',{month:'short',year:'numeric',timeZone:'UTC'});
const control=id=>$(id).value;
function node(tag,text,cls){
  const n=document.createElement(tag);
  if(text!=null)n.textContent=text;
  if(cls)n.className=cls;
  return n;
}
function options(id,values,selected,format=v=>v){
  const elem=$(id);
  elem.replaceChildren(...values.map(v=>new Option(format(v),v)));
  if(values.includes(selected))elem.value=selected;
}
function link(url,label){
  const a=node('a',label);
  if(url.startsWith('https://'))a.href=url;
  return a;
}
function chartBar(label,number,share,colour){
  const row=node('div'),line=node('div',null,'line'),track=node('div',null,'track'),bar=node('span',null,'fill');
  line.append(node('span',label),node('strong',number));
  bar.style.width=Math.min(100,Math.max(0,share||0))+'%';
  if(colour)bar.style.background=colour;
  track.setAttribute('aria-hidden','true');
  track.append(bar);
  row.append(line);
  if(share!=null)row.append(track);
  return row;
}
function table(id,labels,rows,selected=-1){
  const t=node('table'),head=t.createTHead().insertRow(),body=t.createTBody();
  for(const x of labels){const h=node('th',x);h.scope='col';head.append(h)}
  rows.forEach((values,i)=>{
    const row=body.insertRow();
    if(i===selected)row.className='selected';
    values.forEach((x,j)=>{
      const td=node(j?'td':'th');
      if(!j)td.scope='row';
      if(x instanceof Node)td.append(x);else td.textContent=x;
      row.append(td);
    });
  });
  $(id).replaceChildren(t);
}
const initial=new URLSearchParams(location.hash.slice(1));
function pick(id,fallback){
  const v=initial.get(id);
  $(id).value=[...$(id).options].some(o=>o.value===v)?v:fallback;
}
$('share').addEventListener('click',async()=>{
  const state=new URLSearchParams();
  document.querySelectorAll('main select[id]').forEach(e=>state.set(e.id,e.value));
  const url=new URL(location.href);url.hash=state;
  try{await navigator.clipboard.writeText(url.href);txt('copied','Link copied.')}
  catch{const a=link(url.href,'Open this view to copy its address');$('copied').replaceChildren(a)}
});
document.addEventListener('change',()=>txt('copied',''));
const {links,regions,tracks,national,conflicts}=DATA;
const names={'Canada':'Canada','N.L.':'Newfoundland and Labrador','P.E.I.':'Prince Edward Island','N.S.':'Nova Scotia','N.B.':'New Brunswick','Que.':'Quebec','Ont.':'Ontario','Man.':'Manitoba','Sask.':'Saskatchewan','Alta.':'Alberta','B.C.':'British Columbia','Yuk.':'Yukon','N.W.T.':'Northwest Territories','Nvt.':'Nunavut'};
const outcomes={provided:'Received MAID',other_death:'Died of another cause',ineligible:'Assessed as ineligible',withdrawn:'Withdrew the request'};
const years=Object.keys(regions).sort();
const areas=Array.from(new Set(Object.values(regions).flatMap(r=>Object.keys(r))));
const title=k=>names[k]??k;
const format=v=>v===undefined?'—':v===null?'X':num(v);
function draw(){
  const y=control('period'),area=control('region'),ca=area==='Canada',counts=regions[y][area]||{};
  const total=counts.resolved_requests;
  const scale=ca?total:Math.max(1,...Object.keys(outcomes).map(k=>counts[k]||0));
  const result=$('result');
  result.replaceChildren(node('span',title(area)+' · '+y+' report','kicker'));
  if(ca){
    result.append(node('strong',num(total),'big'),node('p','requests resolved in Canada'));
    txt('scope','The four outcomes add up to this report’s national total.');
  }else{
    result.append(node('strong',format(counts.provided),'big'),node('p',counts.provided===null?'Health Canada withheld the number of provisions.':counts.provided===undefined?'The table has no figure for provisions.':'people received MAID'));
    txt('scope',area==='Nvt.' && y==='2025'?'The 2025 report states that no one received MAID in Nunavut. It does not list Nunavut in Table C.1.':'X means withheld for confidentiality. A dash indicates no published figure. Suppressed counts are left as published.');
  }
  $('breakdown').replaceChildren(...Object.entries(outcomes).map(([k,name])=>{
    const n=counts[k],ratio=n==null?null:100*n/scale;
    return chartBar(name,format(n),ratio);
  }));
  txt('scale',ca?'Each bar runs from zero to the national request total.':'Bars use the largest published count for this selection. No regional total is inferred.');
  $('report').href=links[y];txt('report','Health Canada · '+y+' report');
  txt('checked',(ca?'Table 2.1a':'Table C.1')+' · Checked '+date(DATA.checked));
  drawRegions();
}
function drawRegions(){
  const key=control('outcome'),list=areas.filter(k=>k!=='Canada');
  table('regional',['Province or territory',...years],list.map(a=>[title(a),...years.map(y=>format(regions[y][a]?.[key]))]),list.indexOf(control('region')));
}
function revisions(){
  const when=control('event'),record=national[when],editions=Object.keys(record).sort();
  const first=editions[0],last=editions.at(-1),delta=record[last]-record[first];
  let summary=when+' · ';
  if(first===last)summary+='Only the '+first+' report in this archive supplies a count for this year.';
  else summary+='The '+first+' report gives '+num(record[first])+' provisions. The '+last+' report gives '+num(record[last])+(delta===0?', the same figure.':', a difference of '+diff(delta)+'.');
  txt('change',summary);
  const rows=editions.map((ed,i)=>{
    const label=link(links[ed],ed+' report ↗');
    return [label,num(record[ed]),i?diff(record[ed]-record[editions[i-1]]):'—'];
  });
  table('revisions',['Source','Provisions in '+when,'Change from prior row'],rows);
  const extras=Object.entries(conflicts[when]||{}).map(([ed,chart])=>(
    'Within the '+ed+' report, the text for Chart 3.1 gives '+num(chart)+' for '+when+', while the Canada column of Table 3.1 gives '+num(record[ed])+'. The comparison above uses Table 3.1 for consistency with the other early reports. Both figures are preserved. The reason for this difference is unconfirmed.'
  ));
  txt('conflict',extras.join(' '));
}
function nationalTable(){
  const year=control('edition'),values=tracks[year];
  table('tracks',['Year','Track 1','Track 2','Total'],Object.entries(values).map(([y,r])=>[y,num(r.track_1),num(r.track_2),num(national[y][year])]));
  $('series-link').href=links[year];txt('series-link',year+' report · section 2.2');
}
options('period',[...years].reverse(),years.at(-1));pick('period',years.at(-1));
options('region',areas,'Canada',title);pick('region','Canada');
options('outcome',Object.keys(outcomes),'provided',k=>outcomes[k]);pick('outcome','provided');
options('event',Object.keys(national).sort().reverse(),'2024');pick('event','2024');
options('edition',Object.keys(tracks).sort().reverse(),years.at(-1));pick('edition',years.at(-1));
$('period').onchange=$('region').onchange=draw;
$('event').onchange=revisions;$('outcome').onchange=drawRegions;$('edition').onchange=nationalTable;
$('example').onclick=()=>{$('event').value='2020';revisions();$('event').focus()};
$('sourceList').replaceChildren(...Object.entries(links).map(([year,url])=>link(url,year)));
$('csv').href='https://raw.githubusercontent.com/jsdyer/maidoutcomes/main/editions/'+DATA.edition+'/counts.csv';
draw();revisions();nationalTable();
})();

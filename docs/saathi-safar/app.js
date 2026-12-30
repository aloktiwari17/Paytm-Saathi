const $=s=>document.querySelector(s)
const L=SaathiLedger, rec=L.recorded
const state={lang:0, hidden:false, saved:L.initial(), plan:L.initial(), period:7, pick:29, claim:'draft', doc:false, ticket:'', filter:'all'}
const routes=['home','loans','claims','safety','cases']
const route=()=>routes.includes(location.hash.slice(1))?location.hash.slice(1):'home'
const t=(key,...args)=>phrases[key].split('|')[state.lang].replace(/\{(\d+)\}/g,(_,i)=>args[Number(i)])
const script=()=>state.lang===1||state.lang===2
const number=n=>String(n).replace(/[0-9]/g,d=>script()?'०१२३४५६७८९'[d]:d)
const cash=n=>state.hidden?'••••':(n<0?'−':'')+'₹'+number(Math.abs(n).toLocaleString('en-IN'))
const day=(d,m=12)=>number(d)+' '+t(m===12?'dec':'nov')
const weekday=d=>t('weekdays').split(',')[(d+1)%7] // 24 Dec 2026 is Thursday
const workCount=n=>t(n===1?'oneWorkday':'workCount',number(n))
const diff=()=>!L.same(state.plan,state.saved)
const describe=n=>state.hidden?t('hidden'):n===0?t('even'):t(n<0?'gap':'left',cash(Math.abs(n)))
const icon=(name,w=22)=>'<svg class="icon" width="'+w+'" height="'+w+'" aria-hidden="true"><use href="#'+name+'"/></svg>'
const spot=(index,size=64)=>'<span aria-hidden="true" class="spot spot'+index+'" style="--size:'+size+'px"></span>'
const btn=(id,label,cls='',attrs='')=>'<button type="button" class="'+cls+'" data-do="'+id+'" '+attrs+'>'+label+'</button>'
const solo=(id,name,label)=>btn(id,icon(name),'solo','aria-label="'+label+'" title="'+label+'"')
const primary=(id,label)=>btn(id,label+'<i>'+icon('arrow',21)+'</i>','primary')
const textBtn=(id,label,name='arrow')=>btn(id,label+icon(name,18),'text-btn')
const eye=()=>solo('mask',state.hidden?'hide':'see',t(state.hidden?'show':'hide'))
const line=(label,val,cls='')=>'<div class="line '+cls+'"><span>'+label+'</span><strong>'+val+'</strong></div>'
const note=s=>'<p class="note">'+s+'</p>'
const record=(id,pic,title,sub,badge='')=>btn(id,spot(pic,58)+'<span class="record-copy"><strong>'+title+'</strong><small>'+sub+'</small></span>'+badge+icon('go',19),'record')
const pulse=msg=>{$('#announce').textContent=msg}
function shell(){
  document.documentElement.lang=['en','hi','mr','en-IN'][state.lang]
  document.title='Saathi · '+t(route())
  $('#mast').innerHTML=`<div class="wrap masthead"><a href="#home" class="brand" aria-label="Saathi"><img src="art/ride.svg" alt=""><svg viewBox="0 0 140 52" aria-hidden="true"><use href="#brand" width="140" height="52"/></svg></a>
    <nav aria-label="Saathi">${routes.map(k=>`<a href="#${k}" ${route()===k?'aria-current="page"':''}>${icon(k,23)}<span>${t(k)}</span></a>`).join('')}</nav>
    <div class="tools">${solo('language','lang',t('language'))}${btn('ask',icon('wave',19)+t('ask'),'ask')}${btn('profile',spot(7,43),'profile','aria-label="'+t('profile')+'"')}</div></div>`
  $('#foot').innerHTML='<div class="wrap">'+'<img width=28 alt="" src="art/ride.svg">'+t('demo')+'</div>'
}
function heroStats(){
  const {after,before}=L.sum(state.plan)
  return `<div class="sum-label">${t('before')}${diff()?' <span class="proof">'+t('draft')+'</span>':''}</div>
  <div class="sum-number"><strong>${cash(before)}</strong>${eye()}</div>
  <div class="sum-copy">${state.hidden?t('hidden'):`<b class="${after<0?'short':'ahead'}">${describe(after)}</b><span> · </span>${t('need',cash(rec.emi))}`}</div>
  ${textBtn('maths',t('why'),'go')}`
}
function weekStrip(){
  const p=state.plan,s=L.sum(p)
  return `<div class="week-copy"><div class="tiny">${t('dec')} ${number('25 – 30')}</div><h2>${t('week')}</h2><p>${t('tap')}</p></div>
    <div class="stops">${p.days.map((val,i)=>`<button class="stop ${val?'work':'off'}" data-do="day:${i}" aria-pressed="${val}" aria-label="${weekday(i+25)} ${day(i+25)}, ${t(val?'work':'off')}"><span class="day">${weekday(i+25)} <b>${number(i+25)}</b></span><span class="ill">${spot(val?0:1,56)}</span><span class="kind">${t(val?'work':'off')}</span></button>`).join('')}
     <button class="stop flag" data-do="maths" aria-label="${t('due',day(30))}"><span class="day">${weekday(30)} <b>${number(30)}</b></span><span class="ill">${spot(2,56)}</span><span class="kind">${t('emi')}</span></button></div>
    <div class="week-end"><div><strong>${workCount(s.days)}</strong><small>${state.hidden?t('hidden'):t('perDay',cash(s.daily))}</small></div>
    <div class="actions">${diff()?solo('reset','undo',t('undo')):''}${primary(diff()?'review':'edit',t(diff()?'review':'edit'))}</div></div>`
}
function week(){return '<section class="wrap week" id="week">'+weekStrip()+'</section>'}
function home(){
  return `<section class="wrap cover"><div class="artwork" aria-hidden="true"></div><div class="copy">
    <h1>${t('greet')}</h1><div class="date-stamp">${t('due',day(30))}</div>
    <div id="status">${heroStats()}</div></div></section>
    ${week()}
    <div class="wrap lower"><section id="chart">${chart()}</section><section class="desk"><div class="row"><h2>${t('upcoming')}</h2>${textBtn('cases',t('allCases'))}</div>
    ${caseLinks(true)}</section></div>`
}
function chart(){
  const {rows,earn,cost,net}=L.totals(state.period), chosen=L.history[state.pick]
  const first=30-state.period
  const bars=rows.map(({day:d,earn:e,cost:c,month:m},i)=>{
    const index=first+i
    return `<button class="bar" data-do="pick:${index}" aria-pressed="${index===state.pick}" aria-label="${day(d,m)}, ${t('earns')} ${cash(e)}, ${t('spent')} ${cash(c)}"><span><i style="--h:${e/13}%"></i><i style="--h:${c/13}%"></i></span><b>${number(d)}</b></button>`
  }).join('')
  return `<div class="row"><h2>${t('cashflow')}</h2><div class="period">${[7,14,30].map(n=>btn('period:'+n,number(n),'','aria-pressed="'+(n===state.period)+'" aria-label="'+t('period',number(n))+'"')).join('')}</div></div>
    ${state.hidden?btn('mask',icon('hide')+t('show'),'veil'):`<div class="totals"><div><small>${t('earns')}</small>${cash(earn)}</div><div><small>${t('spent')}</small>${cash(cost)}</div><div><small>${t('total')}</small>${cash(net)}</div></div>
    <div class="plot p${state.period}" aria-label="${t('period',number(state.period))}" role="group">${bars}</div>
    <div class="detail"><span><b>${day(chosen.day,chosen.month)}</b> &nbsp; ${cash(chosen.earn)} − ${cash(chosen.cost)} = <b>${cash(chosen.net)}</b></span>${textBtn('table',t('ledger'),'go')}</div>`}`
}
function render(){
  shell()
  $('#main').innerHTML=route()==='home'?home():pages[route()]()
  revealPickedDay()
}
function revealPickedDay(){
  const plot=$('.plot')
  if(!plot||plot.scrollWidth<=plot.clientWidth)return
  const picked=plot.querySelector('[aria-pressed="true"]')
  if(!picked)return
  const dayBox=picked.getBoundingClientRect(),box=plot.getBoundingClientRect()
  if(dayBox.right>box.right)plot.scrollLeft+=dayBox.right-box.right
  else if(dayBox.left<box.left)plot.scrollLeft-=box.left-dayBox.left
}
function updatePlan(i){
  $('#week').innerHTML=weekStrip()
  $('#status').innerHTML=heroStats()
  const s=L.sum(state.plan)
  if(i!==undefined){
    const el=$('[data-do="day:'+i+'"]')
    el.focus({preventScroll:true})
    el.classList.add('pressed')
  }
  pulse(workCount(s.days)+' · '+describe(s.after))
}
const sheet=$('#sheet')
function show(title,html,pic,cls=''){
  sheet.className=cls
  sheet.innerHTML=`<div class="sheet-head"><h2 id="sheet-title" tabindex="-1">${title}</h2>${solo('close','cross',t('close'))}</div><div class="sheet-inner">${pic===undefined?'':spot(pic,96)}${html}</div>`
  if(!sheet.open)sheet.showModal()
  sheet.scrollTop=0
  $('#sheet-title').focus({preventScroll:true})
}
function requireFigures(next){
  if(!state.hidden)return next()
  show(t('hidden'),note(t('reveal'))+primary('unmask',t('show')),7)
  afterReveal=next
}
let afterReveal,working
function breakdown(plan,compare=false){
  const s=L.sum(plan),delta=s.after-L.sum(state.saved).after
  return `<div class="slip">
    ${line(t('recorded',day(rec.asOf)),cash(rec.available))}
    ${line(t('income')+' · '+workCount(s.days),'+ '+cash(s.income))}
    ${line(t('costs'),'− '+cash(s.costs))}
    ${line(t('other'),'− '+cash(plan.other))}
    ${line(t('before'),cash(s.before),'rule')}
    ${line(t('due',day(rec.due)),'− '+cash(rec.emi))}
    ${line(t('after'),describe(s.after),s.after<0?'result short':'result ahead')}
    ${compare&&delta?line(t('compared'),(delta>0?'+ ':'− ')+cash(Math.abs(delta))):''}
  </div>`
}
function maths(){
  show(t('breakdown'),breakdown(state.plan,true)+note(t('fixed'))+'<div class="actions">'+textBtn('edit',t('edit'),'pencil')+primary(diff()?'review':'home',t(diff()?'review':'compare'))+'</div>')
}
function editDays(){
  return working.days.map((on,i)=>btn('editDay:'+i,weekday(i+25)+' '+day(i+25)+'<strong>'+t(on?'work':'off')+'</strong>','option','aria-pressed="'+on+'"')).join('')
}
function edit(plan){
  working=L.clone(plan)
  const fields=L.fields.map((k,i)=>`<div class="field"><label for="${k}">${t(k)}</label><div class="money"><span>₹</span><input id="${k}" name="${k}" inputmode="numeric" required value="${number(plan[k])}" maxlength="8" autocomplete="off" aria-describedby="e${i}"></div><small id="e${i}"></small></div>`).join('')
  show(t('editPlan'),`<div class="inset">${line(t('recorded',day(24)),cash(rec.available))}
    <details><summary class="line"><span id="days-count">${workCount(L.sum(plan).days)}</span><strong class="text-btn">${t('change')} ${icon('pencil',18)}</strong></summary>
    <div id="edit-days">${editDays()}</div></details></div>
    <form id="numbers" novalidate>${fields}${note(t('hint'))}
    <output id="preview" aria-live="polite"></output><div class="actions">${btn('close',t('cancel'))}<button type="submit" class="primary">${t('review')}<i>${icon('arrow')}</i></button></div></form>`)
  $('#numbers').oninput=readInputs
  $('#numbers').onsubmit=e=>{e.preventDefault();if(readInputs())review(working);else $('[aria-invalid="true"]').focus()}
  readInputs()
}
function readInputs(){
  const copy=L.clone(working)
  L.fields.forEach((k,i)=>{
    const el=$('#'+k)
    const s=el.value.trim().replace(/[०-९]/g,d=>String(d.charCodeAt(0)-2406))
    const valid=/^\d+$/.test(s) && Number(s)<=L.max[i]
    copy[k]=valid?Number(s):NaN
    el.setAttribute('aria-invalid',String(!valid))
    $('#e'+i).textContent=valid?'':t('invalid',number(L.max[i]))
  })
  if(!L.valid(copy)){$('#preview').textContent='';return false}
  working=copy
  const s=L.sum(copy)
  $('#preview').innerHTML=line(t('before'),cash(s.before))+line(t('after'),describe(s.after))
  return true
}
function review(plan){
  working=L.clone(plan)
  show(t('review'),breakdown(working,true)+note(t('noPay'))+'<div class="actions">'+textBtn('reedit',t('edit'),'pencil')+primary('save',t('save'))+'</div>')
}
function table(){
  const {rows}=L.totals(state.period)
  show(t('ledger'),`<table><caption>${t('period',number(state.period))}</caption><thead><tr>${['date','earns','spent','total'].map(k=>'<th>'+t(k)+'</th>').join('')}</tr></thead><tbody>${rows.reverse().map(r=>'<tr><th>'+day(r.day,r.month)+'</th><td>'+cash(r.earn)+'</td><td>'+cash(r.cost)+'</td><td>'+cash(r.net)+'</td></tr>').join('')}</tbody></table>`)
}

function claimState(){
  return t(state.claim==='received'?'received':state.doc?'ready':'draftClaim')
}
function caseLinks(compact=false){
  const f=compact?'all':state.filter
  const result=[]
  if(['all','claims'].includes(f))result.push(record('claims',4,t('claim'),claimState()))
  if(['all','loans'].includes(f))result.push(record('savedPlan',3,t('savedPlan'),t('due',day(30))+' · '+describe(L.sum(state.saved).after)))
  if(['all','support'].includes(f)&&state.ticket)result.push(record('support',8,t('support'),t(state.ticket)))
  return result.join('')||note(t('empty'))+textBtn('safety',t('safety'))
}
function cardTitle(title,pic,subtitle){
  return `<div class="page-title">${spot(pic,135)}<div><time class="page-date" datetime="2026-12-24">${number(t('todayDate'))}</time><h1>${title}</h1><p>${subtitle}</p></div></div>`
}
function page(title,pic,sub,a,b){
  return '<section class="wrap subpage">'+cardTitle(title,pic,sub)+'<div class="split"><section>'+a+'</section><section>'+b+'</section></div></section>'
}
function evidence(readonly=false){
  return line(t('photo'),icon('tick',16)+' '+t('attached'))+line(t('bill'),state.doc?icon('tick',16)+' '+t('attached'):t('missing'),'')+
    (readonly?'':state.doc?textBtn('removeDoc',t('remove')+' · '+t('bill'),'cross'):primary('attach',t('addBill')))
}
const pages={
  loans(){
    return page(t('plan'),3,t('due',day(30))+' '+(diff()?' · '+t('draft'):''),
     '<div class="row"><h2>'+t('breakdown')+'</h2>'+eye()+'</div>'+
       (state.hidden?note(t('hidden')):breakdown(state.plan,true)+note(t('fixed'))+'<div class="actions">'+textBtn('edit',t('edit'),'pencil')+primary(diff()?'review':'home',t(diff()?'review':'editWeek'))+'</div>'),
     '<h2>'+t('ask')+'</h2>'+record('dayOff',1,t('dayOff'),t('askDay'))+record('home',0,t('week'),workCount(L.sum(state.plan).days))+record('savedPlan',3,t('savedPlan'),t('due',day(30))))
  },
  claims(){
    const done=state.claim==='received'
    return page(t('claim'),4,claimState(),
      '<h2>'+t(done?'sent':'documents')+'</h2>'+note(t(done?'notApproved':'claimInfo'))+evidence(done)+
      (state.doc&&!done?primary('checkClaim',t('checkClaim')):'')+note(t('claimDemo')),
      '<h2>'+t('history')+'</h2><ol class="trail"><li>'+day(22)+' · '+t('created')+'</li><li>'+day(23)+' · '+t('photo')+' · '+t('attached')+'</li>'+
      (state.doc?'<li>'+day(24)+' · '+t('bill')+' · '+t('attached')+'</li>':'')+
      (done?'<li>'+day(24)+' · '+t('received')+'</li>':'')+'</ol>'+textBtn('cases',t('allCases')))
  },
  safety(){
    return page(t('safety'),5,t('helpline')+' · 1930',
      '<h2 class="short">'+t('emergency')+'</h2><div class="contact">1930</div><strong>cybercrime.gov.in</strong>'+note(t('contacts')),
      '<h2>'+t('check')+'</h2><blockquote>'+t('sampleMessage')+'</blockquote>'+primary('signs',t('signs'))+record('support',8,t('support'),state.ticket?t(state.ticket):t('sample')))
  },
  cases(){
    return '<section class="wrap subpage cases">'+cardTitle(t('cases'),7,t('demo'))+
      '<div class="filter">'+['all','loans','claims','support'].map(k=>btn('filter:'+k,t(k),'','aria-pressed="'+(state.filter===k)+'"')).join('')+'</div><div id="records">'+caseLinks()+'</div></section>'
  }
}
function ask(){
  show(t('ask'),note(t('prompts'))+[['maths','askHow'],['dayOff','askDay'],['claims','askClaim'],['signs','askCheck']].map(([id,k])=>btn(id,t(k)+icon('arrow',20),'option')).join(''),6,'radio')
}
function support(){
  const current=state.ticket
  const [task,label]=!current?['filed','make']:current==='filed'?['proposed','resolve']:current==='proposed'?['closed','accept']:['filed','reopen']
  show(t('support'),(current?'<h3>'+t(current)+'</h3>':'')+
    note(t('localTicket'))+'<blockquote>'+t('sampleMessage')+'</blockquote>'+
    (current==='proposed'?note(t('response')):'')+primary('ticket:'+task,t(label))+textBtn('cases',t('cases')),8)
}
function refreshPage(){
  if(sheet.open)sheet.close()
  render()
}
function go(dest){
  if(sheet.open)sheet.close()
  if(dest==='cases')state.filter='all'
  if(route()===dest){render();window.scrollTo(0,0)}
  else location.hash=dest
}
const actions={
  close:()=>sheet.close(),
  language:()=>show(t('language'),languages.map((lang,i)=>btn('lang:'+i,lang+(i===state.lang?icon('tick'):''),'option','lang="'+['en','hi','mr','en-IN'][i]+'" aria-pressed="'+(i===state.lang)+'"')).join('')+btn('profile',t('profile')+icon('go'),'option small-profile')),
  lang:i=>{state.lang=Number(i);refreshPage()},
  profile:()=>show(t('rider'),note(t('previewOnly'))+btn('language',t('language')+' · '+languages[state.lang]+icon('go'),'option')+btn('mask',t(state.hidden?'show':'hide')+icon(state.hidden?'see':'hide'),'option'),7),
  mask:()=>{
    const wasChart=!!document.activeElement.closest('#chart')
    state.hidden=!state.hidden;refreshPage()
    const target=wasChart?$('#chart .bar[aria-pressed="true"]'):$('main [data-do="mask"]')
    ;(target||$('.profile')).focus({preventScroll:true})
    pulse(t(state.hidden?'hidden':'show'))
  },
  unmask:()=>{state.hidden=false;render();afterReveal()},
  day:i=>{state.plan.days[i]=!state.plan.days[i];updatePlan(i)},
  reset:()=>{state.plan=L.clone(state.saved);updatePlan();$('#week .primary').focus({preventScroll:true})},
  maths:()=>requireFigures(maths),
  edit:()=>requireFigures(()=>edit(state.plan)),
  editDay:i=>{
    working.days[i]=!working.days[i]
    $('#days-count').textContent=workCount(working.days.filter(Boolean).length)
    $('#edit-days').innerHTML=editDays()
    $('#edit-days [data-do="editDay:'+i+'"]').focus({preventScroll:true})
    readInputs()
  },
  review:()=>requireFigures(()=>review(state.plan)),
  reedit:()=>edit(working),
  save:()=>{
    state.saved=L.clone(working)
    state.plan=L.clone(working)
    render()
    show(t('saved'),note(t('savedNote'))+line(t('after'),describe(L.sum(working).after))+primary('close',t('ok')),3)
  },
  savedPlan:()=>requireFigures(()=>show(t('savedPlan'),breakdown(state.saved)+note(t('fixed'))+primary('home',t('compare')))),
  period:v=>{state.period=Number(v);state.pick=29;$('#chart').innerHTML=chart();revealPickedDay();$('#chart [data-do="period:'+v+'"]').focus({preventScroll:true});pulse(t('period',number(v))+' · '+t('total')+' '+cash(L.totals(state.period).net))},
  pick:i=>{
    const left=$('.plot').scrollLeft
    state.pick=Number(i)
    $('#chart').innerHTML=chart()
    $('.plot').scrollLeft=left
    revealPickedDay()
    $('#chart [data-do="pick:'+i+'"]').focus({preventScroll:true})
    pulse($('.detail span').textContent)
  },
  table:()=>requireFigures(table),
  ask,
  dayOff:()=>requireFigures(()=>{
    const test=L.clone(state.plan),pos=test.days.lastIndexOf(true)
    if(pos>=0)test.days[pos]=false
    const s=L.sum(test)
    show(t('askDay'),note(pos<0?t('zeroDays'):t('oneOff',cash(s.before)))+line(t('after'),describe(s.after))+note(t('noChange'))+primary('home',t('compare')),1)
  }),
  attach:()=>{state.doc=true;render();$('[data-do="checkClaim"]').focus();pulse(t('ready'))},
  removeDoc:()=>show(t('remove')+' · '+t('bill'),note(t('claimDemo'))+btn('close',t('cancel'))+primary('detach',t('remove'))),
  detach:()=>{state.doc=false;refreshPage();$('[data-do="attach"]').focus()},
  checkClaim:()=>show(t('checkClaim'),evidence(true)+note(t('claimDemo'))+primary('sendClaim',t('sendClaim'))+btn('close',t('back'))),
  sendClaim:()=>{state.claim='received';render();show(t('sent'),note(t('notApproved'))+primary('cases',t('cases')),4)},
  signs:()=>show(t('signs'),'<blockquote>'+t('sampleMessage')+'</blockquote>'+note(t('reason'))+primary('support',t('support'))+textBtn('safety',t('emergency')),8),
  support,
  ticket:id=>{state.ticket=id;render();support()},
  filter:k=>{state.filter=k;$('#records').innerHTML=caseLinks();document.querySelectorAll('.filter button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.do==='filter:'+k)));pulse($('#records').textContent)}
}
document.addEventListener('click',e=>{
  const button=e.target.closest('[data-do]')
  if(!button)return
  const [action,arg]=button.dataset.do.split(':')
  if(routes.includes(action))go(action)
  else actions[action](arg)
})
document.addEventListener('keydown',e=>{
  if(!e.target.closest('.bar')||!['ArrowRight','ArrowLeft','Home','End'].includes(e.key))return
  e.preventDefault()
  const start=30-state.period
  const n=e.key==='Home'?start:e.key==='End'?29:state.pick+(e.key==='ArrowRight'?1:-1)
  actions.pick(Math.max(start,Math.min(n,29)))
})
sheet.addEventListener('click',e=>{
  if(e.target!==sheet)return
  const b=sheet.getBoundingClientRect()
  if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)sheet.close()
})
sheet.addEventListener('close',()=>{if(document.activeElement===document.body)$('#main').focus({preventScroll:true})})
window.addEventListener('hashchange',()=>{refreshPage();window.scrollTo(0,0);$('#main').focus({preventScroll:true})})
render()



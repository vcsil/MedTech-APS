'use strict';
let people=[],selected=null;
const get=id=>people.find(p=>p.id===id);
function showLogin(){$('loginBox').classList.remove('hidden');$('doctor').classList.add('hidden');$('logout').classList.add('hidden')}
async function refresh(){try{people=await api('/cases')}catch(e){if(e.status===401)return showLogin();throw e}$('loginBox').classList.add('hidden');$('doctor').classList.remove('hidden');$('logout').classList.remove('hidden');if(!get(selected))selected=null;render()}
async function act(id,action,text='',extra={}){try{const x=await api('/cases/'+id+'/action','POST',{action,text,...extra});const i=people.findIndex(q=>q.id===x.id);if(i>=0)people[i]=x;render();return true}catch(e){if(e.status===401)showLogin();notify(e.message);return false}}
function render(){
$('counts').innerHTML=[['Alerta',3],['Revisão',2],['Acompanhamento',1],['Novas',0]].map(([l,n])=>`<span><b>${people.filter(q=>q.priority.level===n).length}</b> ${l}</span>`).join('');
$('queue').innerHTML=[...people].sort((a,b)=>b.priority.level-a.priority.level||b.updated-a.updated).map(q=>{const ts=(q.tele||{}).status||'nenhuma';return `<button class="${selected===q.id?'selected':''}" data-id="${q.id}"><div class="row"><b>${esc(q.name)}</b><span class="pill l${q.priority.level}">${esc(q.priority.label)}</span></div><small>${esc(q.priority.reason)}</small><small>${ts!=='nenhuma'?'Teleconsulta (simulada): '+esc(teleLabels[ts])+' · ':''}${q.owner==='human'?'Em revisão humana':'Assistente'} · ${esc(when(q.updated))}</small></button>`}).join('');
document.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{selected=b.dataset.id;$('plan').value=get(selected).plan;render()});
const q=get(selected);$('detail').classList.toggle('hidden',!q);if(!q)return;
$('dtitle').textContent=q.name;$('rules').innerHTML=rulesHTML(q.priority.rules);
const cl=q.clinical||{};$('clinicalBox').classList.toggle('hidden',!cl.active);$('clinicalStatus').textContent=cl.active?`${cl.answered}/${cl.total} domínios registrados · ${cl.status}`:'';$('clinicalFields').innerHTML=(cl.fields||[]).map(f=>`<div class="fact"><b>${esc(f.label)}</b><div class="val">${esc(f.values.join('; ')||f.status)}</div><small>${esc(f.source)}</small></div>`).join('');
$('summary').innerHTML=`<div class="fact"><b>Resumo para o profissional</b><div class="val">${esc(q.priority.reason)}</div><small>Consentimento: ${q.consent?'registrado em '+esc(when(q.consent.at)):'não registrado'}</small></div>${factsHTML(q,true)}<div class="fact"><b>Agendamento</b><br>${esc(q.booking||'Não solicitado')}</div><div class="fact"><b>Plano pós-consulta</b><br>${esc(q.plan||'Não registrado')}</div><div class="fact"><b>Seguimento</b><br>${q.readings.map(r=>`${r.s}/${r.d} mmHg · ${esc(when(r.at))}`).join('<br>')||'Sem novas medidas'}</div>`;
const r=q.referral,t=q.tele||{status:'nenhuma'},s=t.status;
$('referralPro').innerHTML=r?`<div class="fact"><b>Sugestão do sistema: ${esc(r.label)}</b><small>${esc(r.why)} A decisão é do profissional.</small></div>`:'<p class="muted">Triagem sem informações suficientes.</p>';
$('teleStatus').innerHTML=`<b>Estado: ${esc(teleLabels[s]||s)}</b>${t.reason?`<small>Motivo do paciente: ${esc(t.reason)}</small>`:''}${t.when?`<small>Horário: ${esc(t.when)}</small>`:''}${t.notes?`<small>Observação: ${esc(t.notes)}</small>`:''}`;
$('teleRoom').innerHTML=t.room&&['agendada','em_andamento'].includes(s)?`Link fictício: <code>${esc(fakeLink(t.room))}</code> · <a href="/sala/${esc(t.room)}" target="_blank" rel="noopener">Abrir sala simulada</a>`:'';
$('teleSchedule').disabled=!['nenhuma','solicitada','cancelada','presencial'].includes(s);$('teleStart').disabled=s!=='agendada';$('teleEnd').disabled=s!=='em_andamento';$('teleCancel').disabled=!['solicitada','agendada'].includes(s);$('teleInPerson').disabled=['em_andamento'].includes(s);
$('take').disabled=q.owner==='human';$('release').disabled=q.owner!=='human';$('humanText').disabled=q.owner!=='human';$('human').querySelector('button').disabled=q.owner!=='human';$('closeAlert').classList.toggle('hidden',!q.alert||q.owner!=='human');
$('transcript').innerHTML=q.messages.map(m=>`<p><b>${esc(({user:'Paciente',assistant:'Assistente',record:'Registro',human:'Equipe',alert:'Alerta'})[m.role]||m.role)}:</b> ${esc(m.text)}</p>`).join('');
const d=q.decision||{};$('audit').innerHTML=`<div class="fact"><b>Decision 1 (experimental)</b><br>${esc(d.status==='ok'?'Intenção: '+d.intent+' · confiança '+Math.round(d.confidence*100)+'% (não é risco clínico)':d.status==='error'?'Falha: '+d.error:'Não executado')}<br><small>Modo: ${esc(q.mode)}</small></div><div class="fact"><b>Correções anteriores (${q.changes.length})</b><br>${q.changes.map(f=>esc(f.value)+'<br>').join('')||'Nenhuma'}</div>`+q.events.slice(-40).reverse().map(e=>`<div class="fact"><b>${esc(e.type)}</b><small>${esc(when(e.at))} · ${esc(e.detail)}</small></div>`).join('');
}
$('login').onsubmit=async e=>{e.preventDefault();try{await api('/pro/login','POST',{code:$('code').value});$('code').value='';await refresh()}catch(x){notify(x.message)}};
$('logout').onclick=async()=>{await api('/pro/logout','POST',{});people=[];selected=null;showLogin()};
$('seed').onclick=async()=>{try{for(const [seed,name] of [['hipertensao','Caso A · acompanhamento'],['corrimento','Caso B · relato de sintoma'],['medicacao','Caso C · reposição'],['alerta','Caso D · alerta']])await api('/cases','POST',{seed,name});await refresh();notify('Exemplos adicionados à fila.')}catch(e){notify(e.message)}};
$('reset').onclick=async()=>{if(!confirm('Apagar permanentemente todas as conversas sintéticas?'))return;try{await api('/cases','DELETE');selected=null;await refresh()}catch(e){notify(e.message)}};
$('take').onclick=()=>act(selected,'take');$('release').onclick=()=>act(selected,'release');
$('human').onsubmit=async e=>{e.preventDefault();if(await act(selected,'human',$('humanText').value))$('humanText').value=''};
$('closeAlert').onsubmit=async e=>{e.preventDefault();if(await act(selected,'close_alert',$('alertReason').value))$('alertReason').value=''};
$('planForm').onsubmit=async e=>{e.preventDefault();if(await act(selected,'plan',$('plan').value))notify('Plano fictício registrado.')};
$('teleSchedule').onclick=()=>act(selected,'tele_schedule',$('teleWhen').value);$('teleStart').onclick=()=>act(selected,'tele_start');$('teleEnd').onclick=()=>act(selected,'tele_end',$('teleWhen').value);$('teleCancel').onclick=()=>act(selected,'tele_cancel');$('teleInPerson').onclick=()=>act(selected,'refer_inperson',$('teleWhen').value);
setInterval(()=>{if(!$('doctor').classList.contains('hidden'))api('/cases').then(x=>{people=x;render()}).catch(()=>{})},5000);
refresh().catch(e=>notify(e.message));

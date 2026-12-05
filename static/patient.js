'use strict';
let p=null,view='home',pending=false,configuration={};
window.onGo=id=>{view=id;render()};
async function loadCase(){const id=sessionStorage.getItem('medtech_case');if(id){try{p=await api('/cases/'+id)}catch{p=null}}if(!p){p=await api('/cases','POST',{name:'Paciente demo '+Math.floor(100+Math.random()*900)});sessionStorage.setItem('medtech_case',p.id)}render()}
function update(x){p=x;render()}
function teleHTML(){const t=p.tele||{status:'nenhuma'},r=p.referral;let h=`<div class="fact"><b>Teleconsulta <span class="pill sim">SIMULAÇÃO</span></b><div class="val">${esc(teleLabels[t.status]||t.status)}</div>`;
if(t.status==='solicitada')h+='<small>Solicitação enviada. Aguardando o profissional de saúde revisar e agendar.</small>';
if(['agendada','em_andamento'].includes(t.status))h+=`<small>${t.when?'Horário combinado: '+esc(t.when)+'<br>':''}Link fictício da sala: <code>${esc(fakeLink(t.room))}</code><br>Esta é uma sala simulada, sem vídeo real.</small><a class="btn primary" href="/sala/${esc(t.room)}">Entrar na sala simulada</a>`;
if(t.status==='concluida')h+=`<small>Teleconsulta simulada concluída.${t.notes?' Observação da equipe: '+esc(t.notes):''} Veja o plano em “Saúde”.</small>`;
if(t.status==='presencial')h+=`<small>A equipe recomendou atendimento presencial.${t.notes?' '+esc(t.notes):''}</small>`;
if(t.status==='cancelada')h+='<small>Teleconsulta cancelada. Você pode solicitar novamente.</small>';
h+='</div>';
if(['nenhuma','cancelada','presencial'].includes(t.status)&&p.consent)h+=`<form id="teleForm" class="panel"><label>Motivo da teleconsulta (opcional)<input id="teleReason" maxlength="140"></label><button>${r&&r.modality==='presencial'?'Solicitar teleconsulta mesmo assim (simulada)':'Solicitar teleconsulta (simulada)'}</button></form>`;
return h}
function render(){if(!p)return;const pr=p.priority,r=p.referral;
$('connection').textContent=!configuration.configured?'Modo local · sem LLM':p.mode==='llm'?'IA conectada':p.mode==='fallback'?'API falhou · modo local':'IA configurada';
$('consentBox').classList.toggle('hidden',!!p.consent);$('chatBox').classList.toggle('hidden',!p.consent);
$('chatStatus').textContent=p.paused?'Conversa pausada':p.owner==='human'?'Equipe assumiu a simulação':'Conversa aberta';$('alertBanner').classList.toggle('hidden',!p.alert);$('pause').textContent=p.paused?'Retomar':'Pausar';
$('messages').innerHTML=p.messages.map(m=>`<div class="bubble ${esc(m.role)}">${m.role==='human'?'<span class="who">Equipe profissional</span>':''}${m.role==='user'?esc(m.text):fmt(m.text)}</div>`).join('')+((pending||p.busy)&&p.owner==='assistant'&&!p.paused?'<div class="bubble" role="status">Organizando informações…</div>':'');if(view==='chat')$('messages').scrollTop=$('messages').scrollHeight;
$('send').disabled=p.paused||pending||!!p.busy;$('input').disabled=p.paused;$('toggleSuggestions').textContent=$('suggest').checked?'Ocultar exemplos':'Mostrar exemplos';
$('suggestions').innerHTML=$('suggest').checked&&!p.paused&&p.owner==='assistant'?(p.suggestions||[]).map(s=>`<button type="button" data-suggestion="${esc(s)}">${esc(s)}</button>`).join(''):'';document.querySelectorAll('[data-suggestion]').forEach(b=>b.onclick=()=>{$('input').value=b.dataset.suggestion;$('input').focus();resize()});
$('structuredBox').classList.toggle('hidden',!p.pending_question||!$('suggest').checked||p.alert||p.paused||p.owner!=='assistant');$('structuredLabel').textContent='Assunto: '+(labels[p.pending_question]||'Solicitação de atendimento')+'. Você pode responder livremente também.';$('structuredOptions').innerHTML=(p.suggestions||[]).map(s=>`<button type="button" data-structured="${esc(s)}">${esc(s)}</button>`).join('');document.querySelectorAll('[data-structured]').forEach(b=>b.onclick=()=>{$('input').value=b.dataset.structured;resize();$('form').requestSubmit()});$('structuredSkip').onclick=()=>{$('input').value='Prefiro não responder';$('form').requestSubmit()};
$('referralChip').classList.toggle('hidden',!r);if(r)$('referralChipText').textContent='Encaminhamento sugerido: '+r.label;
$('profile').innerHTML=factsHTML(p);$('patientPlan').textContent=p.plan||'Nenhum plano registrado.';$('bookingStatus').textContent=p.booking?'Solicitação registrada: '+p.booking:'';
$('readings').innerHTML=p.readings.length?p.readings.map(x=>`<div class="fact"><b>${x.s}/${x.d} mmHg</b><small>${esc(when(x.at))} · ${esc(x.note||'Sem observação')}</small></div>`).join(''):'Nenhuma medida de seguimento.';
$('referral').innerHTML=r?`<div class="fact"><b>${esc(r.label)}</b><div class="val">${esc(r.why)}</div><small>Sugestão por regras explicáveis, não é diagnóstico. A decisão final é de um profissional de saúde.</small></div><details><summary>Por que esta sugestão?</summary>${rulesHTML(r.rules)}</details>`:'<p class="muted">A triagem ainda não reuniu informações suficientes. Converse com o assistente primeiro.</p>';
if(!document.activeElement||document.activeElement.id!=='teleReason'){$('tele').innerHTML=teleHTML();const f=$('teleForm');if(f)f.onsubmit=async e=>{e.preventDefault();try{update(await api('/cases/'+p.id+'/action','POST',{action:'tele_request',text:$('teleReason').value}));notify('Teleconsulta simulada solicitada.')}catch(x){notify(x.message)}}}}
function resize(){const t=$('input');t.style.height='44px';t.style.height=Math.min(96,Math.max(44,t.scrollHeight))+'px'}$('input').oninput=resize;
async function act(action,text='',extra={}){try{update(await api('/cases/'+p.id+'/action','POST',{action,text,...extra}));return true}catch(e){notify(e.message);return false}}
$('consentYes').onclick=()=>act('consent');$('consentNo').onclick=()=>notify('Sem o consentimento de demonstração não é possível usar o assistente.');
$('form').onsubmit=async e=>{e.preventDefault();const t=$('input').value.trim();if(!p||!t||pending||p.paused)return;const id=p.id,n=p.messages.length;pending=true;$('input').value='';resize();update({...p,messages:[...p.messages,{role:'user',text:t}]});const poll=setInterval(async()=>{try{const l=await api('/cases/'+id);if(pending&&l.messages.length>n)update(l)}catch{}},500);try{update(await api('/cases/'+id+'/chat','POST',{text:t}))}catch(e){notify(e.message);try{update(await api('/cases/'+id))}catch{}}finally{clearInterval(poll);pending=false;render();$('input').focus()}};
$('input').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('form').requestSubmit()}};
$('suggest').onchange=render;$('toggleSuggestions').onclick=()=>{$('suggest').checked=!$('suggest').checked;render()};$('pause').onclick=()=>act(p.paused?'resume':'pause');
$('new').onclick=async()=>{try{sessionStorage.removeItem('medtech_case');p=null;await loadCase();go('chat')}catch(e){notify(e.message)}};
$('booking').onsubmit=async e=>{e.preventDefault();if(await act('booking',$('reason').value))$('reason').value=''};
$('measure').onsubmit=async e=>{e.preventDefault();if(await act('measure',$('measureNote').value,{systolic:Number($('sys').value),diastolic:Number($('dia').value)})){e.target.reset();notify('Medida registrada. Nenhuma interpretação clínica realizada.')}};
$('referralChipBtn').onclick=()=>go('appointments');
setInterval(async()=>{if(p&&!pending){try{const l=await api('/cases/'+p.id);if(JSON.stringify(l.tele)!==JSON.stringify(p.tele)||l.plan!==p.plan||l.owner!==p.owner||l.messages.length!==p.messages.length)update(l)}catch{}}},5000);
(async()=>{try{configuration=await api('/status');await loadCase()}catch(e){$('connection').textContent='Servidor indisponível';notify(e.message)}})();

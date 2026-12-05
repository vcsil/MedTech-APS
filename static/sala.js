'use strict';
const room=location.pathname.split('/').pop();let r=null;
const msg={agendada:'Aguardando o profissional iniciar a sala.',em_andamento:'Teleconsulta em andamento (simulada).',concluida:'Teleconsulta concluída (simulada).',cancelada:'Teleconsulta cancelada.',presencial:'Encaminhado ao atendimento presencial.',solicitada:'Aguardando agendamento.'};
function render(){if(!r){$('state').textContent='Sala não encontrada.';return}$('state').innerHTML=`<b>${esc(teleLabels[r.status]||r.status)}</b><small>${esc(msg[r.status]||'')}${r.when?' · '+esc(r.when):''}${r.started_at?' · início '+esc(when(r.started_at)):''}${r.ended_at?' · fim '+esc(when(r.ended_at)):''}</small>`;$('proCtl').classList.toggle('hidden',!r.is_pro);$('start').disabled=r.status!=='agendada';$('end').disabled=r.status!=='em_andamento'}
async function load(){try{r=await api('/rooms/'+encodeURIComponent(room))}catch{r=null}render()}
async function act(a){try{await api('/cases/'+r.case_id+'/action','POST',{action:a,text:''});await load()}catch(e){notify(e.message)}}
$('start').onclick=()=>act('tele_start');$('end').onclick=()=>act('tele_end');load();setInterval(load,3000);

"""Contextual conversation policy for synthetic demonstration; not clinical triage."""
import re, unicodedata
from clinical_engine import MODULE

def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c)).strip()

def own(p,kind): return [f for f in p.get('facts',[]) if f['kind']==kind and f.get('subject','paciente')=='paciente']
def known(p,kind): return bool(own(p,kind)) # unknown/refused also stops automatic repetition

def active_topic(p,text,facts):
    """Current need beats background conditions. Keep the thread on profile-only turns."""
    s=norm(text); kinds={f.kind for f in facts if f.subject=='paciente' and f.status=='relatado'}
    if re.search(r'\b(?:agendar|marcar consulta|remarcar|cancelar consulta)\b',s): return 'agendamento'
    if re.search(r'\b(?:estou com|sinto|estou sentindo|comecou)\b',s) and 'sintoma' in kinds: return 'sintoma'
    if 'estoque' in kinds or 'pendencia' in kinds or 'medicamento' in kinds or 'adesao' in kinds or 'barreira' in kinds: return 'medicacao'
    if 'sintoma' in kinds: return 'sintoma'
    if 'medida' in kinds or 'contexto_medida' in kinds: return 'acompanhamento'
    if re.search(r'\b(?:acompanhar|acompanhamento)\b',s): return 'acompanhamento'
    if p.get('focus','geral')!='geral': return p['focus']
    if any('hipertens' in norm(f.value) or 'pressao alta' in norm(f.value) for f in facts if f.kind=='condicao'): return 'acompanhamento'
    return 'geral'

# Questions about pregnancy are not driven by this list. Record if explicitly supplied;
# eligibility is not inferred from gender. Human reviewer resolves missing scope.
QUESTIONS={
 'medicamento':('Qual é o nome do medicamento?',['Captopril','Losartana','Não sei o nome']),
 'estoque':('Para quantos dias ainda tem esse medicamento?',['Para 2 dias','Para uma semana','Não sei']),
 'barreira':('O que costuma dificultar o uso do medicamento?',['Acabo esquecendo','Tenho dificuldade para conseguir','Prefiro não responder']),
 'inicio':('Quando começou o sintoma que você relatou?',['Hoje','Há 4 dias','Não lembro']),
 'contexto_medida':('Quando e onde você mediu a pressão?',['Hoje em casa','Ontem na UBS','Não lembro']),
 'medida':('Você mediu sua pressão recentemente? Se souber, informe os dois números.',['120/81 mmHg','Ainda não medi','Não lembro']),
 'motivo':('O que você gostaria de resolver hoje?',['Quero agendar uma consulta','Quero registrar uma informação de saúde']),
 'agendamento':('Qual é o motivo do atendimento que você gostaria de solicitar?',['Acompanhamento','Revisão de medicação']),
}

PATTERNS={
 'escopo':r'\b(?:gravid|gestant|gestacao|puerper|parto|gravidez)',
 'perfil_genero':r'\b(?:sexo|genero|homem ou mulher|identidade de genero)\b',
 'idade':r'\b(?:qual (?:e )?(?:a )?sua idade|quantos anos (?:voce )?tem|idade voce tem|me informe sua idade)\b',
 'estoque':r'\b(?:quantos dias|quanto tempo|quantos comprimidos).{0,75}(?:rest|tem|medic|remedio|captopril|losartana|suficient)|\b(?:restam|sobram)\b.{0,30}(?:dias|comprimidos)',
 'inicio':r'\b(?:quando come[cç][a-z]*|quando iniciou|quando teve inicio|ha quanto tempo|desde quando)\b',
 'contexto_medida':r'\b(?:quando|onde).{0,50}(?:mediu|medicao|medida)\b',
 'medicamento':r'\b(?:qual (?:e o nome do )?|quais )(?:medicamento|remedio)|\bnome (?:do|dos) (?:remedio|medicamento)',
 'medida':r'\b(?:mediu sua pressao|qual (?:e )?(?:a )?(?:sua )?pressao|qual foi (?:a )?(?:ultima )?medicao)',
 'barreira':r'\b(?:o que (?:costuma )?dificult[a-z]*|qual (?:a )?dificuldade)\b',
 'adesao':r'\b(?:tem conseguido (?:usar|tomar)|consegue tomar|toma regularmente)\b',
}
def question_kind(reply):
    s=norm(reply)
    for k,pat in PATTERNS.items():
        if re.search(pat,s):return k
    return ''

def sensitive(reply): return bool(re.search(PATTERNS['escopo']+'|'+PATTERNS['perfil_genero'],norm(reply)))
def last_assistant(p): return next((m['text'] for m in reversed(p['messages']) if m['role']=='assistant'),'')

def choose(p,text,result,changes):
    """Choose one relevant, non-blocking question. Never auto-advance the clinical catalog."""
    s=norm(text); prev=last_assistant(p); old_pending=p.get('pending_question',''); topic=p.get('focus','geral'); asked=p.setdefault('asked',{})
    keys=[]
    if re.search(r'\b(?:minha mae|meu pai|minha avo|meu avo|meu filho|minha filha|minha esposa|meu marido|minha irma|meu irmao|outra pessoa)\b',s) and not re.search(r'\b(?:eu|comigo|tenho)\b',s) and not p['alert']:
        return 'Você está falando de outra pessoa. Quer registrar algo sobre você ou deixar essa informação para a equipe?',[],old_pending
    if p['alert']:
        if not known(p,'inicio'): keys=['inicio']
        else:return 'Registrei o início. Se for seguro, você pode deixar outras informações para a equipe, sem atrasar a avaliação presencial.',[],''
    elif topic=='medicacao':
        if own(p,'pendencia'):keys=['medicamento','estoque']
        elif own(p,'adesao') or own(p,'barreira'):keys=['barreira']
        else:keys=[]
    elif topic=='sintoma':keys=['inicio'] if any(f['status']=='relatado' for f in own(p,'sintoma')) else []
    elif topic=='acompanhamento':keys=['contexto_medida'] if own(p,'medida') else ['medida']
    elif topic=='agendamento':
        if re.search(r'\b(?:agendar|marcar consulta|remarcar|cancelar consulta)\b',s):
            return 'Você pode usar a área Agendamento para registrar a solicitação de atendimento. Quer deixar alguma informação para a equipe?',[],''
        keys=[]
    # A patient can decline a question. It stays unknown rather than forcing the module forward.
    if old_pending and re.fullmatch(r'(?:nao sei|nao lembro|prefiro nao responder|nao quero responder|nao se aplica)[.!]?',s):
        asked[old_pending]=max(2,asked.get(old_pending,0));old_pending=''
    if result.intent=='fora_escopo':
        # One brief redirection; only an outstanding relevant question is resumed.
        prefix='Meu foco é ajudar você a organizar suas informações de saúde. '
        if old_pending in keys and not known(p,old_pending):
            q,sug=QUESTIONS[old_pending];return prefix+'Voltando ao que conversávamos: '+q,sug,old_pending
        return prefix+'Você pode retomar o assunto anterior quando quiser.',[],''
    if re.search(r'\b(?:sou homem|sou mulher|sou uma? (?:homem|mulher)|sou trans|meu genero)\b',s) and topic=='geral':
        return 'Obrigado por informar. O que você gostaria de conversar hoje?',[],''
    # An interjected profile detail does not answer an outstanding question. Keep it
    # available, without asking it again on every turn. Short answers still resolve it.
    profile_only=bool(changes) and all(f['kind'] in ('idade','perfil_genero','condicao','historico','comorbidades','escopo') for f in changes)
    if profile_only and old_pending in keys and not known(p,old_pending):
        return ('Obrigado por complementar. Podemos retomar '+('a informação sobre o estoque do medicamento' if old_pending=='estoque' else 'o assunto anterior')+' quando quiser.'),QUESTIONS[old_pending][1],old_pending
    # A question directed to the assistant should not silently turn into an unrelated checklist.
    if '?' in text and not changes and topic!='agendamento' and not p['alert']:
        if re.search(r'\b(?:com quem|quem e voce|voce e (?:uma |um )?ia)\b',s):
            return 'Sou o assistente virtual do MedTech. Organizo seus relatos para a equipe de saúde.',[],old_pending
        if re.search(r'\b(?:o que devo fazer|qual (?:e )?(?:o |meu )?proximo passo|como funciona)\b',s):
            return 'Posso organizar as informações para revisão da equipe. Se quiser, você pode complementar o relato ou solicitar um atendimento na área de agendamento.',[],old_pending
    for k in keys:
        if known(p,k) or asked.get(k,0)>=2:continue
        q,sug=QUESTIONS[k]
        if k=='estoque' and own(p,'medicamento'):
            name=own(p,'medicamento')[-1]['value']
            if len(name)<65:q=f'Para quantos dias ainda tem o medicamento {name}?'
        if p['alert']:q='Se for seguro e não atrasar a avaliação presencial, '+q[0].lower()+q[1:];sug=[]
        if old_pending==k and asked.get(k,0):
            q='Se souber, você pode informar '+({'estoque':'quantos dias de medicamento restam.','medicamento':'o nome do medicamento.','inicio':'quando o sintoma começou.','medida':'a medida mais recente.','contexto_medida':'quando e onde mediu a pressão.','agendamento':'o motivo do atendimento.'}.get(k,'essa informação.'))
        asked[k]=asked.get(k,0)+1
        return q,sug,k
    reply=result.reply.strip();k=question_kind(reply)
    # Reject questions about sensitive scope in automatic chat, or any question whose field was answered.
    # A provider may still hallucinate; only constrained suggestions and known patterns are checked.
    repeated=norm(reply)==norm(prev) or (k and (known(p,k) or asked.get(k,0)>=1))
    if p['alert']:
        return 'Você pode acrescentar informações para a equipe, se isso não atrasar a avaliação presencial.',[],''
    if sensitive(reply) or repeated or not reply or (topic=='medicacao' and k in ('idade','medida','contexto_medida','inicio')):
        return 'As informações estão organizadas para a equipe. Você pode complementar ou corrigir o que quiser.',[],old_pending if old_pending in keys and not known(p,old_pending) else ''
    if k:asked[k]=asked.get(k,0)+1
    # Model-generated suggestions were unreliable. Only examples for a known, unanswered slot.
    return reply,QUESTIONS[k][1] if k in QUESTIONS and not known(p,k) else [],k or (old_pending if old_pending in keys and not known(p,old_pending) else '')

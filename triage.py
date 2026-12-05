"""Regras explícitas de gravidade, hipóteses para o profissional e orientações ao paciente.
Apoio à decisão para DEMONSTRAÇÃO com dados sintéticos: não é diagnóstico nem protocolo clínico validado."""
# Termos de alerta (nível 3) adicionais aos já existentes em server.ALERT_PATTERNS.
EXTRA_ALERTS={
 'pior dor (intensidade máxima)':r'\bpior dor (?:da minha vida|que ja senti|de todas)\b',
 'suspeita de hemorragia ou AVC relatada':r'\b(?:hemorragia (?:cerebral|craniana|cranioencefalica|no cerebro)|avc|derrame cerebral|acidente vascular)\b',
 'convulsão':r'\b(?:convulsao|convulsionando|convulsionei|ataque epileptico)\b',
 'risco de autoagressão':r'\b(?:quero me matar|vou me matar|penso em me matar|pensando em me matar|quero morrer|tirar (?:a )?minha vida)\b',
}
# Sinais (nível "atenção"): não ativam alerta sozinhos, mas elevam a atenção e alimentam as hipóteses.
SIGNALS={
 'cefaleia':r'\b(?:dor de cabeca|cefaleia|enxaqueca)\b',
 'dor intensa':r'\b(?:dor(?: (?!nao\b)\w+){0,4}? (?:muito |bem |super |extremamente )?(?:forte|intensa|insuportavel)|tortura|nao aguento (?:a )?dor|dor terrivel)\b',
 'início súbito':r'\b(?:de repente|subit[oa]|subitamente|do nada|comecou agora|comecou de uma vez)\b',
 'febre':r'\b(?:febre|febril)\b',
 'rigidez de nuca':r'\b(?:rigidez|travad[oa]|dor) (?:na|de|no) (?:nuca|pescoco)\b',
 'alteração visual':r'\b(?:visao (?:turva|dupla|embacada)|alteracao (?:na|da) visao|vendo luzes)\b',
 'náusea ou vômito':r'\b(?:nausea|enjoo|enjoad[oa]|vomito|vomitando|vomitei)\b',
 'sensibilidade à luz':r'\b(?:fotofobia|sensivel a luz|luz incomoda)\b',
 'coceira ou odor':r'\b(?:coceira|prurido|mau cheiro|odor forte|cheiro forte)\b',
 'dor pélvica ou abdominal':r'\b(?:dor pelvica|dor abdominal|dor na barriga)\b',
}
ELEVATE_ALONE={'dor intensa'}
def elevated(signals):
    s=set(signals)
    return bool(s&ELEVATE_ALONE or {'febre','rigidez de nuca'}<=s or {'início súbito','cefaleia'}<=s)

# Hipóteses: (condição central, rótulo, prioridade clínica, evidências que sustentam, mínimo de evidências, conduta a considerar)
H=[
 ('cefaleia','Hemorragia subaracnóidea / AVC hemorrágico',0,['pior dor (intensidade máxima)','suspeita de hemorragia ou AVC relatada','dor intensa','início súbito','náusea ou vômito','rigidez de nuca','alteração visual','alteração neurológica súbita'],1,'Cefaleia súbita e intensa é sinal de alarme: considerar encaminhamento imediato à emergência com neuroimagem. Não aguardar teleconsulta.'),
 ('cefaleia','Meningite / encefalite',1,['febre','rigidez de nuca','náusea ou vômito','sensibilidade à luz'],2,'Avaliação presencial urgente se febre com rigidez de nuca ou alteração do nível de consciência.'),
 ('cefaleia','Crise hipertensiva ou cefaleia associada à hipertensão',1,['hipertensão relatada','pressão elevada medida'],1,'Aferir a PA com técnica adequada e revisar adesão e esquema anti-hipertensivo.'),
 ('cefaleia','Enxaqueca',2,['náusea ou vômito','alteração visual','sensibilidade à luz'],1,'Possível se início gradual, episódios prévios semelhantes e ausência de sinais de alarme.'),
 ('cefaleia','Cefaleia tensional (diagnóstico de exclusão)',2,[],0,'Considerar somente após afastar sinais de alarme.'),
 ('dor torácica','Síndrome coronariana aguda',0,['dor torácica','dificuldade respiratória','hipertensão relatada','dor intensa'],1,'ECG e avaliação em serviço de urgência.'),
 ('dor torácica','Embolia pulmonar',1,['dificuldade respiratória','início súbito'],1,'Considerar na presença de dispneia súbita; avaliação presencial.'),
 ('dor torácica','Dissecção aguda de aorta',1,['dor intensa','início súbito','hipertensão relatada'],2,'Dor torácica muito intensa e súbita: urgência.'),
 ('dor torácica','Causa musculoesquelética ou refluxo',2,[],0,'Somente após excluir causas graves.'),
 ('dificuldade respiratória','Pneumonia / infecção respiratória',1,['febre'],1,'Avaliação clínica e oximetria.'),
 ('dificuldade respiratória','Crise de asma ou DPOC',1,[],0,'Verificar histórico respiratório e uso de broncodilatadores.'),
 ('dificuldade respiratória','Insuficiência cardíaca descompensada',1,['hipertensão relatada'],1,'Avaliar edema, ortopneia e adesão ao tratamento.'),
 ('corrimento','Candidíase vulvovaginal',2,['coceira ou odor'],0,'Quadro mais comum com prurido e corrimento sem odor intenso.'),
 ('corrimento','Vaginose bacteriana',2,['coceira ou odor'],1,'Corrimento com odor.'),
 ('corrimento','Tricomoníase / cervicite por IST (clamídia, gonorreia)',1,['dor pélvica ou abdominal','febre'],0,'Considerar teste de IST e avaliação presencial; dor pélvica ou febre sugerem doença inflamatória pélvica.'),
]
GRAV={0:'a excluir primeiro',1:'a considerar',2:'possível'}
def hypotheses(sig):
    s=set(sig);out=[]
    for core,label,g,sup,mn,nxt in H:
        if core not in s:continue
        ev=[x for x in sup if x in s]
        if len(ev)<mn:continue
        out.append({'label':label,'tag':GRAV[g],'rank':g,'evidence':ev,'next':nxt})
    out.sort(key=lambda h:(h['rank'],-len(h['evidence'])))
    return out[:5]

ORIENT={
 'urgent':{'title':'Procure atendimento de urgência agora','items':['Ligue para o SAMU (192) ou vá a uma UPA / pronto-socorro agora. Não espere resposta do chat.','Não dirija sozinho. Peça ajuda a alguém próximo.','Leve documento e a lista dos medicamentos que usa.','Este assistente não faz diagnóstico: a avaliação presencial é necessária.']},
 'elevated':{'title':'Atenção elevada: avaliação o quanto antes','items':['Procure avaliação presencial ainda hoje (UBS ou UPA). A equipe foi avisada e vai priorizar seu caso.','Vá imediatamente à urgência se surgir falta de ar, desmaio, confusão, fraqueza num lado do corpo, rigidez no pescoço ou piora rápida.','Evite se automedicar sem orientação profissional.','Fique acompanhado enquanto aguarda.']},
 'review':{'title':'A equipe vai revisar seu caso','items':['Um profissional vai revisar suas informações. Você pode solicitar uma teleconsulta (simulada) na aba Atendimento.','Anote quando os sintomas começaram, o que piora ou alivia e os remédios que usa.','Procure urgência se surgir dor no peito, falta de ar, desmaio ou piora importante.']},
 'routine':{'title':'Acompanhamento de rotina','items':['Suas informações foram registradas para revisão de rotina.','Mantenha seu tratamento e registre sua pressão na aba Saúde.','Se surgir algum sintoma novo, converse com o assistente.']},
}
SELF_HARM=['Você não está sozinho(a). Ligue para o CVV (188, 24 horas, gratuito) ou procure o SAMU (192).']
def orientation(level_key,reasons=()):
    o=ORIENT.get(level_key)
    if not o:return None
    items=list(o['items'])
    if 'risco de autoagressão' in reasons:items=SELF_HARM+items
    return {'key':level_key,'title':o['title'],'items':items}

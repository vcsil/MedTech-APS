import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
from fastapi.testclient import TestClient

class Base(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=s.DB;s.DB=Path(self.tmp.name)/'t.sqlite3'
  self.key=patch.object(s,'key',return_value='');self.key.start()
  self.pat=TestClient(s.app);self.pro=TestClient(s.app)
  self.p=self.pat.post('/api/cases',json={}).json()['id']
 def tearDown(self):self.key.stop();s.DB=self.old;self.tmp.cleanup()
 def login(self):self.assertEqual(self.pro.post('/api/pro/login',json={'code':s.PRO_CODE}).status_code,200)
 def act(self,c,a,text='',code=200):
  r=c.post('/api/cases/'+self.p+'/action',json={'action':a,'text':text});self.assertEqual(r.status_code,code,r.text);return r.json()
class TeleTests(Base):
 def test_pro_area_protected(self):
  for m,u,b in [('get','/api/cases',None),('delete','/api/cases',None),('get','/api/clinical/modules',None),('post','/api/cases',{'seed':'alerta'})]:
   r=self.pat.request(m,u,json=b);self.assertEqual(r.status_code,401,u)
  self.assertEqual(self.pro.post('/api/pro/login',json={'code':'errado'}).status_code,401)
  self.assertFalse(self.pat.get('/api/pro/me').json()['pro']);self.login();self.assertTrue(self.pro.get('/api/pro/me').json()['pro']);self.assertEqual(self.pro.get('/api/cases').status_code,200)
 def test_patient_cannot_use_pro_actions(self):
  for a in ['take','plan','human','close_alert','tele_schedule','tele_start','tele_end','refer_inperson']:self.act(self.pat,a,'x',401)
 def test_pages(self):
  for u in ['/','/profissional','/sala/abc']:self.assertEqual(self.pat.get(u).status_code,200)
  self.assertIn('Código',self.pat.get('/profissional').text);self.assertNotIn('queue',self.pat.get('/').text)
 def test_referral_and_consent(self):
  p=self.pat.get('/api/cases/'+self.p).json();self.assertIsNone(p['referral']);self.assertIsNone(p['consent'])
  p=self.act(self.pat,'consent');self.assertEqual(p['consent']['version'],'LGPD-demo-1')
  p=self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'Meu medicamento está acabando.'}).json()
  self.assertEqual(p['referral']['modality'],'teleconsulta');self.assertTrue(p['priority']['rules'])
  p=self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'Estou com dor no peito agora'}).json()
  self.assertEqual(p['referral']['modality'],'presencial');self.assertIn('Termo de alerta no relato: dor torácica',p['priority']['rules'])
 def test_full_tele_flow(self):
  self.login();p=self.act(self.pat,'tele_request','Quero conversar');self.assertEqual(p['tele']['status'],'solicitada');self.assertEqual(p['priority']['level'],2)
  self.act(self.pat,'tele_request','',409);self.act(self.pro,'tele_start','',409)
  p=self.act(self.pro,'tele_schedule','hoje 15h');room=p['tele']['room'];self.assertEqual(p['tele']['status'],'agendada')
  r=self.pat.get('/api/rooms/'+room).json();self.assertEqual(r['status'],'agendada');self.assertFalse(r['is_pro']);self.assertIsNone(r['case_id'])
  self.assertEqual(self.pro.get('/api/rooms/'+room).json()['case_id'],self.p)
  self.assertEqual(self.pat.get('/api/rooms/inexistente').status_code,404)
  self.assertEqual(self.act(self.pro,'tele_start')['tele']['status'],'em_andamento');self.act(self.pro,'tele_schedule','',409)
  p=self.act(self.pro,'tele_end','Orientações gerais');self.assertEqual(p['tele']['status'],'concluida');self.assertIn('SIMULADA',p['events'][-1]['detail'])
 def test_inperson_and_cancel(self):
  self.login();self.act(self.pat,'tele_request');p=self.act(self.pro,'tele_cancel');self.assertEqual(p['tele']['status'],'cancelada')
  p=self.act(self.pro,'refer_inperson','Avaliar na UBS');self.assertEqual(p['tele']['status'],'presencial')
class FinishTests(Base):
 def test_finish_by_patient_blocks_chat(self):
  self.login();self.assertEqual(self.act(self.pat,'finish','',401)['detail'][:6],'Acesso')
  p=self.act(self.pat,'finish_patient');self.assertEqual(p['closed']['by'],'paciente')
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'oi'}).status_code,409)
  self.act(self.pat,'reopen','',401);p=self.act(self.pro,'reopen');self.assertIsNone(p['closed'])
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'oi'}).status_code,200)
 def test_finish_by_pro(self):
  self.login();p=self.act(self.pro,'finish','Atendimento encerrado');self.assertEqual(p['closed']['by'],'profissional');self.assertIn('concluída',p['messages'][-1]['text'])
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'oi'}).status_code,409)
class CpfTests(Base):
 CPF='529.982.247-25'
 def ident(self,cpf=None,code=200):
  r=self.pat.post('/api/patient/identify',json={'cpf':cpf or self.CPF});self.assertEqual(r.status_code,code,r.text);return r.json()
 def test_invalid_cpf(self):
  for c in ['123','111.111.111-11','529.982.247-24','abc']:self.ident(c,422)
 def test_same_cpf_same_patient(self):
  a=self.ident();self.assertFalse(a['returning']);self.assertEqual(a['cpf_mask'],'***.***.***-25');self.assertNotIn('cpf_hash',a);self.assertNotIn('529',str(a))
  self.pat.post('/api/cases/'+a['id']+'/chat',json={'text':'Tenho 58 anos'})
  b=self.ident('52998224725');self.assertTrue(b['returning']);self.assertEqual(a['id'],b['id']);self.assertEqual(b['facts'][0]['value'],'58 anos')
  self.assertNotEqual(self.ident('111.444.777-35')['id'],a['id'])
 def test_new_episode_after_close_keeps_history(self):
  a=self.ident();self.pat.post('/api/cases/'+a['id']+'/chat',json={'text':'Tenho 58 anos'})
  self.assertEqual(self.pat.post('/api/cases/'+a['id']+'/new-episode').status_code,409)
  self.pat.post('/api/cases/'+a['id']+'/action',json={'action':'finish_patient','text':''})
  self.login();b=self.ident();self.assertEqual(a['id'],b['id']);self.assertTrue(b['returning']);self.assertEqual(b['facts'][0]['value'],'58 anos');self.assertIsNone(b['closed']);self.assertEqual(len([x for x in self.pro.get('/api/cases').json() if x.get('cpf_mask')]),1)
  self.assertTrue(any('Nova conversa' in m['text'] for m in self.pro.get('/api/cases/'+a['id']).json()['messages']));self.assertFalse(any('Nova conversa' in m['text'] for m in b['messages']));self.assertEqual(len(b['messages']),1)
class GravidadeTests(Base):
 def say(self,t,c=None):
  r=(c or self.pat).post('/api/cases/'+self.p+'/chat',json={'text':t});self.assertEqual(r.status_code,200,r.text);return r.json()
 def test_headache_escalation_and_orientation(self):
  self.login()
  p=self.say('Olá, to com uma dor de cabeça');self.assertEqual(p['priority']['label'],'Revisão solicitada');self.assertEqual(p['orientation']['key'],'review')
  p=self.say('a dor é muito forte');self.assertEqual(p['priority']['label'],'Atenção elevada');self.assertTrue(p['priority']['elevated']);self.assertEqual(p['orientation']['key'],'elevated')
  self.assertTrue(any('Atenção elevada' in m['text'] for m in p['messages'] if m['role']=='assistant'))
  p=self.say('agora, é a pior dor da minha vida');self.assertTrue(p['alert']);self.assertEqual(p['priority']['level'],3);self.assertEqual(p['orientation']['key'],'urgent');self.assertIn('SAMU',p['messages'][-2]['text']+p['messages'][-1]['text']+str(p['orientation']))
  p=self.say('acho que é uma hemorragia cranioencefalica');self.assertIn('suspeita de hemorragia ou AVC relatada',p['alert_reasons'])
  self.assertEqual([x['label'] for x in p['history']],['Nova conversa','Revisão solicitada','Atenção elevada','Alerta ativo'])
  full=self.pro.get('/api/cases/'+self.p).json();self.assertEqual(full['hypotheses'][0]['label'],'Hemorragia subaracnóidea / AVC hemorrágico');self.assertEqual(full['hypotheses'][0]['tag'],'a excluir primeiro')
 def test_patient_never_gets_hypotheses(self):
  p=self.say('Estou com dor de cabeça forte');self.assertNotIn('hypotheses',p);self.assertNotIn('hypotheses',self.pat.get('/api/cases/'+self.p).json())
 def test_negation_does_not_raise(self):
  p=self.say('Estou com dor de cabeça, a dor não é forte e não tenho febre');self.assertFalse(p['priority'].get('elevated'));self.assertNotIn('dor intensa',p['signals']);self.assertNotIn('febre',p['signals'])
 def test_corrimento_differential_and_self_harm(self):
  self.login();self.say('Estou com corrimento vaginal e coceira');h=self.pro.get('/api/cases/'+self.p).json()['hypotheses'];self.assertTrue(any('Candidíase' in x['label'] for x in h))
  p=self.say('às vezes penso em me matar');self.assertTrue(p['alert']);self.assertIn('CVV',str(p['orientation']))
class IaProTests(Base):
 DIFF='{"differentials":[{"label":"Hemorragia subaracnoidea","probability":"moderada","pct_range":"30-50%","evidence":["pior dor da vida"],"against":["sem rigidez de nuca"],"uncertainty":"sem exame","next_steps":["TC de cranio"]},{"label":"Enxaqueca","probability":"baixa","pct_range":"10-20%","evidence":[],"against":[],"uncertainty":"","next_steps":[]},{"label":"Meningite","probability":"baixa","pct_range":"5-10%","evidence":[],"against":[],"uncertainty":"","next_steps":[]}],"overall_uncertainty":"alta","missing_info":["febre?"]}'
 def setUp(self):
  super().setUp();self.login();self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'Estou com dor de cabeça e a dor é muito forte'})
 def test_pro_only_and_hidden_from_patient(self):
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/differentials').status_code,401)
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/ask',json={'question':'oi'}).status_code,401)
  self.pro.post('/api/cases/'+self.p+'/ask',json={'question':'resuma'})
  self.assertIn('IA não configurada',self.pro.get('/api/cases/'+self.p).json()['pro_chat'][-1]['text'])
  pub=self.pat.get('/api/cases/'+self.p).json();self.assertNotIn('pro_chat',pub);self.assertNotIn('ai_diff',pub)
 def test_diffs_from_model_and_rule_fallback(self):
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(return_value=self.DIFF)):
   d=self.pro.post('/api/cases/'+self.p+'/differentials').json()['ai_diff'];self.assertEqual(len(d['differentials']),3);self.assertEqual(d['differentials'][0]['pct_range'],'30-50%');self.assertTrue(d['source'].startswith('IA'))
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(side_effect=ValueError('x'))):
   d=self.pro.post('/api/cases/'+self.p+'/differentials').json()['ai_diff'];self.assertEqual(d['source'],'regras explícitas');self.assertTrue(d['differentials'])
 def test_ask_with_model_and_failure(self):
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(return_value='Resposta da IA')):
   r=self.pro.post('/api/cases/'+self.p+'/ask',json={'question':'o que descartar?'}).json();self.assertEqual([m['text'] for m in r['pro_chat']],['o que descartar?','Resposta da IA'])
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(side_effect=ValueError('segredo'))):
   r=self.pro.post('/api/cases/'+self.p+'/ask',json={'question':'x'});self.assertEqual(r.status_code,502);self.assertNotIn('segredo',r.text)
class DecisaoCadastroTests(IaProTests):
 DEC={'probs':{'Hemorragia subaracnoidea':.55,'Enxaqueca':.25,'Meningite':.1},'outra':.1,'confidence':.8,'urgency':{'label':'Urgente','prob':.7,'confidence':.9}}
 def test_decision_api_probabilities(self):
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(return_value=self.DIFF)),patch.object(s,'decision_diffs',AsyncMock(return_value=self.DEC)):
   d=self.pro.post('/api/cases/'+self.p+'/differentials').json()['ai_diff']
  self.assertEqual(d['differentials'][0]['pct_range'],'55%');self.assertEqual(d['differentials'][0]['probability'],'alta');self.assertEqual(d['decision']['urgency'],'Urgente');self.assertIn('Decision API',d['source'])
 def test_decision_failure_keeps_llm(self):
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(return_value=self.DIFF)),patch.object(s,'decision_diffs',AsyncMock(side_effect=ValueError('x'))):
   d=self.pro.post('/api/cases/'+self.p+'/differentials').json()['ai_diff']
  self.assertEqual(d['decision']['status'],'erro');self.assertEqual(d['differentials'][0]['pct_range'],'30-50%')
 def test_questions_rules_and_hidden(self):
  r=self.pro.post('/api/cases/'+self.p+'/questions').json()['ai_questions'];self.assertTrue(any('começou' in q for q in r['items']))
  self.assertNotIn('ai_questions',self.pat.get('/api/cases/'+self.p).json());self.assertEqual(self.pat.post('/api/cases/'+self.p+'/questions').status_code,401)
 def test_pro_sends_question_to_patient(self):
  self.pro.post('/api/cases/'+self.p+'/action',json={'action':'take','text':''});p=self.pro.post('/api/cases/'+self.p+'/action',json={'action':'human','text':'Quando começou?'}).json();self.assertEqual(p['messages'][-1]['role'],'human')
 def test_profile_registration(self):
  a=self.pat.post('/api/patient/identify',json={'cpf':'529.982.247-25'}).json();self.assertIsNone(a['profile'])
  self.assertEqual(self.pat.post('/api/cases/'+a['id']+'/profile',json={'nome':'Maria Teste','nascimento':'2999-01-01'}).status_code,422)
  b=self.pat.post('/api/cases/'+a['id']+'/profile',json={'nome':'Maria Teste','nascimento':'1970-05-10'}).json();self.assertEqual(b['profile']['nome'],'Maria Teste');self.assertTrue(b['name'].endswith('***.***.***-25'));self.assertTrue(any(f['kind']=='idade' for f in b['facts']))
  c=self.pat.post('/api/patient/identify',json={'cpf':'52998224725'}).json();self.assertTrue(c['returning']);self.assertEqual(c['profile']['nome'],'Maria Teste')
class IdentChatTests(Base):
 def start(self):
  a=self.pat.post('/api/patient/identify',json={'cpf':'529.982.247-25'}).json();self.p=a['id'];return a
 def say(self,t):
  r=self.pat.post('/api/cases/'+self.p+'/chat',json={'text':t});self.assertEqual(r.status_code,200,r.text);return r.json()
 def test_identification_happens_in_chat(self):
  a=self.start();self.assertIn('como posso chamar você',a['messages'][0]['text']);self.assertEqual(a['ident'],'nome')
  p=self.say('Me chamo maria da Silva');self.assertTrue(p['profile']['nome'].lower().startswith('maria'));self.assertTrue(p['name'].startswith('Maria'));self.assertIn('Muito prazer, Maria',p['messages'][-1]['text'])
  p=self.say('25/03/1980');self.assertIsNone(p['ident']);self.assertEqual(p['profile']['nascimento'],'1980-03-25');self.assertTrue(any(f['kind']=='idade' for f in p['facts']));self.assertIn('Maria',p['messages'][-1]['text'])
 def test_symptom_first_does_not_block_and_nudges(self):
  self.start();p=self.say('Estou com dor de cabeça');self.assertIsNone(p['profile']);self.assertEqual(p['priority']['label'],'Revisão solicitada');self.assertIn('como posso chamar',p['messages'][-1]['text'])
 def test_emergency_not_held_by_identification(self):
  self.start();p=self.say('Estou com dor no peito e falta de ar agora');self.assertTrue(p['alert']);self.assertNotIn('como posso chamar',p['messages'][-1]['text'])
 def test_name_used_in_replies_and_age_parsing(self):
  self.start();self.say('Meu nome é João Pereira');self.say('3 de março de 1990');p=self.say('Estou com corrimento vaginal')
  self.assertTrue(any('João' in m['text'] for m in p['messages'] if m['role']=='assistant' and m['text'] not in ('Muito prazer')))
  self.assertEqual(p['profile']['nascimento'],'1990-03-03')
 def test_returning_patient_greeted_by_name(self):
  self.start();self.say('Sou Ana Costa');self.say('01/02/1975');self.pat.post('/api/cases/'+self.p+'/action',json={'action':'finish_patient','text':''})
  b=self.pat.post('/api/patient/identify',json={'cpf':'52998224725'}).json();self.assertIn('Ana',b['messages'][0]['text']);self.assertIsNone(b.get('ident'))
if __name__=='__main__':unittest.main()

class AgendamentoChatTests(IdentChatTests):
 def test_booking_in_chat(self):
  self.start();self.say('Maria Souza');self.say('25/03/1980')
  p=self.say('Olá, quero agendar uma consulta de rotina');self.assertIn('Anotei: rotina',p['messages'][-1]['text']);self.assertEqual(p['booking'],'')
  p=self.say('Teleconsulta, de manhã');self.assertIn('registrado',p['messages'][-1]['text']);self.assertIn('rotina',p['booking']);self.assertEqual(p['tele']['status'],'solicitada')
 def test_booking_asks_reason_and_can_cancel(self):
  self.start();self.say('Maria Souza');self.say('25/03/1980');p=self.say('Quero marcar uma consulta');self.assertIn('motivo',p['messages'][-1]['text'])
  p=self.say('deixa pra lá');self.assertIn('não vou registrar',p['messages'][-1]['text']);self.assertEqual(p['booking'],'')
 def test_alert_overrides_booking(self):
  self.start();self.say('Quero agendar uma consulta');p=self.say('Estou com dor no peito agora');self.assertTrue(p['alert']);self.assertNotIn('registrado',p['messages'][-1]['text'])

class DataNascimentoTests(IdentChatTests):
 def test_two_digit_year_and_bad_date(self):
  self.start();self.say('Jhonas');p=self.say('7 de dezembro de 72');self.assertEqual(p['profile']['nascimento'],'1972-12-07');self.assertIsNone(p['ident']);self.assertEqual(len([m for m in p['messages'] if m['role']=='assistant']),3)
 def test_unreadable_date_asks_once(self):
  self.start();self.say('Jhonas');p=self.say('31/02/1990');self.assertIn('dd/mm/aaaa',p['messages'][-1]['text']);self.assertEqual(p['ident'],'nascimento');n=len(p['messages']);self.assertEqual(n,5)
 def test_long_dates(self):
  self.assertEqual(s.parse_date('nasci em 3 de março de 1990').isoformat(),'1990-03-03');self.assertEqual(s.parse_date('07/12/72').isoformat(),'1972-12-07');self.assertEqual(s.parse_date('1 janeiro 2001').isoformat(),'2001-01-01')

class CareTests(Base):
 def setUp(self):
  super().setUp();self.login();self.pat.post('/api/cases/'+self.p+'/chat',json={'text':'Tenho 58 anos, sou hipertenso e minha PA é 150/95'})
 def test_rules_suggestion_has_safety_lines(self):
  c=self.pro.post('/api/cases/'+self.p+'/care/suggest').json()['care']
  self.assertEqual(c['status'],'rascunho');t=' '.join(c['sinais']);self.assertIn('192',t);self.assertIn('188',t);self.assertTrue(any('pressão' in x for x in c['orientacoes']));self.assertTrue(c['lembretes'])
  self.assertIsNone(self.pat.get('/api/cases/'+self.p).json()['care'])
 def test_release_and_patient_view(self):
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/care/suggest').status_code,401)
  r=self.pro.post('/api/cases/'+self.p+'/care',json={'orientacoes':['Beba água.'],'sinais':['Dor forte: procure urgência.'],'lembretes':[{'quando':'10/12/2026 às 09:00','texto':'Medir PA'}],'release':True}).json()
  self.assertEqual(r['care']['status'],'liberado');v=self.pat.get('/api/cases/'+self.p).json()['care'];self.assertEqual(v['orientacoes'],['Beba água.']);self.assertNotIn('source',v)
  self.assertTrue(any('192' in x for x in v['sinais']) and any('188' in x for x in v['sinais']))
  self.assertTrue(any(e['type']=='plano_acompanhamento' for e in r['events']))
 def test_release_needs_orientation(self):
  self.assertEqual(self.pro.post('/api/cases/'+self.p+'/care',json={'release':True}).status_code,422)
 def test_ai_suggestion_and_fallback(self):
  out='{"orientacoes":["Descanse."],"sinais":["Piora: procure UPA."],"lembretes":[{"em_dias":3,"hora":"10:00","texto":"Anotar sintomas"}]}'
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(return_value=out)):
   c=self.pro.post('/api/cases/'+self.p+'/care/suggest?ai=1').json()['care']
  self.assertEqual(c['source'],'ia');self.assertEqual(c['orientacoes'],['Descanse.']);self.assertTrue(any('188' in x for x in c['sinais']))
  with patch.object(s,'key',return_value='k'),patch.object(s,'ask_model',AsyncMock(side_effect=ValueError('x'))):
   c=self.pro.post('/api/cases/'+self.p+'/care/suggest?ai=1').json()['care']
  self.assertEqual(c['source'],'regras')
 def test_reevaluation_flow(self):
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/care/reeval',json={'motivo':'Continuo com dor'}).status_code,409)
  self.pro.post('/api/cases/'+self.p+'/care',json={'orientacoes':['Beba água.'],'release':True})
  r=self.pat.post('/api/cases/'+self.p+'/care/reeval',json={'motivo':'Continuo com dor de cabeça'}).json();self.assertEqual(r['care']['reeval']['status'],'solicitada');self.assertIn('Reavaliação',r['booking'])
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/care/reeval',json={'motivo':'outra'}).status_code,409)
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/care/reeval/confirm',json={'quando':'x'}).status_code,401)
  o=self.pro.post('/api/cases/'+self.p+'/care/reeval/confirm',json={'quando':'12/12 às 14h'}).json();self.assertEqual(o['care']['reeval']['status'],'confirmada')
class IconTests(Base):
 def test_icons_served(self):
  for u in ('/favicon.ico','/static/icon.svg','/static/icon-512.png','/static/manifest.webmanifest'):self.assertEqual(self.pat.get(u).status_code,200,u)
  self.assertIn('rel="icon"',self.pat.get('/').text)

class CareSaveKeepsReleasedTests(Base):
 def test_saving_draft_after_release_keeps_plan_visible_and_reeval_works(self):
  self.login();body={'orientacoes':['Beba água.'],'release':True}
  self.pro.post('/api/cases/'+self.p+'/care',json=body)
  r=self.pro.post('/api/cases/'+self.p+'/care',json={'orientacoes':['Beba mais água.'],'release':False}).json()
  self.assertEqual(r['care']['status'],'liberado');self.assertEqual(self.pat.get('/api/cases/'+self.p).json()['care']['orientacoes'],['Beba mais água.'])
  self.assertEqual(self.pat.post('/api/cases/'+self.p+'/care/reeval',json={'motivo':'Dor persiste'}).status_code,200)
 def test_reeval_after_close_and_new_episode(self):
  self.login();a=self.pat.post('/api/patient/identify',json={'cpf':'529.982.247-25'}).json();i=a['id']
  self.pro.post('/api/cases/'+i+'/care',json={'orientacoes':['Ok.'],'release':True})
  self.pat.post('/api/cases/'+i+'/action',json={'action':'finish_patient','text':''})
  self.assertEqual(self.pat.post('/api/cases/'+i+'/care/reeval',json={'motivo':'Dor persiste'}).status_code,200)
  b=self.pat.post('/api/patient/identify',json={'cpf':'529.982.247-25'}).json();self.assertEqual(b['id'],i);self.assertEqual(b['care']['status'],'liberado')

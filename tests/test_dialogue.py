import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, AsyncMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
from fastapi.testclient import TestClient

class ContextTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=s.DB;s.DB=Path(self.tmp.name)/'test.sqlite3';self.c=TestClient(s.app);self.key=patch.object(s,'key',return_value='');self.key.start();self.p=self.c.post('/api/cases',json={}).json()['id'];self.c.post('/api/pro/login',json={'code':s.PRO_CODE})
 def tearDown(self):self.key.stop();s.DB=self.old;self.tmp.cleanup()
 def chat(self,text):
  r=self.c.post('/api/cases/'+self.p+'/chat',json={'text':text});self.assertEqual(r.status_code,200,r.text);return r.json()
 def meds(self):self.chat('Meu medicamento está acabando.');return self.chat('Captopril')
 def test_exact_regression(self):
  self.meds();p=self.chat('Tenho 58 anos e sou hipertenso.');self.assertEqual(p['pending_question'],'estoque');self.assertNotRegex(p['messages'][-1]['text'],r'grávida|parto');p=self.chat('Sou homem');self.assertNotRegex(p['messages'][-1]['text'],r'grávida|parto');self.assertEqual([f['value'] for f in p['facts'] if f['kind']=='perfil_genero'],['Homem']);self.assertFalse(any(f['kind']=='condicao' and f['value']=='Homem' for f in p['facts']));self.assertEqual(p['clinical']['fields'][1]['status'],'revisão humana (não presumido)');self.assertEqual(p['pending_question'],'estoque');p=self.chat('Para 2 dias');self.assertTrue(any(f['kind']=='estoque' and '2 dias' in f['value'] for f in p['facts']));self.assertIn('2 dias',p['priority']['reason']);self.assertFalse(p['alert'])
 def test_mock_bad_model(self):
  self.meds();result=s.Extraction(facts=[s.Fact(kind='condicao',value='Homem',source='Sou homem'),s.Fact(kind='escopo',value='Não se aplica',source='Sou homem')],reply='Você está grávida ou teve parto recentemente?',intent='saude',suggestions=['Tenho 58 anos e sou hipertenso.'])
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(return_value=result)),patch.object(s,'decision',AsyncMock(return_value={'status':'ok','intent':'saude','confidence':.99,'third':.01})):
   p=self.chat('Sou homem');self.assertEqual(p['mode'],'llm');self.assertFalse(any(f['kind'] in ('condicao','escopo') for f in p['facts']));self.assertNotRegex(p['messages'][-1]['text'],r'grávida|parto');self.assertNotIn('Tenho 58 anos e sou hipertenso.',p['suggestions'])
 def test_mock_bad_question_no_focus(self):
  result=s.Extraction(reply='Você está grávida?',intent='saude')
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(return_value=result)),patch.object(s,'DECISION',False):
   p=self.chat('Olá');self.assertNotIn('grávida',p['messages'][-1]['text'])
 def test_no_assumption_gender(self):
  self.chat('Sou homem trans');p=self.chat('Tenho 35 anos e sou hipertenso');self.assertFalse(any(f['kind']=='escopo' for f in p['facts']));p=self.chat('Estou grávida');self.assertTrue(any(f['kind']=='escopo' and f['value']=='Sim' for f in p['facts']));self.assertIn('fora do escopo',p['clinical']['status'])
 def test_short_unknown(self):
  self.meds();p=self.chat('Não sei');self.assertTrue(any(f['kind']=='estoque' and f['status']=='incerto' for f in p['facts']));self.assertNotEqual(p['pending_question'],'estoque');self.assertNotRegex(p['messages'][-1]['text'],r'[Qq]uantos dias')
 def test_refusal(self):
  self.chat('Tenho 58 anos e sou hipertenso');p=self.chat('Prefiro não responder');self.assertTrue(any(f['kind']=='medida' and f['status']=='incerto' for f in p['facts']));self.assertNotEqual(p['pending_question'],'medida')
 def test_change_topic(self):
  self.meds();p=self.chat('Estou com corrimento vaginal');self.assertEqual(p['focus'],'sintoma');self.assertEqual(p['pending_question'],'inicio');self.assertFalse(p['alert']);p=self.chat('Há 4 dias');self.assertNotEqual(p['pending_question'],'inicio');self.assertTrue(any(f['kind']=='inicio' for f in p['facts']))
 def test_unrelated_question(self):
  self.meds();p=self.chat('Quem invadiu a França no século XX?');self.assertEqual(p['pending_question'],'estoque');self.assertIn('Voltando',p['messages'][-1]['text']);self.assertEqual(len(p['facts']),2)
 def test_no_pressure_unit_invented(self):
  p=self.chat('Minha PA é 120/81');self.assertIn('unidade não confirmada',p['facts'][0]['value']);p=self.chat('Hoje em casa');self.assertTrue(any(f['kind']=='contexto_medida' for f in p['facts']));self.assertNotEqual(p['pending_question'],'contexto_medida')
 def test_catalog(self):
  registry=self.c.get('/api/clinical/catalog').json();modules=self.c.get('/api/clinical/modules').json()['modules'];self.assertEqual(registry['count'],90);self.assertEqual(len(modules),14);self.assertEqual(sum(m['enabled_demo'] for m in modules),1);self.assertEqual(len(self.c.get('/api/clinical/module/has').json()['fields']),12)
 def test_no_active_checklist_on_new_topic(self):
  self.chat('Tenho 58 anos e sou hipertenso');p=self.chat('Quero agendar uma consulta');self.assertEqual(p['focus'],'agendamento');self.assertIn('Agendamento',p['messages'][-1]['text']);self.assertNotIn('grávida',p['messages'][-1]['text'])
 def test_no_repeat_known_model_question(self):
  self.chat('Tenho 58 anos');result=s.Extraction(reply='Qual é a sua idade?',intent='saude')
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(return_value=result)),patch.object(s,'DECISION',False):
   p=self.chat('Olá');self.assertNotIn('Qual é a sua idade?',p['messages'][-1]['text'])
 def test_no_repeated_onset_from_model(self):
  self.chat('Estou com corrimento vaginal');self.chat('Começou há 4 dias');result=s.Extraction(reply='Quando começou esse sintoma?',intent='saude')
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(return_value=result)),patch.object(s,'DECISION',False):
   p=self.chat('Quero continuar');self.assertNotIn('Quando começou',p['messages'][-1]['text'])
 def test_third_party_no_profile(self):
  p=self.chat('Minha mãe está grávida');self.assertFalse(p['facts']);self.assertFalse(p['alert'])
 def test_suggestions_off_topic_and_known(self):
  self.meds();p=self.chat('Tenho 58 anos e sou hipertenso');self.assertTrue(all('58 anos' not in x for x in p['suggestions']))
if __name__=='__main__':unittest.main()

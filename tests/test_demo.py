import sys, tempfile, unittest, asyncio
from pathlib import Path
from unittest.mock import patch, AsyncMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
from fastapi.testclient import TestClient

class DemoTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.old=s.DB;s.DB=Path(self.tmp.name)/'test.sqlite3';self.c=TestClient(s.app);self.key=patch.object(s,'key',return_value='');self.key.start()
  self.p=self.c.post('/api/cases',json={}).json()['id'];self.c.post('/api/pro/login',json={'code':s.PRO_CODE})
 def tearDown(self):self.key.stop();s.DB=self.old;self.tmp.cleanup()
 def chat(self,text):
  r=self.c.post('/api/cases/'+self.p+'/chat',json={'text':text});self.assertEqual(r.status_code,200,r.text);return r.json()
 def action(self,a,text=''):
  r=self.c.post('/api/cases/'+self.p+'/action',json={'action':a,'text':text});self.assertEqual(r.status_code,200,r.text);return r.json()
 def test_corrimento_no_alert_onset(self):
  p=self.chat('Estou com corrimento vaginal');self.assertFalse(p['alert']);self.assertEqual(p['priority']['level'],2)
  p=self.chat('começou há 4 dias');self.assertFalse(p['alert']);self.assertTrue(any(f['kind']=='inicio' for f in p['facts']));self.assertNotIn('Quando começou',p['messages'][-1]['text'])
 def test_mocked_llm_symptom_not_alert(self):
  result=s.Extraction(facts=[s.Fact(kind='sintoma',value='corrimento vaginal',source='corrimento vaginal',target='corrimento vaginal')],reply='Quando começou?',intent='saude')
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(return_value=result)),patch.object(s,'decision',AsyncMock(return_value={'status':'ok','intent':'saude','confidence':.99,'third':.01})):
   p=self.chat('Estou com corrimento vaginal');self.assertFalse(p['alert']);self.assertEqual(p['mode'],'llm');self.assertEqual(p['decision']['status'],'ok')
 def test_alert_continue_and_handoff(self):
  p=self.chat('Estou com dor no peito agora');self.assertTrue(p['alert']);self.assertEqual(p['priority']['level'],3)
  p=self.chat('começou há 4 dias');self.assertTrue(p['alert']);self.assertIn('Registrei o início',p['messages'][-1]['text'])
  p=self.action('take');self.assertEqual(p['owner'],'human');p=self.chat('Estou aguardando a equipe');self.assertEqual(p['messages'][-1]['role'],'user');p=self.action('human','Resposta da equipe simulada');self.assertEqual(p['messages'][-1]['role'],'human');p=self.action('close_alert','Revisão fictícia concluída');self.assertFalse(p['alert'])
 def test_negation_third(self):
  self.assertFalse(self.chat('Não tenho dor no peito.')['alert']);self.assertFalse(self.chat('Minha mãe tem dor no peito.')['alert'])
 def test_correction_and_pressure(self):
  self.chat('Tenho 58 anos');p=self.chat('Na verdade tenho 59 anos');self.assertEqual([f['value'] for f in p['facts'] if f['kind']=='idade'],['59 anos']);self.assertEqual(len(p['changes']),1);p=self.chat('Minha PA é 120/81');self.assertEqual(p['priority']['level'],1)
 def test_refill(self):self.assertEqual(self.chat('Meu medicamento está acabando.')['priority']['level'],2)
 def test_off_topic(self):
  self.chat('Estou com corrimento vaginal');p=self.chat('Quem invadiu a França no século XX?');self.assertIn('Quando começou',p['messages'][-1]['text']);self.assertEqual(p['intent'],'fora_escopo')
 def test_failure(self):
  with patch.object(s,'key',return_value='fake'),patch.object(s,'llm',AsyncMock(side_effect=ValueError('secret'))),patch.object(s,'decision',AsyncMock(side_effect=ValueError('secret'))):
   p=self.chat('Tenho 58 anos');self.assertEqual(p['mode'],'fallback');self.assertNotIn('secret',str(p));self.assertEqual(p['decision']['status'],'error')
 def test_pause_and_persist(self):
  p=self.chat('Tenho 58 anos');self.action('pause');self.assertEqual(self.c.post('/api/cases/'+self.p+'/chat',json={'text':'teste'}).status_code,409);self.assertEqual(s.load(self.p)['facts'][0]['value'],'58 anos');self.action('resume')
 def test_measure_and_booking(self):
  p=self.action('booking','Consulta de acompanhamento');self.assertEqual(p['priority']['level'],2);r=self.c.post('/api/cases/'+self.p+'/action',json={'action':'measure','systolic':132,'diastolic':84});self.assertEqual(r.status_code,200);self.assertEqual(len(r.json()['readings']),1)
if __name__=='__main__':unittest.main()

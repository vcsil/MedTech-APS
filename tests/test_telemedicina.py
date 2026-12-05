import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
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
  b=self.ident();self.assertNotEqual(a['id'],b['id']);self.assertTrue(b['returning']);self.assertEqual(b['facts'][0]['value'],'58 anos');self.assertIsNone(b['closed'])
if __name__=='__main__':unittest.main()

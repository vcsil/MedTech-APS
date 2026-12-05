import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s

def fact(kind,value,status='relatado',subject='paciente'):return {'kind':kind,'value':value,'status':status,'subject':subject}

class HasGatilho(unittest.TestCase):
 def ativo(self,facts):return s.clinical_summary({'facts':facts,'alert':None})['active']
 def test_paciente_hipertenso_ativa(self):self.assertTrue(self.ativo([fact('condicao','hipertensão')]))
 def test_terceiro_hipertenso_nao_ativa(self):self.assertFalse(self.ativo([fact('condicao','hipertensão',subject='terceiro')]))
 def test_negado_nao_ativa(self):self.assertFalse(self.ativo([fact('condicao','hipertensão','negado')]))
 def test_sem_condicao_nao_ativa(self):self.assertFalse(self.ativo([fact('idade','58')]))
if __name__=='__main__':unittest.main()

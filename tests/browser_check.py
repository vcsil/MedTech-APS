"""Optional Chromium interface test with direct TestClient bridge; no network/API credentials."""
import os,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ['MEDTECH_API_KEY']=''
from fastapi.testclient import TestClient
import server
with tempfile.TemporaryDirectory() as tmp:
 server.DB=Path(tmp)/'ui.sqlite3'; client=TestClient(server.app)
 with sync_playwright() as p:
  opts={'headless':True,'args':['--no-sandbox','--disable-dev-shm-usage']}
  if os.getenv('CHROMIUM_PATH'):opts['executable_path']=os.environ['CHROMIUM_PATH']
  b=p.chromium.launch(**opts);page=b.new_page(viewport={'width':390,'height':844});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def bridge(path,options):
   r=client.request(options.get('method','GET'),path,content=options.get('body'),headers=options.get('headers',{}));return {'status':r.status_code,'data':r.json()}
  page.expose_function('apiBridge',bridge)
  def mount():
   html=(root/'static/index.html').read_text().replace('<link rel="stylesheet" href="/static/style.css">','').replace('<script defer src="/static/app.js"></script>','')
   page.set_content(html);page.add_style_tag(content=(root/'static/style.css').read_text());page.evaluate("()=>{const store={};Object.defineProperty(window,'sessionStorage',{configurable:true,value:{getItem:k=>store[k]||null,setItem:(k,v)=>{store[k]=v}}});window.fetch=async (path,options={})=>{const r=await window.apiBridge(path,options);return {ok:r.status>=200&&r.status<300,json:async()=>r.data}};}");page.add_script_tag(content=(root/'static/app.js').read_text());page.wait_for_function("document.querySelector('#connection').textContent.includes('Modo local')")
  mount();page.locator('nav [data-go=chat]').click()
  def send(text,expected):
   page.fill('#input',text);page.click('#send');page.wait_for_function("!document.querySelector('#send').disabled");assert expected in page.locator('#messages').inner_text(),page.locator('#messages').inner_text()
  send('Meu medicamento está acabando.','Qual é o nome do medicamento?');send('Captopril','Para quantos dias');send('Tenho 58 anos e sou hipertenso.','58 anos');send('Sou homem','Identidade de gênero relatada: Homem');send('Para 2 dias','Estoque de medicamento: para 2 dias');assert 'grávida' not in page.locator('#messages').inner_text();assert 'Tenho 58 anos e sou hipertenso.' not in page.locator('#suggestions').inner_text()
  page.locator('nav [data-go=doctor]').click();assert '2 dias' in page.locator('#summary').inner_text();page.locator('#clinicalBox summary').click();assert 'revisão humana (não presumido)' in page.locator('#clinicalFields').inner_text();page.click('#loadCatalog',timeout=1000) if page.locator('#loadCatalog').is_visible() else None
  page.click('#take');page.wait_for_function("!document.querySelector('#humanText').disabled");page.fill('#humanText','Mensagem profissional simulada.');page.locator('#human button').click();page.wait_for_function("document.querySelector('#transcript').textContent.includes('Mensagem profissional simulada.')");page.fill('#plan','Plano sintético: retorno conforme revisão.');page.locator('#planForm button').click();page.wait_for_function("document.querySelector('#summary').textContent.includes('Plano sintético')");page.locator('nav [data-go=health]').click();assert 'Plano sintético' in page.locator('#patientPlan').inner_text();page.goto('about:blank');mount();page.wait_for_function("document.querySelector('#profile').textContent.includes('Homem')");page.locator('nav [data-go=chat]').click();assert 'Mensagem profissional simulada.' in page.locator('#messages').inner_text()
  print('PASS fluxo contextual → fila → módulo → intervenção humana → plano → persistência em recarga')
  if os.getenv('MEDTECH_SCREENSHOT'):page.screenshot(path=os.getenv('MEDTECH_SCREENSHOT'),full_page=True)
  for width in [320,375,390,430,440,768,1024]:
   page.set_viewport_size({'width':width,'height':844})
   for route in ['home','chat','health','doctor']:
    page.locator(f'nav [data-go={route}]').click();assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),f'Overflow: {width} {route}'
   print(f'PASS {width}px, quatro telas sem overflow horizontal')
  assert not errors,errors;print('PASS nenhum erro JavaScript durante o cenário');b.close()

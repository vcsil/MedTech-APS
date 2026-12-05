# MedTech APS — v0.4
Protótipo acadêmico privado, exclusivamente para testes com personagens e relatos inventados. Não é atendimento, triagem clínica validada nem aconselhamento médico. Não insira dados reais. A área profissional (`/profissional`) é protegida apenas por um código de demonstração (variável `MEDTECH_PRO_CODE`), não é autenticação real; o banco SQLite não é criptografado. Hospede somente com dados sintéticos. Não use Gemini em prática clínica (termos: https://aistudio.google.com/docs/terms).

## Windows: execução rápida
1. Pare a versão anterior (`Ctrl+C`). Extraia este ZIP em uma pasta nova. Abra PowerShell dentro da pasta `medtech_v04` (onde está server.py).
2. Execute `powershell -NoProfile -ExecutionPolicy Bypass -File .\iniciar.ps1` (a política vale somente para esse processo; revise o script antes). Na primeira vez, instala as dependências. Digite a chave de API apenas quando solicitada, sem compartilhá-la. Se não informar chave, funciona em modo local limitado.
3. Abra http://127.0.0.1:8000 e atualize com Ctrl+F5. Em uma mensagem bem-sucedida, o cabeçalho mostra IA conectada. A seção Auditoria do caso mostra status separado de Decision 1. Não há chave armazenada no ZIP ou na aplicação cliente.

## Alternativa manual
```
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MEDTECH_API_KEY = (Read-Host 'Chave Gemini').Trim()
$env:MEDTECH_MODEL = 'gemini-3.5-flash-lite'
$env:MEDTECH_API_BASE = 'https://generativelanguage.googleapis.com/v1beta/openai/'
$env:MEDTECH_DECISION = '1'
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8000
```
`MEDTECH_DECISION=0` desativa o classificador experimental. Mantendo o projeto gratuito, as chamadas ficam sujeitas às cotas e aos termos do Google. O Flash-Lite faz uma chamada por mensagem; o Decision 1, quando habilitado, faz outra chamada em paralelo. A API de decisão segue https://aistudio.google.com/docs/decisions-api. As duas integrações precisam de testes autenticados na sua conta. A integração Decision 1 foi implementada, mas não testada remotamente; os testes automatizados usam respostas simuladas.

## v0.4 — união das duas ramificações v0.3 (05/12/2026)
A base persistente foi reconciliada com a biblioteca Clinical Engine: SQLite, FastAPI, adaptador Flash-Lite, adaptador Decision 1 experimental, 90 referências (88 URLs distintas), manifesto de 14 módulos (somente HAS habilitado para demonstração), 12 domínios de coleta. Não se trata de RAG documental ou 14 instrumentos executáveis. As fontes da biblioteca e o relatório de origem são preservados. O código antigo de avanço obrigatório por campos não é utilizado.


**Uso de instrumentos (esclarecimento):** a hipertensão usa *coleta estruturada baseada no PCDT* (12 campos, completude de coleta, sem escore nem ponto de corte). As demais referências do catálogo (PHQ-9, EPDS, IVCF-20, Katz, GDS-15, FINDRISC-Br etc.) estão *catalogadas para expansão*: nenhum instrumento pontuado é aplicado, e nenhum foi validado clinicamente nesta demo.

- `dialogue.py` registra foco atual, pergunta pendente e perguntas já feitas. Um dado de perfil não muda automaticamente o objetivo do usuário; respostas curtas podem completar o estoque mesmo após uma interrupção. Não há confirmação obrigatória.
- `perfil_genero` é separado de condições clínicas; gestação/puerpério permanece não informado quando não explicitado, não é inferido por nome, idade ou gênero. Perguntas automáticas sobre gestação/parto/gênero foram bloqueadas nesta demonstração; aplicabilidade do módulo permanece para revisão humana. Gestação explicitamente relatada ou idade inferior a 18 anos é fora do escopo do módulo HAS adulto.
- O módulo funciona como referência opcional de coleta e revisão, não roteiro rígido. Campos ausentes e recusas permanecem como lacunas; não são completados por inferência. A lista clínica no painel mostra fontes e completude, não gravidade. Dados de terceiros não entram no perfil próprio nos exemplos testados.
- Estoque, medicamento, adesão, duração, perfil e contexto da medida são campos separados. A prioridade do card é de revisão, não triagem clínica. Sugestões são condicionais à pergunta pendente, opcionais e podem ser ocultadas. Não pressupor unidade da PA quando ausente.
- A seleção contextual combina respostas do LLM com regras para perguntas conhecidas, bloqueio de questões sensíveis automáticas e limite de repetição. Ainda há heurísticas e possibilidade de erro; não representa compreensão perfeita nem protocolo clínico validado. Não usar com pacientes reais.
- A aplicação conserva intervenção humana, plano, agendamento e seguimento simulados, correções, auditoria e exclusão dos dados. Frontend leve (~26 KB sem dependências externas).

## Mudanças preservadas da v0.3
- Corrigida a regra que tratava QUALQUER fato do tipo sintoma como alerta. Agora apenas termos explícitos configurados no texto original podem ativar alerta demonstrativo. Heurísticas são incompletas: não excluem risco, não são protocolo clínico, podem errar em linguagem ambígua. Corrimento isolado não dispara esse alerta, não significa ausência de risco. Fila diferencia alerta ativo de revisão de sintomas/pendências e acompanhamento. Medida isolada não implica aumento de gravidade.
- Alerta mantém conversa aberta, mensagem de segurança sem espera pelo chat, pausa/retomada, transferência humana, justificativa para encerrar alerta demonstrativo. Decisões do modelo não alteram alerta. Não há profissional real conectado.
- Registro não bloqueante, início/duração separado de sintoma, adesão separada de falta de remédio, correções, memória de fatos e fontes, sugestões contextuais, redirecionamento de perguntas externas. Extração com LLM e fallback limitado.
- Fila ordenada, resumo por campos, conversa original e auditoria, agendamento e plano simulados, registro de medidas. Banco SQLite em demo.sqlite3 persiste entre recargas e reinícios; use botão Apagar todos os dados para remover registros. O arquivo não é criptografado; não use dados reais nem backups com dados reais.
- Interface leve sem bibliotecas externas, campo de entrada compacto, sugestões com quebra e rolagem, listas limitadas. Sem PWA ou app nativo, sem sincronização externa, sem áudio e sem Julia 2.
- Logs de falha mostram tipo de erro/HTTP sem chave, prompt ou resposta. A interface mostra fallback em vez de fingir IA ativa.

## Testes
`python -m unittest discover -s tests -v` (usa dependências instaladas). 25 testes passaram na v0.4: 10 da base e 15 adicionais de contexto, inclusive caso do captopril, gênero, mock de LLM com pergunta inadequada, recusa, continuidade, mudança de assunto, retorno de estoque, unidade e catálogo. Teste Chromium opcional: `python tests/browser_check.py` com Playwright e Chromium instalados (variável CHROMIUM_PATH se necessário); foi executado com ponte TestClient porque acesso HTTP local direto foi bloqueado. Quatro telas em sete larguras 320–1024 px, fluxo com intervenção humana e recarga simulada; sem erros JS no cenário. Não comprova funcionamento em celular físico ou rede real. Testes de modelo são simulados. Não constitui validação clínica. Revise o código e as fontes com a equipe antes da entrega; declare o uso de IA no desenvolvimento e os componentes externos.


## v0.5 — paciente x profissional, teleconsulta simulada e hospedagem
- **Rotas separadas:** `/` (paciente: consentimento LGPD, conversa, saúde, encaminhamento e teleconsulta), `/profissional` (fila, regras acionadas, resumo, decisões, plano) e `/sala/<id>` (sala simulada). Endpoints da fila, exemplos, exclusão e biblioteca clínica exigem o código profissional (cookie assinado HttpOnly).
- **Encaminhamento explicável:** `priority.rules` e `referral` mostram as regras que levaram a teleconsulta ou presencial (alerta → presencial de urgência). É sugestão; a decisão final é do profissional.
- **Teleconsulta SIMULADA:** estados solicitada → agendada → em andamento → concluída (ou cancelada / encaminhada ao presencial), link fictício e sala sem vídeo real. Cada passo entra no registro de decisões.
- O teste de navegador opcional `tests/browser_check.py` é da v0.4 (página única) e não foi adaptado.

## Hospedagem (Docker / Render)
Variáveis de ambiente: `MEDTECH_PRO_CODE` (código do profissional; padrão `demo-aps`, **troque**), `MEDTECH_API_KEY` (chave Gemini, opcional; sem ela roda em modo local), `MEDTECH_SECRET` (opcional), `MEDTECH_DECISION` (`0` desativa), `MEDTECH_DB` (caminho do SQLite; no Docker `/data/demo.sqlite3`).
```
docker build -t medtech-aps . && docker run -p 8000:8000 -e MEDTECH_PRO_CODE=meucodigo -e MEDTECH_API_KEY=... medtech-aps
```
No Render: novo Blueprint a partir deste repositório (`render.yaml`), preencha `MEDTECH_PRO_CODE` e `MEDTECH_API_KEY` no painel. No plano gratuito o SQLite reinicia a cada deploy (aceitável: dados sintéticos).

## Evidência e limites (referências lidas em 05/12/2026)

Contexto da literatura, não evidência de eficácia desta demonstração. Nenhum resultado abaixo foi obtido com o MedTech APS, que usa apenas dados sintéticos.

- Yang et al., *Blood Pressure* 2026;35(1):2715847 (ensaio randomizado, 200 idosos hipertensos, China): gestão assistida por IA com perfil de risco "reviewed and confirmed by the management team" e escalonamento a médicos; controle pressórico 88,66% vs 64,89%. Centro único, sem cegamento.
- Yang et al., *Sci Rep* 2026;16:40579 (pré-pós, 515 hipertensos na APS): sistema que "digitizes the 2018 Chinese Hypertension Prevention and Treatment Guidelines using a knowledge graph and rule engine". Os autores afirmam que os achados "cannot establish causality and should be presented as preliminary associations".
- Torres, Wermelinger, Ferreira, *Saúde em Debate* 2025;49(145):e10070: revisão de escopo; a IA deve complementar, e não substituir, o cuidado humano, com explicabilidade e proteção de dados.
- Yi, Baik, Baek, *J Nurs Scholarsh* 2025;57:105-118; El Arab e Al Moosa, *Intensive Crit Care Nurs* 2025;89:104058; Almulihi et al., *Med Arch* 2024;78(3):198-206; Waligora, Sherwin, Soucy, *J Emerg Med* 2025;78:351-370: revisões de triagem com IA em pronto-socorro, em sua maioria de estudos retrospectivos; não são APS e não validam este sistema.

Limites: nossa priorização vem de regras, não de modelo generativo; a IA apoia resumo e hipóteses; a decisão é do profissional. Não alegamos impacto clínico, acurácia nem validação.

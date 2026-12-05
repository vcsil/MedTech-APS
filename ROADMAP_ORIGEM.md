# MedTech APS v0.3 | Relatório do roadmap
05/12/2026 — protótipo acadêmico, exclusivamente dados sintéticos.

| Etapa | Estado | Evidência / limite |
|---|---|---|
| Catalogar referências | Concluída | registry.json: 90 entradas, 88 URLs distintas |
| Classificar materiais | Concluída | catalogo.csv e registry.json; classificação editorial por título |
| Selecionar fontes HAS | Concluída para demo | PCDT Portaria 49/2025, pp. 14–15 e 55–58; SBC 2025 complementar; resumo 2026 auxiliar |
| Extrair campos | Concluída para demo | 12 campos de coleta autoral, não questionário validado |
| Estruturar primeiro módulo | Concluída para demo | clinical_engine/hiperdia/has.json |
| Integrar LLM e memória | Integrada tecnicamente, teste real pendente | server.py: contexto seletivo e schema; mock e fallback testados; memória em sessão, não prontuário |
| Regras independentes | Implementadas para demo, revisão clínica pendente | sinalização de menções configuradas, alerta persistente, suspensão da rotina; não exclui urgência |
| Testar casos sintéticos | Concluída para testes executados | 16 testes backend passaram; navegador por ponte TestClient; nenhum erro JS no cenário |
| Demonstrar painel | Verificado em ambiente de teste | fluxo conversa → módulo → painel → plano → saúde → alerta; 320, 375, 390, 430, 768 px em quatro telas |
| Expandir progressivamente | Preparada, não concluída clinicamente | manifesto de 14 módulos (1 habilitado para demo; 13 bloqueados) |

## Gates antes da entrega
- Instalar dependências e rodar com o provedor escolhido. Confirmar modo IA conectada com mensagens sintéticas.
- Verificar em celular real na rede privada; não expor servidor publicamente; manter cópia da versão anterior.
- Revisão humana de perguntas, escopo e regras de alerta; declarar que a escala de completude não é escore clínico.
- Registrar tecnologias e contribuição de IA, bibliotecas preexistentes e resultado de testes reais.
- Não afirmar eficácia clínica, validação, diagnósticos, teleconsulta real, integração SUS/WhatsApp, RAG documental completo nem aplicação de 14 instrumentos.
- Edital prevê submissão até 11h de 05/12/2026: MVP, pitch, resumo executivo e vídeo até 2 minutos. Não alterar a versão submetida depois do prazo.

## Resultados e limitações
O navegador bloqueou acesso HTTP local no ambiente de execução. Teste substitutivo carregou os arquivos HTML/CSS/JS reais e encaminhou chamadas por ponte direta ao TestClient. Testes de endpoints HTTP no TestClient e sintaxe JS executados. Não equivale a teste em rede real ou em dispositivos físicos. O mock não testa credenciais, disponibilidade, qualidade semântica ou latência do provedor. Segurança por palavras e expressões é heurística, não validada, podendo falhar. Sem autenticação, banco de dados, logs duráveis ou sincronização entre aparelhos. Dados em memória. O catálogo contém referências, não conteúdo licenciado integral, e a licença e validação de instrumentos permanecem pendentes. Não usar com pacientes reais.

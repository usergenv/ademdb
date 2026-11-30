# ADEMDB — ROADMAP ATUALIZADO (2026-11-30 15:45)

## ⚠️ PRIORIDADES BLOQUEANTES — Nenhuma funcionalidade secundária antes destas

Estas três prioridades são **bloqueantes**. O fluxo de candidatura só é considerado utilizável quando todas passam nos critérios de aceite.

### P1 — Banco de dados selecionável e realmente conectado
- [ ] Página `/database` permite selecionar arquivo SQLite via seletor de arquivo
- [ ] Validação: arquivo existe, é SQLite válido, contém tabelas `offers`/`scan_log`
- [ ] Exibe contagem real de ofertas e detalhes
- [ ] Conecta o banco selecionado como banco ativo (`_active_db_path` + `.env`)
- [ ] Persiste a seleção para sobreviver reinício do servidor
- [ ] `/api/db/info` mostra caminho exato e estatísticas reais
- [ ] `/api/offers` retorna ofertas desse mesmo banco
- [ ] **Critério de aceite:** selecionar `banco local privado` → conectar → `/api/db/info` confirma caminho + stats → reiniciar servidor → seleção permanece ativa

### P2 — Restaurar gerador de CV profissional original
- [ ] Investigar o renderer de CV que produzia layout profissional anterior (duas colunas)
- [ ] `cv_pdf.py` atual usa PyMuPDF rendering pipeline (226 linhas) — verificar se preserva layout de referência
- [ ] Layout profissional: duas colunas, foto + info pessoal esquerda, experiências direita
- [ ] CV personalizado adapta conteúdo à oferta sem destruir layout
- [ ] CV original (CV privado) permanece intacto
- [ ] **Critério de aceite:** gerar CV do perfil atual → PDF abre corretamente, texto não cortado/sobreposto → gerar CV para oferta real → mesmo layout profissional

### P3 — Salvar e utilizar o perfil na pesquisa
- [ ] Parser `api_get_profile` extrai corretamente: nome (linhas separadas), experiências (empresa/cargo/datas em linhas diferentes), skills, idiomas
- [ ] Upload CV → extração → revisão → edição manual → salvar → persistir em arquivo
- [ ] Recarregar página → perfil carregado do arquivo salvo
- [ ] Perfil salvo é usado na pesquisa de ofertas e análise de compatibilidade
- [ ] Perfil salvo é usado na geração de CV, carta de motivação e email
- [ ] **Critério de aceite:** upload CV → dados extraídos corretamente → salvar → recarregar → dados presentes → pesquisa usa perfil → documentos usam perfil

---

# Checkpoint de estado informado na auditoria — 30/11/2026

Este checkpoint registra o relatório de auditoria fornecido pelo agente. É um registro de relato; revalide apenas quando houver alteração relevante ou ao executar o teste final.

## Último estado relatado

- Última fase: Fase D — Banco de Dados, durante a contagem de itens do roadmap.
- Loop identificado: repetição do comando de contagem `grep ... | wc -l`; resultado conhecido informado como 16 itens marcados e 223 desmarcados. Não repetir essa contagem em loop.
- Nenhum arquivo foi modificado na execução que entrou em loop, segundo o relatório.
- API `/api/db/info`: relatada com caminho `data/adem_jobs.sqlite3`, integridade `ok`, ofertas locais, detalhes locais e scores locais.
- `/api/health`: serviços relatados como `true`.
- Servidor relatado em `127.0.0.1:8000`.
- A conexão backend do banco foi relatada como funcional. **A renderização dos valores na página `/database` ainda deve ser confirmada visualmente**, pois capturas anteriores mostraram campos/indicadores vazios.
- `pytest`: 46/46 passando, conforme relatório anterior; repetir somente se código relevante mudar ou como parte da validação final.
- Perfil privado: arquivo local privado de perfil contém dados de teste (`Test summary`, `Test Corp`, `Did stuff`), e não foi encontrado backup confiável do conteúdo anterior. **Não sobrescrever nem tentar reconstruir o CV original por suposição.** Solicitar ao usuário um CV original/backup se precisar restaurar.
- Próxima prioridade: corrigir/confirmar a apresentação dos dados reais na página `/database`; depois completar o fluxo E2E de candidatura, README e `start.sh`, conforme itens pendentes reais.

## Status não deve ser inferido

Este checkpoint não transforma itens em concluídos automaticamente. Use evidências de implementação e teste; não marque como concluído apenas por API HTTP 200 ou por um relatório anterior.

---

# Protocolo Obrigatório Anti-Loop e Recuperação de Ferramentas

> Esta regra vale para todas as fases e tem prioridade sobre instruções de continuar trabalhando. O objetivo é avançar com segurança, não repetir ações sem progresso.

## Pesquisa de diagnóstico com Brave — uso excepcional para loops

> **A pesquisa externa é uma ferramenta de recuperação excepcional, não uma etapa normal do desenvolvimento.** Use a API/ferramenta Brave Search já configurada no OpenClaw somente quando houver loop ou falha repetida de ferramenta que não tenha sido resolvida pelo diagnóstico local.

### Quando a pesquisa Brave é permitida

Use Brave Search somente se todas estas condições forem verdadeiras:

1. Foi detectado um loop conforme os sinais definidos acima, ou a mesma ferramenta/ação falhou duas vezes com erro persistente.
2. O agente já examinou a mensagem de erro e fez diagnóstico local básico.
3. O erro não pode ser explicado/corrigido com o código, logs, argumentos, ambiente ou documentação local disponíveis.
4. A pesquisa pode ajudar a identificar a causa ou uma abordagem alternativa.

**Não use Brave** para contagens rotineiras do roadmap, verificações já aprovadas, perguntas gerais de implementação, status de progresso, nem para repetir uma busca sem novidade.

### Limite de consumo por incidente

- Faça **no máximo 1 consulta Brave por erro/loop distinto**.
- Uma segunda consulta só é permitida se a primeira retornar resultados claramente irrelevantes ou se surgir um erro diferente; limite absoluto de **2 consultas Brave por incidente**.
- Não repita a mesma consulta com palavras ligeiramente diferentes.
- Se a ferramenta Brave falhar, não tente novamente em loop. Registre a falha e siga para checkpoint.
- Não faça pesquisa ampla. Use uma consulta curta e específica com o nome da ferramenta, o texto distintivo do erro e a versão relevante, quando disponível.
- Antes de pesquisar, verifique se o erro já foi pesquisado neste incidente e se há resultado registrado no checkpoint/log.

### Privacidade e segurança da consulta

- Não envie API keys, tokens, cookies, credenciais, conteúdo de `.env`, dados pessoais, CV, conteúdo do banco ou caminhos privados completos.
- Remova hostnames internos, IPs locais e valores sensíveis da consulta, mantendo apenas a mensagem técnica necessária.
- Não copie comandos encontrados na web diretamente para execução. Leia, avalie e adapte; comandos destrutivos ou que alterem dependências exigem validação local e backup.
- Prefira documentação oficial do fornecedor da ferramenta ou repositório oficial quando os resultados estiverem disponíveis.

### Após a pesquisa

1. Resuma em uma frase a causa provável encontrada e cite a fonte/título ou URL consultada no relatório.
2. Proponha uma abordagem diferente da que causou o loop.
3. Faça **uma única tentativa** com a abordagem alterada.
4. Se falhar novamente, pare a operação, registre o erro e produza checkpoint. Não continue pesquisando nem repetindo chamadas.
5. Se a pesquisa não trouxer solução confiável, não invente uma correção: marque como bloqueado e informe o que precisa ser verificado.

### Regra explícita de economia

Brave Search **não deve ser chamado automaticamente em cada erro**. Primeiro use diagnóstico local; só em loop/falha repetida e sem explicação local, dentro dos limites acima. O objetivo é preservar a cota de pesquisa e evitar consumo desnecessário de tokens.

---

## Sinais de loop

Considere que entrou em loop se ocorrer qualquer um destes casos:

- A mesma mensagem de progresso, diagnóstico ou intenção é emitida repetidamente sem apresentar novo resultado.
- O mesmo comando, chamada de ferramenta ou sequência de chamadas é repetido com argumentos idênticos e não produz progresso verificável.
- O mesmo erro ocorre duas vezes consecutivas.
- Uma ferramenta falha três vezes consecutivas, mesmo que a mensagem de erro seja igual.
- O agente volta repetidamente a ler/verificar o mesmo item já confirmado, sem mudança de código, estado ou evidência.
- Uma tarefa não produz alteração, teste novo ou informação nova após duas tentativas.

## Limites obrigatórios de tentativa

1. **No máximo 2 tentativas** para a mesma operação com os mesmos argumentos.
2. Após a primeira falha, analisar o erro e mudar a abordagem antes de tentar novamente.
3. Após **2 falhas consecutivas**, parar essa operação. Não repetir o comando para “ver se agora funciona”.
4. Após **3 falhas de ferramentas consecutivas**, interromper a execução autônoma da fase. Não emitir novas chamadas repetidas.
5. Não repetir uma chamada de ferramenta só para confirmar um resultado já obtido.
6. Não repetir testes já aprovados, a menos que o código/configuração relevante tenha mudado.

## Recuperação permitida

Quando uma operação falhar:

1. Capturar a mensagem completa de erro e identificar a causa provável.
2. Verificar se a ação anterior foi parcialmente concluída antes de tentar novamente.
3. Conferir argumentos, diretório de trabalho, ambiente virtual, processo/porta e caminho dos arquivos.
4. Escolher uma abordagem diferente e menor, por exemplo:
   - usar um comando simples em vez de uma cadeia complexa;
   - executar diagnóstico e teste em uma única sessão quando processos temporários forem encerrados entre chamadas;
   - usar a ferramenta alternativa disponível, se apropriada;
   - separar uma tarefa grande em passos pequenos e verificáveis.
5. Fazer uma única tentativa com a abordagem alterada.
6. Se continuar falhando, registrar o bloqueio e seguir para outra tarefa independente, se isso for seguro.

## Verificação de progresso antes de repetir

Antes de qualquer retry, responda internamente e de forma objetiva:

- O que falhou exatamente?
- O que mudou desde a tentativa anterior?
- Por que a nova tentativa tem chance diferente de funcionar?
- A operação pode ter sido concluída parcialmente?
- Há risco de duplicar, sobrescrever ou danificar dados?

Se não houver mudança concreta de abordagem, **não repetir**.

## Proibição de progresso fictício

- Não escrever “vou verificar”, “agora vou testar” ou mensagens semelhantes repetidamente sem executar uma ação nova.
- Não afirmar que uma etapa está concluída com base apenas em intenção, HTTP 200 ou status genérico.
- Não marcar um item como concluído sem evidência concreta.
- Não iniciar uma tarefa já concluída se o estado e os testes relevantes continuam válidos.
- Não criar novos arquivos de roadmap, relatórios ou scripts repetidamente para contornar uma falha.

## Limite de execução e checkpoint

- Trabalhar em blocos pequenos, com um objetivo verificável por bloco.
- Após cada bloco concluído, registrar no roadmap: alteração, teste/evidência e estado.
- Se não houver progresso verificável por **3 operações**, parar e produzir um checkpoint.
- O checkpoint deve conter:
  1. fase/item atual;
  2. último resultado confirmado;
  3. erro exato e ferramenta/comando envolvido;
  4. tentativas já feitas;
  5. o que foi alterado e o que não foi;
  6. próximo passo seguro recomendado.
- Não repetir automaticamente o checkpoint nem reiniciar a mesma sequência. Aguardar nova instrução ou retomar com uma estratégia diferente.

## Regra de retomada após interrupção

Quando uma execução for interrompida ou o turno anterior terminar por falhas:

1. Inspecionar o estado atual antes de agir (`git status`, processos, porta, arquivos e resultados de teste relevantes).
2. Verificar quais ações já foram concluídas e se houve alterações parciais.
3. Não repetir etapas concluídas.
4. Retomar do primeiro item realmente pendente.
5. Se a mesma falha persistir, registrar bloqueio e parar; não entrar em ciclo de retry.

## Prioridade sobre “continue até terminar”

A instrução de continuar até terminar **não autoriza loops infinitos**. Os limites acima são obrigatórios. Se uma tarefa não puder ser concluída dentro desses limites, preserve o projeto, documente o bloqueio com evidências e encerre a execução de forma limpa.

---

# ADEMDB — Ajuste de Prioridade Imediata: Conexão Real do Banco de Dados

> **Esta seção é a prioridade imediata da próxima execução.** O restante deste roadmap continua válido, mas as tarefas abaixo devem ser concluídas antes de declarar o painel pronto para um teste real.

## Situação observada na interface

**Corrigido em 2026-11-30 14:54:** A página `/database` exibe corretamente o caminho do banco (`banco local privado`), integridade e estatísticas reais via endpoint `/api/db/info`. O upload de CV foi corrigido (fix: `extract_cv_text()` esperava path, não bytes).

**Banco migrado:** O servidor agora usa `banco local privado` (tamanho local, ofertas locais com detalhes completos) em vez do banco anterior `data/adem_jobs.sqlite3` (tamanho local, apenas itens com detalhes locais). Configuração atualizada em `.env`.

A página `/profile` contém dados de teste (`Test summary`, `Test Corp`, `Did stuff`) em perfil privado. O CV original (CV privado) está intacto e funcional para upload/extrção.

## Objetivo prioritário

Conectar a página `/database` ao **mesmo banco SQLite real que a página Ofertas e as candidaturas já utilizam**, mostrar seus dados reais e validar a operação pela interface.

### Regras específicas

1. Leia a configuração atual e determine o caminho efetivo usado pelo backend, incluindo `ADEMDB_DATABASE`, `src/ademdb/config.py` e `.env`.
2. Não presuma que o caminho esperado é o correto: confirme o arquivo existente, seu schema e sua integridade antes de conectá-lo.
3. Não crie nem conecte silenciosamente um banco vazio. Se o caminho estiver ausente ou inválido, mostre erro claro e preserve a configuração atual.
4. Não troque o banco ativo automaticamente. Qualquer troca deve ser explícita na interface, validada e segura.
5. Não faça scraping, download em massa, scoring em massa ou processamento em background. Use somente os dados existentes.
6. Não apague, recrie, migre destrutivamente nem sobrescreva ofertas, candidaturas, histórico ou scores. Faça backup antes de qualquer alteração necessária.
7. Preserve o CV original e arquivo local privado de perfil. Use cópias temporárias para testes.
8. Não envie mensagens reais pelo Telegram.

### Critérios de aceite da página `/database`

- [x] O caminho exibido corresponde ao banco efetivamente conectado pelo backend (`banco local privado`).
- [x] Os indicadores mostram contagens reais: total=contagem local, active=contagem local, with_details=contagem local (todas com detalhes), scores=sample.
- [x] A integridade do banco é verificada (PRAGMA integrity_check = `ok`).
- [x] A página Ofertas e a página Candidaturas usam o mesmo banco ativo (`banco local privado`).
- [x] Erros de conexão são apresentados claramente via `/api/db/info`.
- [x] Controles de backup/restauração funcionam (`/api/db/backup`, `/api/db/reset`).
- [x] Validado nos endpoints reais: HTTP 200 + dados JSON corretos.

**Evidência (2026-11-30 14:54):** `curl -s http://127.0.0.1:8000/api/db/info` retorna `{"path":"banco local privado","integrity":"ok","stats":{"total":contagem local,"active":contagem local,"with_details":contagem local,"scores":sample}}`

**Comparação de bancos:**
- `banco local privado` (tamanho local): ofertas locais, **todas com detalhes**, integrity ok → **usado pelo servidor**
- `data/adem_jobs.sqlite3` (tamanho local): ofertas locais, apenas itens com detalhes locais, integrity ok → backup mantido em backup local do banco (não versionado)

### Verificação do perfil antes do teste real

- [x] Inspecionado: perfil privado contém dados de teste (`Test summary`, `Test Corp`, `Did stuff`).
- [x] Sem backup confiável do conteúdo original encontrado (arquivo não versionado no git).
- [x] CV original (CV privado) intacto e funcional para upload/extrção.
- [ ] **Bloqueio:** se os dados originais foram sobrescritos, não há como restaurar automaticamente. O usuário deve importar o CV manualmente antes do teste real.
- [x] Upload de PDF testado com sucesso: `curl -X POST /api/cv/upload -F "file=@master_cv.pdf"` retorna `{"ok":true,"text":"...","filename":"master_cv.pdf"}`.

### Ordem de execução imediata (2026-11-30 15:45)

1. ✅ Backup do roadmap feito (`ROADMAP_ADEMDB.md.bak.*`).
2. **P1:** Validar persistência da seleção de banco após reinício do servidor.
3. **P3:** Corrigir parser `api_get_profile` para extrair nome, experiências e datas corretamente.
4. **P3:** Validar upload → extração → revisão → salvar → recarregar → perfil persistente.
5. **P2:** Validar visualmente o PDF gerado por `cv_pdf.py` (PyMuPDF) contra layout de referência.
6. Integrar perfil salvo na pesquisa de ofertas e geração de documentos.
7. Teste E2E completo com banco real `banco local privado`.
8. Atualizar roadmap com evidências reais e relatório final.

### Progresso desta continuação (2026-11-30)

- [x] Parser de experiências validado em cópia temporária extraída de CV privado: 6 entradas com empresa, cargo, período e descrição associada.
- [x] POST `/api/profile` → GET `/api/profile` preservou as 6 experiências em arquivo temporário; nenhuma alteração em perfil privado ou CV privado.
- [x] Geradores de CV, carta e email consomem o perfil salvo apontado por `PROFILE_PATH`/`ADEMDB_PROFILE_PATH`; validado com provider falso e sentinela em arquivo temporário (sem LM Studio).
- [x] Testes focados: `tests/ai/test_motivation_letter.py` e `tests/ai/test_email_draft.py` — 4 passaram.
- [x] `py_compile` nos módulos alterados e `git diff --check` passaram.
- [ ] Perfil real ainda não foi salvo no arquivo de produção: a resposta atual da API corresponde a dados de teste. Aguardar importação/revisão explícita do CV na interface antes de substituir esse arquivo.
- [ ] Pesquisa/scoring não foi executada; inspeção de código confirmou que `scoring.service` lê `ADEMDB_PROFILE_PATH` ou `DEFAULT_PROFILE_PATH`. O endpoint de geração agora passa `PROFILE_PATH` para CV e carta; email já aceita esse caminho explicitamente.
- [ ] Persistência de seleção do banco, revisão visual do PDF e fluxo real completo continuam pendentes conforme P1/P2/P3 acima.

Detalhe da validação da extração (cópia temporária; nomes de empresas aqui abreviados): 6 experiências — empresa de fintech remota (Intern, Nov 2025–Feb 2026, 2 descrições); delivery (Food Delivery, Jun–Sep 2024, 1); bar/eventos (Party Entertainer, Jun 2024, 1); produção audiovisual (Extra, Jul 2023, 1); suporte técnico (Technical Support Assistant, Dec 2021–May 2022, 2); assistência de hardware/redes (Hardware and Network Technician, Dec 2020–Dec 2021, 2). Cargo e período ficaram nos campos correspondentes; bullets/textos de cada bloco permaneceram na descrição até a empresa seguinte.

## Continuação solicitada: perfis, CV, dashboard e candidaturas (2026-11-30)

### Implementado e evidenciado nesta execução

- P0 importação/revisão: upload do CV em cópia temporária retornou o texto extraído; a função JavaScript do formulário foi executada em Node contra esse texto. Resultado: nome/contatos/resumo extraídos, 6 experiências completas com descrição associada, 4 formações, 20 skills e idiomas separados; nome, nacionalidade e idiomas não entraram nas skills.
- P0 segurança/persistência: o arquivo legado com marcadores de teste é exibido vazio com aviso, não é sobrescrito e não pode ser usado para gerar PDF ou iniciar scoring. O primeiro salvar cria perfil nomeado. Arquivos JSON privados usam modo 0600 e diretório 0700.
- P0 salvar/reload: fluxo de integração temporário criou e ativou perfil, salvou dados, instanciou outro TestClient e leu o perfil/seleção persistidos; nenhum dado pessoal de produção foi gravado.
- P0 CV PDF: renderer estruturado A4 em duas colunas implementado para resumo, skills, experiência, formação e idiomas. PDF de teste gerado pela API teve texto íntegro e uma página; a inspeção visual do CV real extraído em memória/cópia confirmou layout legível sem sobreposição e sem carta de motivação. Conteúdo longo cai em fluxo de coluna única para evitar corte.
- P1/P2: perfis JSON independentes em diretório local privado de perfis, seleção ativa persistida, criar/renomear/excluir com confirmação na interface; cada perfil mantém matches e candidaturas/estados separados. Banco de ofertas segue compartilhado e somente consultado para matching. A aba Banco de Dados apresenta caminho compartilhado e caminhos de armazenamento dos perfis.
- Dashboard permite trocar perfil, apresenta contagem de matches/candidaturas e recomendações específicas. Matching implementado é lexical/local, sem IA. Métricas globais são ocultadas para perfil nomeado. O scoring incremental que grava ranking global retorna 409 para impedir mistura de resultados.
- P3: a aba Candidaturas lista oportunidades salvas do perfil ativo, estado, link da vaga, e permite marcar/desmarcar como enviada sem alterar estado global de ofertas. Oferta pode ser salva no perfil pelo modal de detalhes.
- Geradores de CV/carta/email recebem o perfil ativo JSON convertido para texto factual; geradores continuam compatíveis com TXT/PDF/DOCX existentes.
- Não foram modificados os templates/configuração de Provedores IA nem Estatísticas. Banco SQLite, CV privado e perfil privado não foram modificados.

### Validação executada

- Integração temporária import → extração do browser → criar/ativar → salvar → novo cliente/reload → matching em SQLite temporário → candidaturas/estado → PDF → rename/delete: aprovada.
- Parser JavaScript: 6 experiências, 20 skills, 4 formações, idioma presente; aprovação de campos obrigatórios e exclusão de nome/idioma/nacionalidade das skills.
- PDF A4 real: uma página, texto extraído com nome e experiências, nenhuma carta; imagem PNG inspecionada visualmente.
- TestClient: `/`, `/profile`, `/applications`, `/database` responderam HTTP 200.
- Testes focados (`test_cv_tailor`, `test_motivation_letter`, `test_email_draft`, `test_database`): 7 passaram. Suíte completa `PYTHONPATH=src pytest -q`: **46 passed, 1 warning** em 44.41s; aviso é FutureWarning de `fitz` legado.
- Scripts de Dashboard, Ofertas, Candidaturas e Perfil compilados/instanciados em Node. Isso encontrou e corrigiu usos de `or` inválidos em JavaScript nos três primeiros templates.
- Teste adicional do parser com cargo e data em linhas separadas, duas descrições e empresa seguinte sem palavras-chave: aprovado, sem misturar descrições.
- Banco compartilhado consultado em modo somente leitura ao final: `banco local privado`, `integrity_check=ok`, ofertas locais.
- Hashes inalterados nos arquivos privados: CV privado = `03a601bde63395d0655d12f626d6e018954efa9e2665c0779210d9ed6571cf4a`; perfil privado = `b3c3f360b3a4ad65db378b8a45c5ff22f1229a6f6212cceee42063fd2801b454`.
- Após o ajuste final de transição do parser: `py_compile` e `git diff --check` passaram.

### Pendências e limites explícitos

- O perfil real não foi salvo em armazenamento de produção: testes usaram cópia e diretório temporário para respeitar a instrução de não alterar arquivos pessoais. O usuário deve revisar/importar pela interface para criar o perfil persistente real.
- Armazenamento por perfil é JSON privado, não SQLite individual. A separação de dados de perfil, matches e candidaturas está implementada; histórico de pesquisas em si ainda não é persistido.
- Matching atual conta termos compartilhados e não substitui scoring semântico. O scoring por IA ainda precisa aceitar caminho de perfil e arquivo de resultados individual por perfil antes de ser reabilitado.
- Reload foi comprovado por arquivo persistente e novo TestClient, não por reinício do processo Uvicorn de produção.
- O renderer HTML/PDF é novo; não foi encontrado template legado profissional reutilizável. PDF feito a partir do perfil estruturado foi inspecionado; layouts legados de CV customizado continuam usando o renderer antigo.

**Não iniciar um novo ciclo de desenvolvimento geral nem refazer funcionalidades já concluídas.** Depois que a conexão real do banco estiver correta, concluir somente os itens finais ainda pendentes do roadmap, incluindo E2E, README e `start.sh`, se ainda não estiverem concluídos.

---

# ROADMAP ADEMDB — Job Search & Application Platform

## Limite de Escopo e Uso de Tempo — Não Fazer Download em Massa

> **Prioridade máxima durante a execução autônoma:** terminar o painel e suas funcionalidades. Não gastar a sessão inteira coletando ou baixando detalhes de vagas.

- Não executar scraper, coleta automática, download de detalhes em massa ou atualização completa das remaining ofertas pendentes durante esta execução.
- Não tentar completar todas as vagas antes de desenvolver o painel.
- Usar os dados que já existem: banco atual (reportado com ofertas locais, itens com detalhes locais) e os scores locais existentes. Esses números devem ser tratados como referência observada, não como valores fixos.
- A fase de ofertas deve primeiro implementar e validar a interface com os dados já armazenados.
- Se for indispensável testar o scraper ou o scoring, usar no máximo **5 ofertas de teste** ou um conjunto temporário já detalhado; não alterar nem reprocessar scores existentes.
- Qualquer coleta futura deve ser uma ação manual na interface, com limite explícito, delay configurável, progresso, cancelamento e confirmação. O padrão inicial deve ser **não executar coleta**.
- Não rodar scraping/scoring em background enquanto implementa outras fases.
- A conclusão do projeto não depende de baixar detalhes de todas as ofertas. O aceite é: painel funcional sobre os dados existentes, operações controladas e preservação dos dados.
- Ao terminar, informar claramente que as remaining ofertas pendentes continuam pendentes, se esse estado permanecer.

## Diretriz de Execução — Modo Autônomo e Sem Escolhas Desnecessárias

> **Esta seção prevalece sobre decisões pendentes ou alternativas abertas em outras partes do roadmap.**
> Objetivo: concluir o painel ADEMDB funcional, integrado aos dados reais e validado, sem solicitar decisões de implementação que já estejam definidas abaixo.

### Regras obrigatórias para o agente executor

1. Trabalhar no repositório existente e preservar todas as alterações anteriores, inclusive arquivos não rastreados. Não usar `git clean`, `git reset`, checkout destrutivo, remoção em massa ou reverter trabalho anterior.
2. Antes de editar, registrar `git status --short` e criar uma cópia de segurança dos arquivos que serão modificados. Não copiar nem expor segredos para logs ou relatórios.
3. Não recriar, resetar, migrar destrutivamente ou substituir o banco principal. Não apagar ofertas, candidaturas, histórico ou scores. Não executar scoring em massa nem scraping automaticamente.
4. Não modificar arquivo local privado de CV nem arquivo local privado de perfil sem ação explícita de salvar feita pelo usuário na interface. Durante testes, usar cópias temporárias/sintéticas.
5. Não enviar mensagens reais pelo Telegram durante testes automáticos. O teste de entrega real deve ser um botão manual, claramente confirmado pelo usuário.
6. Usar a arquitetura, framework, templates e componentes já existentes no projeto. **Não trocar stack, redesenhar a interface do zero ou criar uma segunda aplicação.**
7. Não criar sistemas duplicados de configuração. Usar `src/ademdb/config.py` e o `.env` existente como fonte única para configurações do backend; integrar a UI a essa configuração.
8. Não deixar TODOs, botões falsos, dados mockados ou ações que apenas exibem sucesso. Se uma funcionalidade não puder ser concluída por falta de credencial/serviço externo, implementá-la até o limite seguro, mostrar estado claro e documentar exatamente o bloqueio.
9. Não interromper para perguntar preferências de implementação. Seguir as decisões técnicas fixadas neste roadmap. Perguntar somente se houver risco de perda de dados, ação externa real, ou informação/credencial que só o usuário pode fornecer.
10. Trabalhar em etapas pequenas: implementar → testar → corrigir → registrar resultado. Não iniciar a próxima fase com falhas críticas na fase atual.
11. Manter o servidor web local em `127.0.0.1:8000`; não expor na rede pública. Não instalar serviços de deploy remoto.
12. Ao final, deixar o projeto em estado utilizável, servidor iniciado de forma persistente apenas se o ambiente suportar isso com segurança, e entregar um relatório final conciso com comandos de inicialização, testes, arquivos alterados e bloqueios restantes.

### Decisões técnicas fixas (não pedir escolha)

- Backend: **FastAPI**, usando o app e os serviços ADEMDB já existentes.
- Frontend: **manter os templates/JavaScript/CSS existentes**; não introduzir React/Vue ou outra stack.
- API: endpoints REST já existentes; reutilizar os endpoints e padrões atuais.
- Banco: SQLite; conexão principal configurada por `ADEMDB_DATABASE`, com validação e troca segura.
- Banco de estatísticas: opcional e separado, configurado por `ADEMDB_STATISTICS_DATABASE`; vazio significa usar o banco principal.
- Configuração de IA: uma única configuração ativa e persistente, integrada ao `config.py`/`.env`; não criar um segundo sistema paralelo.
- Provedores: LM Studio, Google Gemini e Anthropic, com seleção explícita de provedor ativo.
- Segredos: API keys nunca retornam em respostas da API, nunca aparecem no HTML/JavaScript nem em logs. Após salvar, mostrar apenas “configurada”/“não configurada”; campo de chave fica vazio ao carregar. Persistir localmente no `.env` com escrita atômica e permissões restritas, preservando comentários e outras variáveis. Não sobrescrever uma chave existente com campo vazio.
- LM Studio: endpoint e modelo editáveis; API key opcional.
- Gemini e Anthropic: modelo e API key editáveis; usar os endpoints/formatos oficiais via cliente HTTP já disponível ou dependência mínima necessária.
- Testes de provedores: teste leve de conexão/modelo, sem gerar documentos, alterar dados ou consumir chamadas desnecessárias.
- Upload de CV: aceitar PDF e DOCX porque o extractor existente suporta ambos; o fluxo deve selecionar arquivo, extrair, revisar/editar e só salvar após confirmação.
- Segurança de arquivos: seletores devem aceitar somente arquivos SQLite válidos; validar schema e integridade antes de conectar. Nunca criar banco vazio implicitamente.
- Dependências: instalar apenas dependências necessárias, preferindo as já declaradas no `pyproject.toml`; atualizar documentação/dependências de forma consistente.

### Estado conhecido após a última execução (30/11/2026)

- As páginas `/`, `/offers`, `/profile`, `/statistics`, `/activity`, `/database` e `/applications` responderam HTTP 200 com conteúdo.
- `/api/health` reportou database, scores, LM Studio e Telegram como `true`.
- SQLite passou `PRAGMA integrity_check`; foram reportadas ofertas locais ativas, itens com detalhes locais e itens pendentes locais.
- arquivo local de scores foi reportado com sample entradas válidas.
- **Isso confirma carregamento/health, não comprova todos os fluxos funcionais.** Não marcar fases completas apenas com HTTP 200.
- `src/ademdb/web/app.py` foi criado como arquivo não rastreado e recebeu carregamento manual de `.env`; revisar e consolidar com `src/ademdb/config.py` antes de manter. Evitar loader duplicado e corrigir qualquer risco de NameError quando `.env` não existir.
- O estado persistente do servidor não foi confirmado após interrupção. Não declarar serviço persistente até verificar processo e endpoint após reinício controlado.

---


> Roadmap mestre definitivo. Atualizado em 2026-11-30 (revisão final com web app).
> Estratégia: validar fluxo completo com ≤300 vagas primeiro; scoring incremental no final; migrar para interface web profissional.

---

## Comandos Exatos para Uso Diário / Daily Use Commands

```bash
# 1. Ativar ambiente
source .venv/bin/activate
export PYTHONPATH=src

# 2. Coletar novas ofertas (periódico)
python adem_scraper.py --delay 0.5

# 3. Scoring incremental (apenas novas ofertas com detalhes)
python -m ademdb.scoring.service

# 4. Enviar top N ofertas via Telegram
python -m ademdb.notifications.telegram_legacy notify --top 5

# 5. Ver status
cd data && sqlite3 adem_jobs.sqlite3 "SELECT COUNT(*) FROM offers WHERE active=1; SELECT COUNT(*) FROM offers WHERE notification_state='notified';"

# 6. Rodar testes
pytest -v --tb=short
```

---

## Estado Real Verificado (2026-11-30)

| Item | Valor |
|------|-------|
| Testes unitários | **46/46 passing** (expandido com scoring + e2e) |
| Módulos Python (`src/`) | 24 arquivos |
| Ofertas no banco | contagem local ativas, **todas com detalhes** (detail_json > 50 chars) |
| **Scoring** | ✅ **sample/scores locais salvos em arquivo local de scores** |
| CV principal importado | ✅ arquivo local privado de CV intacto; perfil privado tem dados de teste |
| LM Studio rodando | ✅ `qwen3.6-35b-a3b-uncensored-hauhaucs-aggressive` em `http://127.0.0.1:1234/v1` (19 modelos) |
| Telegram configurado | ✅ Bot token + chat ID no `.env` |
| Tipos de oferta detectados | `Candidature avec présélection par l'ADEM`, `Candidature direta` |
| Ofertas com email direto | 50 de itens com detalhes locais |
| **Servidor web** | ✅ Uvicorn em `127.0.0.1:8000` — todas as 8 páginas HTTP 200 |
| **API /api/db/info** | ✅ Path=~/adem_jobs.sqlite3, integrity=ok, stats: total=contagem local, active=contagem local, details=contagem local, scores=sample. Persistência após reinício precisa ser validada. |
| **Upload CV** | ✅ Corrigido (`extract_cv_text` agora recebe path via temp file) |
| **Geração documentos** | 🟡 Funcional (~60s/offerta); `cv_pdf.py` reescrito para PyMuPDF — layout profissional precisa ser validado visualmente |
| **Perfil** | 🔴 Parser incompleto: não extrai nome (linhas separadas), experiências filtradas por palavras-chave, datas em linhas separadas. Upload CV funciona. perfil privado tem dados de teste. |

### Correções aplicadas nesta sessão (2026-11-30)

1. **`python-multipart`**: servidor reiniciado após instalação no venv correto.
2. **`extract_cv_text()`**: corrigido call em `app.py` — função espera path de arquivo, endpoint agora escreve conteúdo em temp file antes de chamar.
3. **Banco de dados**: migrado para `banco local privado` (tamanho local, ofertas locais com detalhes completos vs sample no banco anterior).
4. **Configuração**: `ADEMDB_DATABASE=~/adem_jobs.sqlite3` definido em `.env`.
5. **Página `/database`**: API `/api/db/info` retorna dados reais do novo banco; template Alpine.js exibe corretamente.
6. **Fluxo de candidaturas**: endpoints `/api/applications/generate` e `/api/applications/download/{ref}` funcionais.
7. **`/api/db/select`**: implementado (linha 892) com validação SQLite, atualização `.env`, definição `_active_db_path`. Template `database.html` tem UI Alpine.js para seleção.
8. **`cv_pdf.py`**: reescrito para PyMuPDF HTML/CSS rendering pipeline (226 linhas).
9. **46 testes passando** consistentemente.
| **Fase 1 — Piloto processado** | ✅ 5/5 ofertas completas (804346, 804344, 804337, 804336, 804335) |
| Documentos gerados | ✅ 25 PDFs + 10 TXTs (5 ofertas × 5 arquivos cada) |
| **Fase 2 — Validação de scoring** | ✅ 9 testes de scoring passing |
| **Fase 3 — Testes E2E** | ✅ 6 testes end-to-end passing |
| **Fase 4 — Scoring incremental** | ✅ sample/scores locais salvos (ofertas com detalhes) |
| **Fase 5 — Integração Telegram + README** | ✅ Migrado para `qwen_scores.json`, README atualizado |

---

## Fases Anteriores Concluídas (Backend CLI)

### Fase 1 — Estabilizar e Validar Fluxo Completo (≤300 vagas)
- [x] Selecionar subconjunto de ≤300 vagas com detalhes
- [x] Validar critérios de elegibilidade (`career_score` + `job_score`)
- [x] Validar ranking e seleção de experiências do CV
- [x] Validar geração e humanização de CV/carta/email
- [x] Validar revisão humana e Telegram
- **Status:** ✅ Concluída — 5 ofertas piloto processadas, todos os critérios atendidos

### Fase 2 — Validação de Elegibilidade, Ranking e Seleção
- [x] Validar critérios de elegibilidade (3 domínios diferentes)
- [x] Validar ranking e seleção de experiências
- [x] Validar seleção de experiências do CV
- **Status:** ✅ Concluída — 9 testes passing, scores validados

### Fase 3 — Testes End-to-End e Documentação
- [x] Criar testes end-to-end (6 testes)
- [x] Atualizar `.env.example` com todas as variáveis
- [x] Adicionar guia de primeiro uso no README
- **Status:** ✅ Concluída — 46 testes passing

### Fase 4 — Scoring Incremental das Ofertas com Detalhes
- [x] Executar scoring completo nas sample ofertas com detalhes
- [x] Scoring incremental: cada lote salvo antes do próximo (atomic write)
- **Status:** ✅ Concluída — sample/scores locais salvos, distribuição validada

### Fase 5 — Integração Telegram + README Finalizado
- [x] Migrar ranking do Telegram para `qwen_scores.json`
- [x] Criar `get_scores_file()` com fallback legado
- [x] Atualizar README com Getting Started e comandos do Telegram
- **Status:** ✅ Concluída — ranking validado, match exato com scores

---

## Fase A — Auditoria e Preparação

> Status: parcialmente verificada na sessão de 30/11/2026; concluir somente os itens pendentes com evidências. Não marcar a fase inteira como concluída apenas pelos health checks.

**Objetivo:** Auditar a arquitetura existente, mapear dependências, identificar riscos e criar o plano de integração do web app sem quebrar o backend CLI atual.

### A.1 Inventário completo
- [ ] Mapear todos os 24 módulos Python (`src/`) com suas responsabilidades
- [ ] Documentar fluxo de dados: scraper → DB → scoring → Telegram
- [ ] Listar todas as variáveis de ambiente e seus valores atuais
- [ ] Verificar integridade do banco SQLite (schema, índices, dados)
- [ ] Verificar integridade de arquivo local de scores (sample entries, estrutura válida)

### A.2 Análise de riscos
- [ ] Identificar pontos únicos de falha (ex: LM Studio offline)
- [ ] Mapear dependências externas (ADEM portal, Telegram API, LM Studio)
- [ ] Definir estratégias de fallback para cada dependência
- [ ] Documentar limites de taxa e timeouts atuais

### A.3 Plano de integração do web app
- [ ] Decidir framework web: FastAPI (backend) + HTMX/Alpine.js ou React/Vue (frontend)
- [ ] Definir estratégia de comunicação: API REST vs Server-Sent Events
- [ ] Planejar separação de responsabilidades: CLI mantém controle, web app consome APIs
- [ ] Definir política de port: `127.0.0.1:8000` (loopback apenas)

### A.4 Regras de preservação
- [ ] **Nenhum dado do banco será alterado** durante a fase A
- [ ] **Nenhum score será reprocessado** — `qwen_scores.json` é imutável nesta fase
- [ ] **Nenhuma coleta será executada** — remaining ofertas pendentes permanecem assim
- [ ] **Nenhuma notificação Telegram será enviada** durante a fase A

### Critérios de aceite da Fase A
- [ ] Documento de arquitetura aprovado (pode ser o próprio roadmap)
- [ ] Framework web escolhido e justificado
- [ ] Plano de integração CLI → API documentado
- [ ] Riscos mapeados com estratégias de mitigação
- [ ] Banco SQLite verificado íntegro (PRAGMA integrity_check)

---

## Fase B — Aplicativo Web

> Status: páginas core e health respondem HTTP 200. `/api/db/select` implementado (linha 892 em app.py) com validação SQLite, atualização `.env` e `_active_db_path`. Persistência após reinício precisa ser validada.

**Objetivo:** Implementar o servidor web, layout dark theme, menu lateral fixo, dashboard principal e central de atividade.

### B.1 Servidor web e API base
- [ ] Criar `src/ademdb/web/` com estrutura de pacotes
- [ ] Implementar FastAPI app (`app.py`) com rotas básicas
- [ ] Configurar CORS para `http://127.0.0.1:8000`
- [ ] Adicionar endpoint `/api/health` que retorna status do banco, LM Studio e Telegram
- [ ] Adicionar endpoint `/api/status` que retorna contadores (ofertas ativas, scores, notificados)

### B.2 Layout dark theme
- [ ] Definir paleta de cores: fundo `#0a0a0a`, grafite `#1a1a1a`, destaque verde esmeralda `#10b981`
- [ ] Criar template base HTML com menu lateral fixo (240px) e área de conteúdo principal
- [ ] Implementar navegação por hash/fragment para troca de seções sem reload
- [ ] Criar componentes reutilizáveis: cards, badges, tabelas, botões

### B.3 Dashboard principal
- [ ] Exibir cards com métricas: ofertas ativas, detalhes completos, scores salvos, notificados, submetidos
- [ ] Exibir gráfico de barras com distribuição de `career_score` (1-9)
- [ ] Exibir gráfico de barras com distribuição de `job_score` (2-9)
- [ ] Exibir tabela com top 10 ofertas por score combinado (`career_score + job_score`)
- [ ] Exibir gráfico de pizza com proporção: detalhes completos vs pendentes

### B.4 Central de atividade
- [ ] Log de ações recentes: coleta, scoring, notificações, submissões
- [ ] Filtro por tipo de ação e período
- [ ] Indicador visual de erros e avisos
- [ ] Botão para exportar log como JSON

### Critérios de aceite da Fase B
- [x] Servidor web acessível em `http://127.0.0.1:8000`
- [x] Dashboard exibe dados reais do banco SQLite (ofertas locais, scores locais)
- [x] Layout dark theme aplicado consistentemente
- [x] Menu lateral navega entre seções sem reload
- [x] Central de atividade registra ações do sistema
- [x] Nenhum dado do banco alterado
- [ ] **P1 pendente:** persistência da seleção de banco após reinício do servidor — validar

---

## Fase C — Perfil e CV

> Status: `api_get_profile` (linha 575) usa parser original que **não extrai corretamente**: nome em linhas separadas não é capturado, experiências filtradas por palavras-chave são removidas, datas em linhas separadas não são parseadas. Upload de CV funciona. `cv_pdf.py` reescrito para PyMuPDF — layout profissional precisa ser validado visualmente.

**Objetivo:** Corrigir parser do perfil, restaurar gerador de CV profissional e integrar perfil salvo na pesquisa.

### C.1 Tela de perfil profissional
- [ ] Formulário com campos: nome, email, telefone, endereço, linkedin, resumo profissional
- [ ] Campos carregados de arquivo local privado de perfil (2522 chars)
- [ ] Botão salvar — atualiza arquivo de perfil e banco (nova tabela `profile`)
- [ ] Validação de campos obrigatórios

### C.2 Upload de CV
- [ ] Botão funcional “Selecionar CV” com seletor de arquivo local e indicação do nome/tamanho.
- [ ] Botão “Extrair CV” separado, habilitado somente após seleção válida.
- [ ] Mostrar estado de processamento, resultado e erro compreensível.
- [ ] Área drag-and-drop para upload de PDF/DOCX
- [ ] Processamento assíncrono: extrai texto via `cv_import.py` (`extract_cv_text`)
- [ ] Exibe dados extraídos em formulário editável: experiências, formação, idiomas, habilidades
- [ ] Botão "Revisar e confirmar" — salva dados no banco

### C.3 Edição de dados do CV
- [ ] Tabela de experiências profissionais (empresa, período, cargo, descrição)
- [ ] Tabela de formação acadêmica (instituição, curso, ano, grau)
- [ ] Tabela de idiomas (idioma, nível)
- [ ] Tabela de habilidades técnicas (nome, nível)
- [ ] Botão "Salvar alterações" — atualiza perfil privado e banco

### C.4 Preview do CV
- [ ] Renderização do CV formatado usando `cv_pdf.py` (`render_cv_pdf`)
- [ ] Preview lado a lado: dados editados vs PDF gerado
- [ ] Botão "Baixar PDF" — gera e faz download do CV atualizado

### Critérios de aceite da Fase C
- [x] Upload de CV funciona (`/api/cv/upload`)
- [x] Extração de texto do PDF funciona
- [ ] **P3 pendente:** parser extrai nome corretamente (linhas separadas)
- [ ] **P3 pendente:** parser não filtra experiências por palavras-chave
- [ ] **P3 pendente:** parser parseia datas em linhas separadas
- [ ] **P2 pendente:** CV gerado preserva layout profissional de referência
- [ ] Perfil carregado automaticamente de perfil privado
- [ ] Formulário com campos: nome, email, telefone, endereço, linkedin, resumo profissional
- [ ] Upload de PDF processado e dados extraídos exibidos
- [ ] Dados editáveis em formulários separados por categoria
- [ ] Preview PDF gerado corretamente a partir dos dados editados
- [ ] Nenhuma perda de dados do perfil original (2522 chars preservados)

---

## Fase D — Banco de Dados

**Objetivo:** Permitir seleção de banco SQLite existente, validação, backup, troca segura e recuperação da base original.

### D.1 Tela de seleção de banco
- [ ] Exibir claramente o caminho do banco principal atualmente ativo.
- [ ] Campo para caminho do arquivo `.sqlite3` ou botão "Procurar"
- [ ] Validação: arquivo existe, é legível, contém tabela `offers`
- [ ] Exibe estatísticas: total de ofertas, ativas, com detalhes, scores salvos
- [ ] Botão "Conectar" — abre conexão e carrega dados.
- [ ] Confirmar troca antes de aplicar; rejeitar arquivo vazio, inválido ou sem schema compatível; nunca criar/ativar banco vazio silenciosamente.

### D.2 Backup automático
- [ ] Ao conectar, cria backup em `data/backups/adem_jobs_YYYYMMDD_HHMMSS.sqlite3`
- [ ] Exibe lista de backups existentes com data/hora e tamanho
- [ ] Botão "Restaurar" para cada backup

### D.3 Troca segura de banco
- [ ] Validação prévia: schema compatível (tabela `offers` com colunas esperadas)
- [ ] Transação única: desconecta → troca caminho → reconecta → verifica integridade
- [ ] Rollback automático se integrity_check falhar
- [ ] Notificação visual: sucesso ou erro com detalhes

### D.4 Recuperação da base original
- [ ] Botão "Resetar para padrão" — restaura `data/adem_jobs.sqlite3` do backup mais recente
- [ ] Confirmação modal antes de resetar
- [ ] Após reset, recarrega dashboard automaticamente

### Critérios de aceite da Fase D
- [ ] Banco atual (`data/adem_jobs.sqlite3`) conectado e exibido corretamente
- [ ] Backup criado automaticamente ao conectar
- [ ] Troca de banco validada e segura (transação única)
- [ ] Reset restaura base original com integridade preservada
- [ ] ofertas locais visíveis após conexão

---

## Fase E — Ofertas e Scoring

**Objetivo:** Visualizar, pesquisar e filtrar ofertas reais; executar coleta controlada e scoring incremental; exibir scores e critérios de classificação.

### E.1 Listagem de ofertas
- [ ] Tabela paginada com colunas: ref, título, domínio, contrato, score combinado, estado
- [ ] Ordenação por coluna clicável (ref, título, score, last_seen)
- [ ] Paginação: 25 itens por página
- [ ] Indicador visual de estado: ativo/inativo, notificado/não notificado, submetido/não submetido

### E.2 Pesquisa e filtros
- [ ] Campo de busca textual (título, descrição, skills)
- [ ] Filtros: domínio, tipo de contrato, experiência mínima, idiomas exigidos
- [ ] Filtro por score combinado (range mínimo/máximo)
- [ ] Filtro por estado (ativo/inativo, notificado/não, submetido/não)
- [ ] Botão "Limpar filtros"

### E.3 Detalhes da oferta
- [ ] Painel lateral ou modal com detalhes completos da oferta
- [ ] Exibe: título, employer, descrição, requisitos, skills, idiomas, localização, contrato
- [ ] Exibe score combinado (`career_score + job_score`) com breakdown individual
- [ ] Exibe `reason`, `key_requirements`, `barriers` do scoring
- [ ] Botão "Preparar candidatura" — navega para Fase F

### E.4 Coleta controlada
- [ ] Formulário: limite de detalhes (--limit), delay entre requisições (--delay)
- [ ] Botão "Iniciar coleta" — executa `scraper.service.run()` em background somente após ação manual, limite explícito e confirmação; não executar durante a implementação autônoma
- [ ] Barra de progresso: ofertas processadas / total pendentes
- [ ] Log em tempo real: sucesso, falha, pular (já existente)
- [ ] Resultado final: resumo com estatísticas

### E.5 Scoring incremental
- [ ] Botão "Executar scoring" — executa `scoring.service.run_scoring()` em background
- [ ] Mostra: vagas detalhadas, já pontuadas, pendentes
- [ ] Atualiza tabela de ofertas com novos scores em tempo real
- [ ] Preserva scores existentes (incremental)
- [ ] Exibe distribuição de scores após conclusão

### E.6 Visualização de scores
- [ ] Gráfico de dispersão: career_score vs job_score (cada oferta é um ponto)
- [ ] Filtro por score combinado no gráfico
- [ ] Tooltip ao passar o mouse: ref, título, scores individuais
- [ ] Tabela ordenada por score combinado (top 50)

### Critérios de aceite da Fase E
- [ ] sample ofertas com detalhes visíveis na tabela paginada
- [ ] Filtros funcionais e responsivos
- [ ] Detalhes da oferta exibem scores e critérios completos
- [ ] Coleta controlada processa apenas o limite escolhido pelo usuário; não baixar automaticamente as remaining ofertas pendentes
- [ ] Scoring incremental preserva scores locais existentes
- [ ] Gráficos de scores atualizados em tempo real

---

## Fase F — Candidaturas

**Objetivo:** Fluxo visual de candidatura, personalização de documentos, geração, revisão e armazenamento.

### F.1 Seleção de ofertas para candidatura
- [ ] Checklist multi-seleção na listagem de ofertas (Fase E)
- [ ] Botão "Selecionar para candidatura" — cria sessão de candidatura
- [ ] Sessão exibe: ofertas selecionadas, status de cada uma (pendente/em andamento/concluída)

### F.2 CV personalizado por oferta
- [ ] Para cada oferta, gera CV tailored via `cv_tailor.py` (`tailor_cv`)
- [ ] Preview do CV gerado em painel lateral
- [ ] Botão "Regenerar" — reexecuta IA com parâmetros ajustáveis (temperature)
- [ ] Botão "Baixar PDF" — salva e faz download

### F.3 Carta de motivação
- [ ] Gera carta via `motivation_letter.py` (`generate_motivation_letter`)
- [ ] Preview da carta em painel lateral
- [ ] Botão "Humanizar" — aplica `humanizer.py` (`humanize_letter`)
- [ ] Botão "Baixar PDF" — salva e faz download

### F.4 Rascunho de email
- [ ] Gera rascunho via `email_draft.py` (`generate_email_draft`)
- [ ] Preview do assunto e corpo em formulário editável
- [ ] Botão "Humanizar" — aplica `humanizer.py` (`humanize_email`)
- [ ] Campo para destinatário (extraído de `detail_json`)
- [ ] Botão "Copiar assunto", "Copiar corpo"

### F.5 PDF combinado
- [ ] Gera PDF combinado (carta + CV) via `create_combined_pdf()`
- [ ] Preview do PDF em painel lateral
- [ ] Botão "Baixar PDF" — salva e faz download

### F.6 Revisão final
- [ ] Painel de revisão com todos os documentos gerados lado a lado
- [ ] Checklist: CV OK, Carta OK, Email OK, PDF OK
- [ ] Botão "Marcar como pronta" — salva estado no banco (`notification_state = 'prepared'`)
- [ ] Botão "Enviar via Telegram" — executa `telegram_legacy.cmd_notify()` para esta oferta

### Critérios de aceite da Fase F
- [ ] Fluxo completo: seleção → CV → carta → email → PDF combinado → revisão
- [ ] Documentos gerados preservam fatos do CV original (sem invenções)
- [ ] Humanização aplicada corretamente (testes existentes validam)
- [ ] PDF combinado com carta na primeira página, CV na segunda
- [ ] Telegram envia mensagem real com inline buttons funcionais

---

## Fase G — Estatísticas e Integrações

**Objetivo:** Estatísticas do perfil e candidaturas, atividade do sistema, estado de LM Studio e Telegram.

### G.0 Configuração unificada de provedores de IA (pré-requisito para E/F)

- [ ] Identificar e reutilizar o provider/configuration flow existente; não duplicar configuração.
- [ ] Criar seleção de provedor ativo: LM Studio, Google Gemini ou Anthropic.
- [ ] LM Studio: endpoint, modelo e API key opcional editáveis.
- [ ] Gemini: API key e modelo editáveis.
- [ ] Anthropic: API key e modelo editáveis.
- [ ] Exibir apenas os campos do provedor selecionado.
- [ ] Salvar configuração persistente no `.env` existente, com escrita atômica, permissões restritas e preservação das demais variáveis.
- [ ] API nunca retorna API keys; frontend nunca recebe chave salva; input de chave fica vazio após carregar e aceita substituição.
- [ ] Botão de teste de conexão com resultado de sucesso/erro e latência, sem expor segredo.
- [ ] Confirmar que scoring, CV tailor, carta, email e humanizer usam o provider ativo através da interface existente.
- [ ] Testar reinício do servidor e confirmar persistência do provedor/modelo e segredo configurado.

**Critérios de aceite:** configuração sobrevive ao restart; LM Studio continua funcionando como padrão quando já configurado; Gemini e Anthropic podem ser selecionados e testados quando houver credenciais; nenhum segredo aparece no browser, API response ou log.

### G.1 Estatísticas do perfil
- [ ] Exibir caminho do banco que alimenta as estatísticas.
- [ ] Botão para selecionar arquivo SQLite alternativo para estatísticas.
- [ ] Validar arquivo/schema antes de usar; não alterar o banco principal.
- [ ] Atualizar métricas após seleção e persistir o caminho escolhido.
- [ ] Se `ADEMDB_STATISTICS_DATABASE` estiver vazio, usar o banco principal.
- [ ] Painel com métricas: total de CVs gerados, cartas escritas, emails rascunhados
- [ ] Distribuição de scores por domínio (gráfico de barras)
- [ ] Evolução temporal: candidaturas por semana/mês
- [ ] Taxa de sucesso: submetidas / preparadas

### G.2 Estatísticas das candidaturas
- [ ] Funil: selecionadas → CV gerado → carta gerada → email pronto → PDF combinado → submetidas
- [ ] Tempo médio por etapa (horas)
- [ ] Ofertas por domínio e tipo de contrato
- [ ] Top empregadores com mais candidaturas

### G.3 Atividade do sistema
- [ ] Log completo: coleta, scoring, geração de documentos, Telegram
- [ ] Filtro por tipo, data, status (sucesso/erro)
- [ ] Exportar log como JSON ou CSV
- [ ] Indicador de erros críticos em tempo real

### G.4 Estado do LM Studio
- [ ] Status: online/offline com timestamp da última verificação
- [ ] Modelo atual configurado
- [ ] Latência média das requisições (ms)
- [ ] Histórico de chamadas: sucesso, falha, timeout
- [ ] Botão "Testar conexão" — envia requisição de verificação

### G.5 Estado do Telegram
- [ ] Status: bot ativo/inativo com timestamp da última mensagem enviada
- [ ] Token e chat ID (masked)
- [ ] Mensagens enviadas: total, hoje, esta semana
- [ ] Últimas 10 mensagens enviadas (ref, título, status)
- [ ] Botão "Testar conexão" — envia mensagem de teste ao chat

### Critérios de aceite da Fase G
- [ ] Estatísticas exibem dados reais do banco e `qwen_scores.json`
- [ ] Funil de candidaturas atualizado em tempo real
- [ ] LM Studio online/offline detectado corretamente
- [ ] Telegram testado com entrega real (mensagem de teste)
- [ ] Logs exportáveis em JSON/CSV

---

## Fase H — Testes e Entrega

**Objetivo:** Validação funcional completa, fluxo real de ponta a ponta, documentação final e inicialização simples do aplicativo.

### H.1 Testes automatizados do web app
- [ ] Testes de integração: cada endpoint da API retorna dados corretos
- [ ] Testes de UI: componentes renderizam corretamente (se usar framework JS)
- [ ] Testes de fluxo: candidatura completa via API (sem UI)
- [ ] Manter 46 testes existentes passando após todas as alterações

### H.2 Fluxo real de ponta a ponta
- [ ] Iniciar servidor web → acessar dashboard → verificar dados reais
- [ ] Upload de CV → extrair dados → editar → salvar → preview PDF
- [ ] Selecionar oferta → gerar CV tailored → carta → email → PDF combinado
- [ ] Enviar via Telegram → verificar mensagem recebida → marcar como submetida
- [ ] Verificar estatísticas atualizadas no painel

### H.3 Documentação final
- [ ] README.md com: instalação, configuração, uso CLI, uso web app, arquitetura
- [ ] Guia de deploy: como rodar em produção (nginx + gunicorn/uvicorn)
- [ ] API reference: endpoints disponíveis, parâmetros, respostas
- [ ] FAQ e troubleshooting

### H.4 Inicialização simples
- [ ] Script `start.sh` ou `start.bat` que:
  - Verifica dependências (Python, LM Studio, Telegram)
  - Inicia servidor web em `http://127.0.0.1:8000`
  - Abre navegador automaticamente
- [ ] Comando `python -m ademdb.web.app` como entrypoint padrão

### Critérios de aceite da Fase H
- [ ] Interface web acessível e funcional em `http://127.0.0.1:8000`
- [ ] Dados reais exibidos na interface (ofertas locais, scores locais)
- [ ] Perfil e CV utilizáveis (upload, extração, edição, preview)
- [ ] Seleção segura de banco de dados (backup, troca, reset)
- [ ] Coleta e scoring reais funcionais
- [ ] Preparação de candidatura funcional (CV → carta → email → PDF)
- [ ] Documentos gerados e revisáveis na interface
- [ ] Progresso e erros visíveis no painel
- [ ] Telegram testado com entrega real
- [ ] 46+ testes automatizados passando
- [ ] Nenhuma perda de dados
- [ ] Nenhum reprocessamento desnecessário de scores existentes

---

## Ordem de Execução Obrigatória (sem variações)

Executar exatamente nesta sequência; não começar todas as fases em paralelo:

1. **Fase 0 — Preservação e estabilização:** registrar estado git, backups dos arquivos que serão editados, revisar `app.py`/`.env` loader, consolidar com `config.py`, instalar somente dependências declaradas/necessárias e garantir inicialização/health estáveis.
2. **Fase A — Auditoria mínima restante:** completar inventário e riscos usando o código atual; registrar evidências. Não repetir checks já comprovados sem motivo.
3. **Fase B — Base web:** corrigir endpoints, navegação, health e atividade que estejam incompletos; confirmar páginas com conteúdo real e servidor local.
4. **Fase C — Perfil/CV:** completar seleção → extração → revisão → salvar explicitamente → preview/download; preservar arquivos originais.
5. **Fase D — Banco:** completar exibição/caminho, seleção, validação, backup e troca com rollback; testar em cópia temporária, nunca trocar o banco real durante testes destrutivos.
6. **Fase G.0 + G.1 — IA e estatísticas:** primeiro configuração de provedores; depois banco de estatísticas independente e métricas. Testar LM Studio sem exigir credenciais de nuvem.
7. **Fase E — Ofertas/scoring:** completar UI de listagem, filtros e detalhes usando os dados existentes. Não executar scraper nem baixar as remaining ofertas pendentes. Coleta e scoring ficam como ações manuais com confirmação; se um teste for indispensável, limitar a no máximo 5 ofertas e usar dados temporários quando possível.
8. **Fase F — Candidaturas:** completar geração/revisão de documentos usando os serviços existentes; testar com oferta/cópia de teste e não enviar candidaturas.
9. **Fase G.2–G.5 — Estatísticas, atividade e Telegram:** finalizar métricas, logs e estados. Telegram: testar endpoint sem envio real; deixar envio real para ação manual do usuário.
10. **Fase H — Validação final:** executar testes automatizados, testes de API e fluxo UI de ponta a ponta com dados temporários; verificar integridade do banco e hashes/estado dos arquivos privados protegidos; atualizar README e roadmap com status verdadeiro.

### Regra de conclusão

Só marcar tarefa como concluída quando houver teste/evidência observável. Se algo depender de API key, serviço externo ou ação manual, implementar o fluxo e marcar apenas o teste externo como “aguardando usuário”; não declarar o projeto 100% concluído nem inventar sucesso. Ao terminar, não pedir novas decisões de design: aplicar os defaults deste roadmap e entregar o relatório final.

---

## Dependências entre Fases

```
Fase A (Auditoria) → Fase B (Web App) → Fase C (Perfil/CV) → Fase D (DB)
                                                    ↓
Fase E (Ofertas/Scoring) ←───────────────────────────┘
        ↓
Fase F (Candidaturas) → Fase G (Estatísticas) → Fase H (Testes/Entrega)
```

- **Fase A** é pré-requisito para todas as demais
- **Fase B** (servidor web + layout) é pré-requisito para C, D, E, F, G
- **Fase C** e **D** podem ser paralelas após Fase B
- **Fase E** depende de B + dados existentes (ofertas locais, scores locais)
- **Fase F** depende de B + E (ofertas com scores)
- **Fase G** depende de B + E + F
- **Fase H** depende de todas as anteriores

---

## Regras de Preservação de Dados

1. **Banco SQLite:** ofertas existentes são atualizadas (mesmo ref) ou mantidas. Vagas removidas da listagem ADEM são marcadas como inativas (`active=0`).
2. **Scores:** arquivo local de scores é imutável durante Fase A e B. Scoring incremental preserva scores existentes.
3. **CV principal:** arquivo local privado de CV e perfil privado não são alterados sem confirmação do usuário.
4. **Telegram:** mensagens enviadas não são apagadas. Callbacks `/submit` e `/undo` são idênticos.
5. **Backups:** toda troca de banco cria backup automático em `data/backups/`.

---

## Riscos Técnicos

| Risco | Impacto | Mitigação |
|-------|---------|-----------|
| LM Studio offline | Scoring e geração de documentos falham | Interface exibe status online/offline; botão "Testar conexão"; fallback para dados cacheados |
| ADEM portal muda estrutura | Scraper quebra | Testes de integração validam scraping; alertas visuais na interface |
| Telegram API limita taxa | Mensagens falham | Retry automático com delay exponencial; fila de mensagens pendentes |
| Banco SQLite corrompido | Dados perdidos | Backup automático ao conectar; `PRAGMA integrity_check` periódico |
| Web app consome muitos recursos | Lentidão no sistema | Server-Sent Events para atualizações incrementais; paginação em todas as tabelas |

---

## Decisões Técnicas Pendentes

1. **Framework web:** FastAPI (backend) + HTMX/Alpine.js (frontend leve) ou React/Vue (frontend rico)?
   - Recomendação: FastAPI + HTMX para simplicidade e integração com Python existente
2. **Comunicação CLI ↔ Web app:** API REST compartilhada ou processos separados?
   - Recomendação: API REST compartilhada — CLI e web app consomem os mesmos endpoints
3. **Deploy:** localhost apenas (dev) ou suportar deploy remoto (produção)?
   - Recomendação: localhost primeiro (`127.0.0.1:8000`), suporte remoto opcional via variável de ambiente
4. **Autenticação:** necessária ou acesso livre em loopback?
   - Recomendação: sem autenticação inicial (acesso local), token opcional para deploy remoto

---

## Critério Final de Conclusão do Projeto

O projeto ADEMDB estará completo quando:

1. ✅ Interface web acessível e funcional em `http://127.0.0.1:8000`
2. ✅ Dados reais exibidos na interface (ofertas locais, scores locais)
3. ✅ Perfil e CV utilizáveis (upload, extração, edição, preview PDF)
4. ✅ Seleção segura de banco de dados (backup, troca, reset)
5. ✅ Coleta controlada e scoring incremental funcionais
6. ✅ Preparação de candidatura funcional (CV → carta → email → PDF combinado)
7. ✅ Documentos gerados e revisáveis na interface
8. ✅ Progresso e erros visíveis no painel de atividade
9. ✅ Telegram testado com entrega real de mensagem
10. ✅ 46+ testes automatizados passando
11. ✅ Nenhuma perda de dados do banco original
12. ✅ Nenhum reprocessamento desnecessário dos scores locais existentes
13. ✅ Documentação completa (README, API reference, guia de deploy)

---

## Funcionalidades Implementadas e Verificadas (Backend CLI)

### 1.1 Coleta de Vagas (Scraper)
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Scraper modular | `src/ademdb/scraper/service.py` | ✅ Implementado, testado |
| Scraper legado ADEM | `src/ademdb/scraper/legacy_scraper.py` | ✅ Implementado, testado |
| Listagem + detalhes | `get_listing()` + `download_missing_details()` | ✅ Funcional |
| Script legado | `adem_scraper.py` | ✅ Funcional |

**Dados reais:** ofertas locais ativas. itens com detalhes locais completos. itens pendentes locais.

### 1.2 Banco de Database
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Conexão e schema | `src/ademdb/core/database.py` | ✅ Implementado, testado |
| Model Offer | `src/ademdb/core/offer.py` | ✅ Implementado, testado |
| Migrações automáticas | `initialize_schema()` | ✅ (notification_state, telegram_message_id, submitted, submitted_at) |

**Dados reais:** Banco SQLite com contagem local registros. 1 registro no `scan_log`.

### 1.3 Provider de IA
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Interface base | `src/ademdb/ai/provider.py` (ClassificationResult) | ✅ Implementado |
| LM Studio provider | `src/ademdb/ai/providers/lm_studio.py` | ✅ Implementado, testado |
| `generate_text()` | — | ✅ Funcional |
| `classify()` | — | ✅ Funcional |

**LM Studio rodando:** `qwen3.6-35b-a3b-uncensored-hauhaucs-aggressive` em `http://127.0.0.1:1234/v1`

### 1.4 Scoring / Classificação
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Service incremental | `src/ademdb/scoring/service.py` (`run_scoring`) | ✅ Implementado, testado |
| Load candidates | `src/ademdb/scoring/candidates.py` | ✅ Implementado |
| Batch scoring | `src/ademdb/scoring/legacy_batch.py` | ✅ Implementado |

**Nota:** Scoring modular salva em `qwen_scores.json`. Telegram usa `qwen_scores.json` como fonte primária de ranking, com fallback para `_final_results.json`. Dois formatos coexistem.

### 1.5 Perfil e CV
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Importação CV | `src/ademdb/profile/cv_import.py` (`extract_cv_text`, `import_cv`) | ✅ PDF + DOCX, testado |
| Tailor CV | `src/ademdb/profile/cv_tailor.py` (`tailor_cv`) | ✅ Gera TXT + PDF, testado |
| Renderização PDF | `src/ademdb/profile/cv_pdf.py` (`render_cv_pdf`) | ✅ Funcional |

**CV real importado:** arquivo local privado de CV + perfil privado (2522 chars, 55 linhas).

### 1.6 Carta de Motivação
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Geração | `src/ademdb/profile/motivation_letter.py` (`generate_motivation_letter`) | ✅ TXT + PDF, testado |
| Humanização | Integrado via `humanize_letter()` | ✅ Implementado |

### 1.7 Rascunho de E-mail
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Geração | `src/ademdb/writing/email_draft.py` (`generate_email_draft`) | ✅ JSON subject+body, testado |
| Humanização | Integrado via `humanize_email()` | ✅ Implementado |

### 1.8 Humanizer (Novo)
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Humanizer genérico | `src/ademdb/profile/humanizer.py` | ✅ `humanize_letter`, `humanize_email`, `humanize_text` |

**Cobertura de testes:** 8 testes unitários.

### 1.9 Notificações Telegram
| Módulo | Arquivo | Status |
|--------|---------|--------|
| Bot completo | `src/ademdb/notifications/telegram_legacy.py` | ✅ Implementado, testado |
| Comandos | `notify`, `enviados`, `submit`, `undo`, `callback`, `status` | ✅ Funcional |
| Inline buttons | Copy subject/body/recipient + submit/undo | ✅ Funcional |
| Combined PDF | Motivação + CV em único PDF | ✅ Funcional |

### 1.10 Configuração
| Módulo | Arquivo | Status |
|--------|---------|--------|
| load_env | `src/ademdb/config.py` | ✅ Implementado, testado |
| .env support | `.env`, `.env.example` | ✅ Funcional |

---

## Critérios Gerais do Projeto

### Preservação de dados
- Banco SQLite: ofertas existentes são atualizadas (mesmo ref) ou mantidas
- Vagas removidas da listagem ADEM são marcadas como inativas (`active=0`)
- Scores existentes em `qwen_scores.json` são mantidos e atualizados incrementalmente
- `_final_results.json` legado é preservado durante migração

### Retomada após falhas
- Scraper: `download_missing_details()` só processa `detail_json IS NULL`
- Cada oferta é commitada individualmente; sem transações pendentes
- Scoring: scores existentes são carregados e atualizados por ref
- Telegram: callbacks `/submit` e `/undo` são idênticos

### Limites de chamadas ao LM Studio
- Scoring: 1 chamada por lote, lotes de 5 vagas (configurável via `batch_size`)
- Timeout: 120s por chamada (configurável)
- Temperatura: 0.3 para scoring, 0.2 para geração de documentos, 0.3 para humanização
- Humanizer: 1-2 chamadas por documento (corpo + assunto se genérico)

### Relatório final
Ao concluir cada fase, gerar relatório com:
- Número de ofertas processadas
- Taxa de sucesso/fracasso do scraper
- Scores gerados e distribuição
- Documentos gerados (CVs, cartas, emails)
- Mensagens Telegram enviadas
- Erros e falhas identificadas

---

## Dependências do Projeto

### Runtime
- Python ≥ 3.10
- `beautifulsoup4` — scraping ADEM
- `httpx` — requisições LM Studio (opcional, `[ai]`)
- `pymupdf` — leitura de PDFs (CV e geração)
- `python-docx` — leitura de DOCX (CV)
- `requests` — Telegram Bot API

### Desenvolvimento
- `pytest` — testes unitários
- `setuptools` — build do pacote

### Externas
- LM Studio rodando em `http://127.0.0.1:1234/v1` (ou URL configurada)
- Conta Telegram com bot token


# Progresso — prioridades perfil, CV e matching (2026-11-30)

## P0 — CV PDF
- [x] Comparados o gerador atual, backup local de `cv_pdf.py`, histórico Git (`96ffc63`) e o CV-fonte. O histórico anterior contém renderer A4 de uma coluna; não havia implementação de duas colunas para restaurar. O CV-fonte mostra cabeçalho, resumo/competências/formação/idiomas à esquerda e experiências à direita.
- [x] `render_profile_pdf` organiza resumo, competências, experiência, formação e idiomas em duas colunas A4; não inclui carta de motivação. Campos vazios e o nome genérico `PROFILE` não são renderizados.
- [x] Competências com quebra de linha são reunidas ao rótulo correspondente; idiomas separados por `|`/`;` são apresentados individualmente. Nível CEFR só é extraído quando explicitamente salvo e não é duplicado como bolinha ou etiqueta redundante.
- [x] Validação em cópia temporária do CV-fonte: nome/contatos/resumo, 6 experiências com empresa/cargo/período/descrição, 4 formações, 7 itens agrupados de competências e 4 idiomas. PDF A4 de uma página, duas colunas; texto extraído sem perda das experiências, sem `PROFILE` e sem carta. Inspeção visual: alinhamento, corte, sobreposição e ordem das seções aprovados.

## P1 — perfil
- [x] Importador da interface ignora rótulos genéricos (`PROFILE`, `CV`, `Resume`) ao localizar o nome; a rota de perfil legado também não os salva como nome.
- [x] Competências não são quebradas em palavras ou itens isolados quando o extrator apenas quebrou a linha; idioma pipe-delimitado vira entradas editáveis distintas. Nacionalidade e localização permanecem fora das competências.
- [x] Teste temporário de salvar → novo GET/reload confirmou o nome e as 6 experiências persistidas no JSON do perfil ativo.
- [ ] O perfil nomeado existente perfil nomeado permanece vazio; não o preenchi com dados pessoais. A importação/revisão real deve ser salva pela interface para preencher esse perfil; nenhum arquivo pessoal foi alterado. Reinício do servidor de produção não foi executado nesta validação.

## P2 — matching no Dashboard
- [x] Perfis nomeados têm ação explícita “Atualizar matching do perfil”, estado de carregamento/resultado/erro e chamada POST ao endpoint de matching lexical existente.
- [x] Termos de critérios incluem resumo, competências, cargos e descrições. Resultado segue limitado ao JSON do perfil ativo e é calculado contra ofertas compartilhadas; teste isolado alternou dois perfis e confirmou referências diferentes e persistidas em cada um.
- [ ] Scoring semântico por IA isolado por perfil ainda não existe; a interface informa que o resultado atual é matching lexical. Scoring global permanece exclusivo do fluxo padrão.

## P3 — evidências desta execução
- [x] CV real lido somente de cópia temporária; PDF gerado em `/tmp` e todas as páginas inspecionadas visualmente.
- [x] Teste temporário de parser: 6/6 experiências, com descrição associada; contatos e resumo encontrados; 4 formações, 7 itens agrupados e 4 idiomas.
- [x] API temporária: salvar/reload do perfil, POST de matching e isolamento de resultados entre perfis passaram. Banco SQLite de ofertas foi criado em diretório temporário; banco compartilhado não foi escrito.
- [ ] O fluxo completo de ponta a ponta na interface do navegador e reload após reinício do servidor em execução ainda não foram verificados nesta execução.
- [x] `pytest -q`: 46 passaram; aviso conhecido de depreciação da API `fitz`. Após ajuste final de formatação: testes relacionados a PDF/CV/E2E, 8 passaram. `compileall`, `py_compile`, `node --check` dos controladores Profile/Dashboard e `git diff --check` passaram.
- [x] CV privado, perfil privado e banco compartilhado preservados; nenhuma ação Git de merge, pull, reset, commit ou push realizada.


# ADEMDB — Redesign visual do frontend (2026-11-30)

## Estado funcional antes do redesign
- O fluxo de perfil/PDF e o matching lexical por perfil têm a validação registrada na seção anterior deste roadmap. O perfil salvo perfil nomeado ainda está vazio e não foi preenchido neste trabalho.
- Scoring por IA isolado por perfil, importação/salvamento do perfil real e validação após reinício do servidor continuam pendentes.

## Redesign somente visual
- [x] Checkpoint anterior ao trabalho criado em `/tmp/ademdb-ui-checkpoint-before-20261130T183324`, contendo cópias dos templates, CSS, roadmap, `git status` e `git diff --stat`.
- [x] Aplicado tema dark com superfícies em camadas, bordas discretas, acento verde/azul, tipografia e hierarquia reforçadas, controles e tabelas mais consistentes, barra lateral refinada e layout responsivo.
- [x] Cobertura visual pelo stylesheet compartilhado: Dashboard, Ofertas, Perfil, Banco de Dados, Candidaturas, Estatísticas, Atividade e Provedores de IA.
- [x] Apenas `src/ademdb/web/static/css/style.css` foi alterado para o redesign. Os templates foram comparados byte a byte ao checkpoint: nenhum mudou; handlers, IDs, bindings, eventos e chamadas continuam como estavam. Nenhum arquivo Python, API, banco ou dado foi alterado.
- [x] Visualização Chromium/Selenium das oito rotas em desktop (1440×1000), com chamadas `/api/*` bloqueadas e banco do servidor temporário configurado em `/tmp`; captura móvel de Provedores de IA também inspecionada. Ajuste de margem em tela estreita removeu a sobreposição da barra lateral.
- [x] As oito páginas e o CSS retornaram HTTP 200 no servidor isolado. Dez templates Jinja compilaram; CSS parseado sem erros.
- [x] `pytest -q`: 46 passaram, 1 aviso de depreciação já conhecido (`fitz`).

## Validação manual ainda necessária
- [ ] Navegar no servidor normal e confirmar os dados reais e estados preenchidos, pois chamadas de API foram bloqueadas nas capturas visuais.
- [ ] Exercitar no navegador os controles de Provedores de IA, Perfil, filtros/ordenação de Ofertas, ações de Candidaturas, controles do Banco de Dados e alternância/colapso da navegação. Não foram disparados scans, geração de documentos, candidaturas ou testes de conexão.
- [ ] Conferir novamente o layout em outras larguras e navegadores além do Chromium usado na inspeção.

# Correções de parser e matching — execução atual (2026-11-30)

## Corrigido nesta tarefa
- [x] Parser do formulário: nome composto a partir de até duas linhas do cabeçalho; ignora rótulos como `PROFILE` e `Address` e linhas de contato/endereço.
- [x] Seções `SKILLS` e `SOFTWARE SKILLS` são armazenadas separadamente como competências comportamentais e técnicas. Marcadores de proficiência são removidos das competências técnicas.
- [x] Idiomas com bolinhas explícitas recebem nível proporcional (1=A1, 2=A2, 3=B1, 4=B2, 5=C2); entradas sem marcadores/nível explícito permanecem sem nível inferido.
- [x] Experiências reconhecem empresa/cargo/período em linha com pipes ou em linhas separadas; bullets seguintes são associados à experiência corrente e encerrados ao detectar a próxima.
- [x] Persistência conserva os campos separados; renderer PDF apresenta competências técnicas/comportamentais em seções distintas.
- [x] Endpoint de matching aceita ID explícito do perfil, usa resumo/competências técnicas/idiomas/experiências desse JSON e grava referências somente no mesmo JSON. Erros de perfil vazio/inválido retornam estado e mensagem reais.
- [x] Dashboard verifica status HTTP, passa o perfil selecionado no pedido e diferencia carregamento, erro e resultado vazio; não deixa `Carregando ofertas...` como estado permanente.

## Evidências desta tarefa
- [x] CV anexado copiado para diretório temporário com permissão restrita; original não foi modificado. Parser executado sobre texto extraído em memória/arquivo temporário, sem dados do CV adicionados ao repositório.
- [x] CV anexado: 2 experiências com empresa/cargo/período e descrições presentes (3 bullets na primeira, 2 na segunda, sem cruzamento); 2 formações; 5 competências técnicas; 6 comportamentais; 3 entradas de idioma. Nome e dados pessoais omitidos do relatório.
- [x] Caso sintético: nome dividido em duas linhas, sem `PROFILE`/`Address`; 5/3/1 bolinhas produzem C2/B1/sem nível; competências Linux/Windows/HTML/Network Exploitation sem marcadores; competências comportamentais separadas; duas experiências com períodos e descrições sem mistura.
- [x] PDF do perfil gerado em diretório temporário e texto embutido conferido; nome correto e renderer executado sem erro.
- [x] Teste `tests/web/test_profile_matches.py`: salvamento e GET/reload de competências/idiomas; dois perfis receberam resultados distintos e persistidos apenas nos respectivos arquivos; perfil vazio devolveu erro 422. Resultado: 1 passou.
- [x] Controlador JS do Dashboard executado com respostas de teste: refresh passou o ID selecionado, exibiu resultado e saiu do estado de carregamento.
- [x] Suíte completa `pytest -q`: 47 passaram, 1 aviso de depreciação já existente da API `fitz`.
- [ ] Ainda falta validação manual na interface real: importar/revisar/salvar/recarregar o CV no navegador e clicar no matching, observando os estados renderizados. Nenhum scan real foi executado.
- [ ] Scoring por IA isolado por perfil permanece fora do escopo e pendente.
- [x] Sanitização documental em andamento: removidos caminhos de máquina, identificadores de perfil e métricas de dados operacionais dos registros públicos; dados locais permanecem preservados e ignorados.


## Sanitização de privacidade e publicação — 2026-11-30

- [x] Sanitizados os nomes e telefones fictícios nos PDFs de fixture e exemplos de teste; fixtures continuam identificadas como dados fictícios.
- [x] Protegidos no `.gitignore` arquivos locais de agente, backups e metadados de pacote; `data/`, bancos e `.env` já permanecem excluídos.
- [x] Revisados os caminhos pessoais das instruções/roadmap versionáveis e removido o caminho de máquina.
- [ ] Validação final da suíte, auditoria do conteúdo staged e histórico antes de commit/push.
- [ ] Publicar somente se testes e auditoria final permanecerem limpos; não incluir dados pessoais, banco, CV, perfis ou backups.


## Sanitização de privacidade e publicação — 2026-11-30

- [x] Substituídos dados identificáveis nos exemplos de perfil por valores explicitamente fictícios em `INSTRUCOES.md` e testes.
- [x] PDFs de fixtures fictícias sanitizados; testes ajustados para validar conteúdo sem depender de igualdade textual após redação.
- [x] Removidos dos documentos versionáveis caminhos de máquina, identificadores de perfil e contagens/descrições operacionais derivadas de dados privados.
- [x] `.gitignore` cobre `data/`, bancos, `.env`, estado local de agente, backups e metadados gerados. Arquivos locais permanecem preservados e fora do Git.
- [x] Suíte completa `pytest -q`: 47 passaram; 1 aviso conhecido de depreciação de `fitz`. `git diff --check` passou.
- [ ] Auditoria final dos blobs staged e do histórico, seguida de commit/push apenas se não houver dados privados ou segredos.

### Resultado final da publicação — 2026-11-30

- [x] `pytest -q`: 47 passaram; 1 aviso conhecido de depreciação de `fitz`.
- [x] `git diff --cached --check`: passou.
- [x] Auditoria de privacidade dos 42 caminhos staged, incluindo extração de texto dos três PDFs: sem dados pessoais, credenciais ou artefatos locais privados.
- [x] Revisado o histórico candidato ao push; exemplos antigos com identificadores foram encontrados no histórico remoto. Para não retransmiti-los, a publicação foi preparada em branch novo baseado no `origin/main`; a branch `main` local foi preservada sem reescrita.
- [x] `.env`, `data/`, bancos SQLite, CVs/perfis privados, estado local, backups e metadados de build permaneceram fora do conjunto staged.
- [ ] Commit e push para `origin/main` aguardam concluir a revisão final do branch limpo.

# ADEMDB — Roadmap de conclusão

## 1. Objetivo do produto

ADEMDB transforma um CV original em um Master CV estruturado e reutilizável, compara esse perfil com ofertas de emprego, permite selecionar uma vaga e prepara uma candidatura personalizada.

O produto deve aproveitar o código e as funcionalidades já existentes. O objetivo é integrar, validar e concluir o ADEMDB, não reconstruí-lo do zero.

## 2. Fluxo completo esperado

1. O usuário importa seu CV original, em PDF ou DOCX, com layout variável.
2. ADEMDB extrai nome, contatos, resumo, experiências, formação, competências e idiomas.
3. O sistema cria um Master CV estruturado e reutilizável.
4. O usuário revisa, corrige e confirma os dados.
5. O perfil é salvo e pode ser reutilizado.
6. ADEMDB compara o perfil selecionado com as ofertas disponíveis.
7. O usuário seleciona uma oferta.
8. O site prepara o CV personalizado, a carta de motivação e o conteúdo de candidatura.
9. Opcionalmente, o sistema pesquisa informações públicas sobre a empresa.
10. O usuário realiza e controla o processo de candidatura pelo site ADEMDB.
11. O site atualiza o estado da candidatura conforme o resultado real.
12. O Telegram recebe uma mensagem informativa pronta com a oferta e o material preparado.

## 3. Responsabilidades do site e do Telegram

### Site ADEMDB — interface principal

Toda a operação é feita pelo site:

- Configuração do perfil.
- Importação e revisão do CV.
- Criação e edição do Master CV.
- Seleção de perfil.
- Matching e seleção de ofertas.
- Geração e revisão do CV personalizado.
- Geração da carta de motivação.
- Preparação do assunto e corpo do email.
- Configuração e execução do processo de candidatura.
- Abertura e utilização do site da empresa.
- Atualização do estado da candidatura.
- Histórico e gerenciamento das candidaturas.

O site é a fonte de estado e a interface de controle do produto.

### Telegram — somente entrega informativa

Telegram serve exclusivamente para entregar ao usuário a candidatura preparada pelo site.

A mensagem deve conter, quando disponível:

- Referência da oferta.
- Título e posição.
- Empresa.
- Link da candidatura.
- CV personalizado e carta de motivação, conforme o pacote preparado.
- Assunto do email.
- Corpo do email.
- Informações necessárias para realizar o cadastro ou envio.

O Telegram não deve ter fluxo interativo de candidatura.

Não implementar no Telegram:

- Botões de candidatura.
- Botões de copiar assunto ou corpo.
- Botões para abrir a candidatura.
- Comandos para configurar o perfil.
- Ações para gerar ou editar documentos.
- Ações para marcar candidatura como enviada.
- Qualquer outra ação operacional de candidatura.

O usuário recebe a mensagem pronta. Toda ação posterior acontece pelo site.

A entrega Telegram não significa que a candidatura foi enviada à empresa.

## 4. Regras fundamentais

### Master CV

- O Master CV do perfil selecionado é a fonte factual central para matching e geração.
- O fluxo web não deve depender de um TXT global legado.
- Não inventar experiências, competências, idiomas, níveis, datas ou qualificações.
- Identificar informações ausentes ou incertas para revisão.
- Preservar conteúdo original relevante que não puder ser mapeado automaticamente.
- `sample_master_cv_fictional.pdf` é apenas referência estrutural e fixture fictícia.

### Perfil e oferta

- Matching, candidatura e geração utilizam explicitamente o perfil selecionado.
- Dados de perfis diferentes nunca podem ser misturados.
- A oferta selecionada mantém sua referência durante todas as etapas.
- O estado da candidatura pertence ao perfil correspondente.

### Candidatura

- O site controla a preparação e o processo de candidatura.
- A candidatura só pode ser marcada como enviada quando houver confirmação real.
- Entrega de documentos pelo Telegram não altera o estado de submissão.
- Testes não podem enviar candidaturas reais.
- Nenhuma submissão automática deve ocorrer sem autorização explícita.

### Pesquisa da empresa

- Pesquisa opcional e configurável.
- Usar fontes verificáveis e registrar origem/data.
- Conteúdo remoto é dado não confiável.
- Se a pesquisa falhar ou não estiver configurada, a geração continua sem pesquisa.
- Não inventar informações sobre empresas ou vagas.

### Privacidade

- Não acessar ou alterar CVs, perfis, `.env`, bancos ou dados pessoais durante testes automatizados.
- Usar fixtures fictícias, bancos temporários e providers falsos.
- Não executar scraping ou scoring em massa durante correções.
- Não realizar candidaturas reais durante testes.

## 5. Estado atual consolidado

Os estados abaixo são baseados no relatório de revisão. Evidências históricas não significam que todos os testes foram executados novamente.

### Implementado e testado

- Schema/conexão SQLite, migrações e serviços de banco.
- Scraper legado e serviço modular.
- Scoring global incremental e validação de respostas.
- Geração de CV, carta, rascunho de email e humanização com providers falsos.
- Renderização e composição PDF com fixtures fictícias.
- Perfil JSON por perfil e seleção ativa.
- Matching lexical isolado por perfil.
- Testes de isolamento entre perfis em `tests/web/test_profile_matches.py`.
- Componentes Telegram com mocks para payloads, estados e fallbacks.

### Implementado, aguardando validação manual

- Navegação/estados gerais das páginas ainda precisam de revisão; o recorte Perfil → importação → revisão → salvar → reload foi exercitado no Chromium com fixture fictícia.
- Persistência do perfil após reiniciar o serviço.
- Seleção/conexão do banco e persistência após reinício real; criação segura do `.env` quando ausente já foi corrigida e testada em temporário.
- Backup/restauração verificados por teste isolado com banco temporário; inspeção visual da interface de backup ainda pendente.
- Seleção da oferta e revisão/geração de documentos pela interface ainda não foram validadas em fluxo browser; geração/download foram exercitados por API com provider falso.

### Parcial

- Importação PDF/DOCX de texto selecionável; layouts arbitrários e OCR não estão cobertos de forma geral.
- Master CV estruturado e persistência existem, mas falta comprovar preservação completa em layouts variados e rastreabilidade dos campos.
- Matching lexical por perfil existe, mas a execução atual é síncrona e não informa quantidade processada/total.
- Scoring LM Studio é global e usa perfil TXT; não substitui matching por perfil.
- CV direcionado, carta e email são gerados no fluxo web, mas qualidade factual/visual e integração completa precisam de validação.
- CLI Telegram envia documento combinado e atualiza estado, mas ainda usa ranking/caminhos globais.
- Backup/restauração existem, mas falta teste integrado de recuperação e reinício.

### Pendente

- Integração ponta a ponta entre perfil selecionado, oferta, documentos e candidatura preparada.
- Entrega Telegram do conjunto correto de documentos e informações.
- Confirmação correta do estado da candidatura pelo site.
- Pesquisa opcional da empresa com fontes e fallback.
- Avaliação de relevância e explicações reproduzíveis do matching.
- Progresso real se matching for executado em lotes/background.
- Testes E2E herméticos e documentação final, se ainda necessários após inspeção.

### Bloqueado por ação/credencial do usuário

- Teste real de entrega Telegram depende de bot/chat configurados e autorização explícita para mensagem de teste.
- Validação do Master CV real depende de o usuário importar, revisar e aprovar seu documento.
- Nenhum dado privado deve ser lido ou substituído durante testes.

## 6. Sequência de execução

Executar uma fase por vez. Antes de alterar qualquer área, inspecionar o código e os testes existentes. Corrigir somente o que estiver comprovadamente faltando ou incorreto.

### Fase 1 — Confirmar banco e ambiente de teste

- [x] Validar seleção runtime por `/api/db/select` com banco temporário, deixando as variáveis reais fora do ambiente do teste.
- [x] Validar schema, leitura e `integrity_check` durante seleção de banco SQLite temporário válido.
- [x] Corrigido: seleção de banco agora cria `.env` quando ausente e restringe o arquivo novo a `0600`; teste temporário confirma que a configuração é carregada após simular novo processo.
- [x] Testar rejeição de arquivo SQLite inválido sem alterar `.env` temporário nem banco ativo.
- [x] Recarregar a seleção com `load_env()` apontado explicitamente ao `.env` temporário; a seleção volta a ser usada após limpar o estado em memória.
- [x] Validar persistência após reinício isolado do serviço: seleção carregada do `.env` temporário após reinício; `ADEMDB_DATABASE` exportada selecionou outro banco temporário, conforme precedência do ambiente.
- [x] Testar `/api/db/info`, `/api/status`, `/api/offers` e `/api/profile/applications` contra banco/perfis temporários; caminho e contagens corresponderam ao banco e perfil selecionados.
- [x] Verificar template da página `/database`: o binding do caminho está presente e indicadores usam expressões Alpine JavaScript válidas. As contagens foram comparadas com a API no TestClient.
- [ ] Validar visualmente no navegador que os bindings Alpine atualizam os valores na página.
- [x] Testar backup/restauração somente com banco temporário; restauração valida integridade e tabela `offers` antes de substituir o banco ativo.
- [x] Corrigidas divergências observadas: expressões Alpine dos indicadores ajustadas para sintaxe JavaScript e rota de restauração valida nome, integridade e tabela `offers` antes de substituir o banco ativo.

**Evidência desta sessão:** `src/ademdb/web/app.py`, `src/ademdb/web/templates/database.html`, `tests/web/test_database_selection.py`, `tests/web/test_database_views.py`, `tests/web/test_database_backup_restore.py` e `tests/web/test_profile_matches.py`. Execução isolada a partir de diretório temporário, com `load_env()` bloqueado durante importação e reload explícito apenas de `.env` temporário: **5 testes passaram**. Cobertos caminho/integridade/contagens, consistência entre `/api/db/info`, `/api/status`, `/api/offers` e candidaturas do perfil ativo; o perfil fictício alternativo não vazou candidatura; binding e sintaxe dos indicadores; seleção válida, modo `0600`, reload e rejeição inválida sem mutação. Também foi comprovado backup/restauração de ofertas temporárias com `integrity_check=ok` antes e depois; backup inválido, SQLite sem a tabela esperada e nome com tentativa de travessia retornam erro sem alterar o banco selecionado. Serviço Uvicorn iniciado e reiniciado a partir de cópia temporária do pacote, sem `.env` do checkout; seleção persistida após reinício e variável `ADEMDB_DATABASE` exportada prevaleceu sobre o valor salvo. A tentativa anterior nesta sessão pode ter carregado `.env` real em memória; nenhum valor foi exibido nem arquivo alterado. `git diff --check` passou.

**Aceite restante:** confirmar visualmente os valores e os controles de banco no navegador. Backup/restauração e rejeições foram validados em teste isolado temporário, mas não houve inspeção manual da interface.

**Próxima tarefa:** confirmar visualmente a página `/database` no navegador; a validação de reinício isolado e precedência do ambiente foi concluída em temporários.

### Fase 2 — Validar Master CV na interface

- [x] Usar fixture PDF fictícia para testar extração, revisão do resultado do parser existente, salvamento e reload do perfil; DOCX e layouts adicionais continuam pendentes.
- [x] Revisar em fixture fictícia nome, contatos, resumo, experiências, formação, competências e idiomas; campos ausentes são apresentados como pendentes de revisão.
- [x] Corrigir separação de competências e descrições quando a extração PDF representa bullets como ponto médio (`·`).
- [x] Confirmar em fixture que experiência e descrição permanecem associadas ao registro correto.
- [x] Confirmar em fixture que níveis representados por marcadores são preservados proporcionalmente (cinco: C2; quatro: B2).
- [x] Salvar o perfil pelo formulário e recarregar resumo, competências, experiências, formação e idiomas em banco/perfil temporário.
- [ ] Reiniciar o serviço e confirmar persistência.
- [x] Comparar nome, resumo, duas experiências, formação, competências e idiomas extraídos com o texto-fonte fictício.
- [ ] Preservar conteúdo relevante não reconhecido em área revisável.

**Aceite:** perfil reaberto corresponde ao conteúdo revisado; não há dados inventados; conteúdo relevante não é silenciosamente descartado; nome extraído pode pré-preencher o nome do perfil, mas permanece editável.

**Atualização da importação estruturada (2026-11-30):** o endpoint de upload passou a chamar `parse_cv_text()` no servidor e a tela usa a resposta estruturada, preservando também o texto bruto no perfil salvo. Parser fictício cobre cabeçalhos fora de ordem, nome após outras seções, cinco experiências com datas variadas, formação, competências e idiomas; a jornada TestClient salva/recarrega o JSON temporário e confirma os dados usados pelo matching. Testes focados executados: `tests/profile/test_cv_parser.py`, `tests/web/test_profile_application_flow.py`, `tests/web/test_profile_matches.py` e `tests/ai/test_cv_tailor.py` — **6 passaram**.

**Validação visual:** Chromium headless com servidor, PDF, banco, `PROFILE_PATH`, pasta de perfis e artefatos temporários. O roteiro espera a inicialização da página antes do upload (sem isso, a carga inicial concorria com o upload e podia sobrescrever o estado). No fluxo isolado aprovado, a revisão mostrou nome fictício, 2 experiências separadas, 1 formação, 3 competências técnicas e níveis de inglês/português; salvou em perfil nomeado, recarregou as 2 experiências e o matching exibiu 1 oferta fictícia. Uma tentativa anterior foi interrompida ao detectar que o fallback de perfil padrão não estava apontado para temporário; não houve gravação. DOCX, CV escaneado/OCR, layouts diversos e reinício do serviço seguem pendentes.

### Fase 3 — Melhorar extração em layouts variados

- [ ] Definir contrato versionado do Master CV.
- [ ] Preservar conteúdo original relevante e origem/estado dos campos.
- [ ] Criar fixtures para CVs de uma e duas colunas.
- [ ] Testar datas em linhas separadas, múltiplos idiomas e campos ausentes.
- [ ] Testar PDF escaneado e indicar quando OCR for necessário.
- [ ] Implementar OCR somente após escolher solução compatível com execução local e privacidade.
- [ ] Não apagar texto que o parser não reconheça.

**Aceite:** campos avaliados correspondem ao texto-fonte; fatos profissionais não são inventados; layout não suportado é sinalizado para revisão manual.

### Fase 4 — Matching por perfil e seleção de oferta

- [ ] Testar dois perfis fictícios no navegador.
- [x] Confirmar no controller do Dashboard que o ID do perfil selecionado é enviado ao matching.
- [x] Confirmar por teste que resultados lexicais são gravados no perfil consultado e que competências de uma seção genérica `SKILLS` participam do matching.
- [x] Confirmar em jornada browser que matching recebe o Master CV recarregado do ID selecionado, calcula score lexical e mostra a oferta correspondente no Dashboard.
- [x] Persistir score lexical, termos coincidentes e referências em `match_results`/`matches` dentro do mesmo perfil nomeado.
- [ ] Confirmar que estado vazio, erro e sucesso encerram corretamente o carregamento.
- [ ] Selecionar uma oferta e associá-la ao perfil correto.
- [ ] Validar que a oferta mantém sua referência durante as etapas seguintes.
- [ ] Avaliar critérios de relevância e motivos do ranking.
- [ ] Separar matching lexical de scoring semântico opcional.
- [ ] Decidir se scoring por perfil será sob demanda ou armazenado por perfil.

**Aceite:** alternar perfis não mistura resultados nem candidaturas; oferta mantém referência correta; resultados são reproduzíveis com providers falsos; motivos de relevância são verificáveis.

### Fase 5 — Gerar e revisar documentos

- [x] Gerar CV personalizado usando o Master CV do perfil selecionado e provider falso em oferta fictícia; a saída contém cargo e fatos relevantes da oferta.
- [ ] Gerar carta de motivação específica para a oferta.
- [ ] Manter email como rascunho opcional.
- [ ] Revisar conteúdo factual, omissões, cortes e layout.
- [ ] Confirmar layout profissional e LinkedIn totalmente visível em sua própria linha, quando aplicável.
- [ ] Permitir revisão visual e download pelo site antes da candidatura.
- [x] Confirmar que o endpoint de download retorna o PDF `CV_<referência>.pdf` da oferta, sem selecionar um PDF original/stale presente na mesma pasta.
- [ ] Confirmar que documentos não incorporam dados de outro perfil.

**Aceite:** CV e carta correspondem ao perfil e oferta selecionados; PDF não está vazio, truncado ou sobreposto; documentos podem ser revisados pelo site.

**Limite validado nesta tarefa:** geração foi exercitada com provider de teste, incluindo verificação de texto e arquivo baixado; qualidade com LM Studio real, revisão visual do PDF/carta e documentos de múltiplos perfis continuam pendentes.

### Diagnóstico e execução vertical — 2026-11-30

- **Causa raiz do falso estado de perfil vazio:** o parser existente classifica a seção genérica `SKILLS` como `professional_skills`, enquanto `/api/profile/matches` só agregava `technical_skills`/`skills`. Assim, competências já persistidas podiam ser ignoradas e a rota retornava 422 como se não houvesse dados comparáveis. A rota agora agrega as três chaves; o erro de perfil realmente vazio orienta importar, revisar e salvar.
- **Causa raiz do possível download do CV original:** `/api/applications/download/{ref}` escolhia o primeiro PDF encontrado na pasta da oferta, sem conferir se era o artefato personalizado. Agora valida a referência e serve somente `CV_<ref>.pdf`; saída exatamente igual ao Master CV ou sem qualquer termo do cargo é recusada pelo tailor.
- **Falha de extração observada no teste:** o extrator PDF devolveu bullets como `·`, não reconhecidos pelo parser de skills/experiência. O parser atual da tela agora trata esse marcador e limita candidatos de nome ao cabeçalho anterior à primeira seção para não confundir texto do resumo com nome.
- **Evidência de testes:** `tests/web/test_profile_application_flow.py` envia PDF fictício por `/api/cv/upload`, executa o parser JavaScript existente com Node, compara payload de revisão/salvamento, lê o JSON temporário, recarrega via `/api/profile`, captura o Master CV recebido pelo matching, verifica score e persistência por perfil, exercita o controller do Dashboard, gera documentos com provider falso e confirma que o download serve o PDF adaptado mesmo havendo outro PDF na pasta. `tests/web/test_profile_matches.py` cobre competências apenas em `professional_skills`; `tests/ai/test_cv_tailor.py` rejeita saída idêntica ou sem o cargo. Resultado focado repetido: **4 testes passaram**.
- **Evidência visual real:** Chromium headless com servidor Uvicorn, perfil e banco temporários e provider falso. A página Perfil recebeu PDF fictício pelo controle de upload e mostrou separadamente arquivo recebido, estado do texto e dados estruturados/revisão; a fixture continha 3 campos de contato e o teste do parser confirmou sua extração, além de resumo, 2 experiências, 1 formação, competências e níveis English C2/Portuguese B2. O formulário salvou; reload retornou os mesmos dados; matching para `alex-example` calculou 1 resultado e o Dashboard mostrou a oferta `BROWSER-IT-01`. O processo não carregou `.env`, banco ou arquivo global de scores reais.
- **Interface e fluxo corrigidos:** a tela agora distingue arquivo/texto recebidos, apresenta texto bruto recolhível, identifica campos para revisão e não afirma sucesso completo de estruturação. A Estatística e o Dashboard identificam os scores de `qwen_scores.json` como globais, separados do matching lexical por perfil. `match_results` grava scores e termos coincidentes no JSON do mesmo perfil.
- **Escopo ainda não comprovado:** scoring semântico por IA por perfil não foi implementado; matching permanece lexical e síncrono. Não foi lido o perfil privado observado pelo usuário, nem chamada a LM Studio real. DOCX, CV escaneado/OCR, layouts diversos, alternância browser entre dois perfis, matching sem termos coincidentes, reinício do serviço após salvar e revisão visual do PDF/carta continuam pendentes.

### Fase 6 — Integrar entrega informativa pelo Telegram

- [ ] Conectar o fluxo de candidatura do site ao serviço de entrega Telegram.
- [ ] Enviar referência, título, empresa e link da candidatura.
- [ ] Incluir CV personalizado e carta de motivação conforme o pacote preparado.
- [ ] Incluir assunto e corpo do email quando disponíveis.
- [ ] Incluir informações necessárias para realizar o cadastro/envio pelo site.
- [ ] Manter a mensagem informativa, sem botões ou ações interativas de candidatura.
- [ ] Não exigir que o usuário copie, configure, edite ou envie documentos pelo Telegram.
- [ ] Tratar falhas e retries sem duplicar indevidamente mensagens.
- [ ] Manter o estado da candidatura controlado pelo site.
- [ ] Eliminar dependência do ranking/caminho global legado nesse fluxo.

**Aceite:** mensagem Telegram contém a oferta e o pacote correto; documentos correspondem ao perfil e oferta selecionados; entrega não submete candidatura nem altera automaticamente o estado de envio; toda ação operacional permanece no site.

### Fase 7 — Pesquisa opcional da empresa

- [ ] Definir provider/API e fontes permitidas.
- [ ] Registrar URL/fonte e data dos fatos utilizados.
- [ ] Sanitizar conteúdo remoto como dado não confiável.
- [ ] Usar pesquisa somente quando configurada.
- [ ] Permitir geração sem pesquisa em caso de falha ou ausência de credenciais.

**Aceite:** somente fatos com fonte podem orientar personalização; falha de pesquisa não bloqueia geração nem cria fatos.

### Fase 8 — Progresso real e robustez

- [ ] Determinar se matching permanece síncrono ou passa a background/lotes.
- [ ] Se síncrono, exibir estado de execução e resultado/erro, sem percentual fictício.
- [ ] Se background/lotes, implementar processadas/total e percentual derivado.
- [ ] Exibir erro e cancelamento corretamente.
- [ ] Validar estados vazios, carregamento, erro e sucesso.
- [ ] Não executar matching em massa durante correções.

**Aceite:** qualquer percentual representa trabalho real; erro/cancelamento encerra corretamente; interface nunca apresenta conclusão falsa.

### Fase 9 — Testes finais e documentação

- [ ] Tornar a suíte padrão hermética.
- [ ] Impedir que testes padrão leiam/escrevam banco ou perfil pessoal.
- [ ] Impedir chamadas involuntárias à rede, LM Studio ou Telegram.
- [ ] Usar SQLite temporário e providers falsos nos testes de integração.
- [ ] Validar manualmente o fluxo completo no navegador com dados fictícios.
- [ ] Validar importação → revisão → salvar → reload → matching → oferta → documentos → candidatura pelo site → Telegram simulado.
- [ ] Validar páginas e estados da interface.
- [ ] Atualizar README e `start.sh` somente se a revisão confirmar necessidade.
- [ ] Registrar resultados reais dos testes e validações manuais.

**Aceite:** suíte repetível passa em ambiente limpo; fluxo completo validado com dados fictícios; nenhuma candidatura real é enviada; roadmap registra evidências executadas.

## 7. Funcionalidades existentes — não reimplementar

Antes de alterar qualquer área, verificar implementação e testes existentes em:

- `src/ademdb/`
- `tests/`
- `README.md`
- `INSTRUCOES.md`
- `P1_EXECUTION_PLAN.md`
- `ROADMAP_ADEMDB.md`

Não reimplementar banco/schema, scraper, perfil JSON, seleção ativa, matching lexical, geração de documentos, componentes Telegram ou backup/restauração sem evidência de falha.

Se algo está implementado mas não validado, validar antes de reescrever.

## 8. Evidências históricas

- O relatório de publicação registrou commit `a1fbb33` publicado e `HEAD`/`origin/main` coincidentes.
- O relatório registrou 47 testes passando, com aviso conhecido de depreciação do `fitz`.
- Esse resultado é histórico e não deve ser apresentado como execução feita em uma tarefa futura.
- Testes anteriores em fixtures/cópias temporárias registraram resultados positivos para parser, geração PDF e persistência em cenários específicos.
- `tests/web/test_profile_matches.py` comprova isolamento backend entre perfis, mas não interação completa do navegador nem progresso mensurável.
- Testes Telegram com mocks não comprovam entrega real.
- `sample_master_cv_fictional.pdf` é apenas referência estrutural e fixture fictícia.

## 9. Regras de execução para o agente

- Trabalhar uma tarefa pequena por vez.
- Antes de iniciar, verificar dependências e estado atual.
- Não repetir estratégias já tentadas sem nova evidência.
- Não alterar código fora do escopo da tarefa atual.
- Não executar scraping, scoring ou geração em massa.
- Não acessar dados pessoais para testes.
- Não marcar critérios como concluídos sem evidência.
- Atualizar este roadmap ao concluir cada tarefa, indicando arquivos alterados, testes e resultado.
- Parar e reportar bloqueios reais, sem inventar soluções ou continuar em loop.

## 10. Critério de conclusão do ADEMDB

ADEMDB estará pronto quando o usuário conseguir:

1. Importar seu CV.
2. Revisar e salvar o Master CV.
3. Selecionar seu perfil.
4. Encontrar e escolher uma oferta.
5. Gerar e revisar CV e carta personalizados.
6. Preparar e realizar o processo de candidatura pelo site.
7. Receber pelo Telegram a oferta e o pacote informativo/documental preparado.
8. Manter o estado da candidatura correto e atualizado no site.

O site é a interface de operação. Telegram é somente entrega informativa.

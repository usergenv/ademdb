# ADEMDB — ADEM Job Database

A local job-search platform for collecting public job listings from the ADEM Luxembourg portal, storing them in SQLite, and preparing job applications with local AI assistance.

Uma plataforma local para coletar ofertas públicas de emprego do portal ADEM Luxembourg, armazená-las em SQLite e preparar candidaturas com assistência de IA local.

## Project status / Estado do projeto

**Current checkpoint:** `96ffc63` — `Add profile, application and legacy scraper workflows`

The project currently includes the legacy-compatible scraper, SQLite database layer, job scoring modules, LM Studio integration, private profile/CV processing, application document generation, and Telegram notification workflows.

O projeto já inclui o scraper compatível com o sistema legado, banco SQLite, módulos de scoring de vagas, integração LM Studio, processamento privado de perfil/CV, geração de documentos de candidatura e fluxos de notificação Telegram.

### Implemented / Implementado

- ADEM job listing scraper and detail scraper.
- Local SQLite database with offer tracking.
- Offer activation/deactivation and update handling.
- Job scoring and candidate selection modules.
- LM Studio provider compatible with the OpenAI API format.
- Private master CV import from PDF and DOCX.
- CV tailoring using local AI.
- PDF generation and formatting for tailored CVs.
- Motivation letter generation using local AI.
- Combining application documents into a single PDF.
- Telegram notification workflow with application-related commands.
- Local email subject and body draft generation module.
- Fictional PDF fixtures and automated tests.

### In progress / Em desenvolvimento

- Integrating AI-generated email subject and body into the complete Telegram application workflow.
- Improving the end-to-end application preparation process.
- Improving job classification and profile-to-offer matching.
- Humanizer module for making generated application text more natural, specific, and less generic while preserving factual accuracy.

## What it does / O que faz

- Collects public job listings from ADEM.
- Stores offers locally in SQLite.
- Saves each offer with its reference, title, URL and listing data.
- Downloads full details of active offers through the legacy scraper.
- Updates existing offers when they appear again.
- Marks offers as inactive when they disappear from a complete listing.
- Provides a reusable Core package for database operations and offer data.
- Includes job scoring and candidate selection modules.
- Includes an AI provider interface and an LM Studio-compatible provider.
- Imports a private master CV from PDF or DOCX.
- Uses local AI to prepare a CV tailored to a specific job offer.
- Generates motivation letters based on the user's profile and offer details.
- Generates application PDFs and combines documents when required.
- Provides Telegram notifications and application workflow commands.
- Generates email subject and body drafts through a local AI module.
- Preserves compatibility with the existing scraper and database structure.

- Coleta ofertas públicas de emprego da ADEM.
- Armazena as ofertas localmente em SQLite.
- Salva referência, título, URL e dados da listagem.
- Baixa os detalhes completos das ofertas ativas através do scraper legado.
- Atualiza ofertas já existentes quando elas aparecem novamente.
- Marca ofertas como inativas quando desaparecem de uma listagem completa.
- Disponibiliza um Core reutilizável para operações de banco e dados das ofertas.
- Inclui módulos de scoring e seleção de oportunidades.
- Inclui uma interface de provider de IA e um provider compatível com LM Studio.
- Importa um CV principal privado em PDF ou DOCX.
- Utiliza IA local para preparar um CV direcionado a uma vaga.
- Gera cartas de motivação com base no perfil e nos dados da oferta.
- Gera PDFs de candidatura e combina documentos quando necessário.
- Disponibiliza notificações Telegram e comandos relacionados ao fluxo de candidatura.
- Gera rascunhos de assunto e corpo de e-mail através de um módulo de IA local.
- Mantém compatibilidade com o scraper e a estrutura de banco existentes.

ADEMDB does **not** automatically submit job applications. The application workflow prepares documents and messages for user review.

O ADEMDB **não envia candidaturas automaticamente**. O fluxo prepara documentos e mensagens para revisão do usuário.

## Architecture / Arquitetura

```text
ADEMDB
├── src/ademdb/
│   ├── core/
│   │   ├── offer.py
│   │   └── database.py
│   ├── ai/
│   │   ├── provider.py
│   │   └── providers/
│   │       └── lm_studio.py
│   ├── profile/
│   │   ├── cv_import.py
│   │   ├── cv_tailor.py
│   │   ├── cv_pdf.py
│   │   └── motivation_letter.py
│   ├── scraper/
│   │   ├── legacy_scraper.py
│   │   └── service.py
│   ├── scoring/
│   │   ├── candidates.py
│   │   ├── legacy_batch.py
│   │   └── service.py
│   ├── notifications/
│   │   └── telegram_legacy.py
│   └── writing/
│       └── email_draft.py
├── tests/
│   ├── ai/
│   └── fixtures/
├── apps/
│   ├── desktop/
│   └── android/
├── services/
│   └── api/
├── adem_scraper.py
└── adem_notify.py
```

The current implementation is based on the existing Python application and legacy-compatible modules. Desktop, Android and API directories are reserved for future development.

A implementação atual é baseada no aplicativo Python existente e em módulos compatíveis com o sistema legado. Os diretórios Desktop, Android e API estão reservados para desenvolvimento futuro.

## Requirements / Requisitos

- Python 3.10 or newer
- Git
- SQLite
- `beautifulsoup4`
- Optional: LM Studio for local AI inference
- Optional: PySide6 for future desktop development

## Installation / Instalação

Clone the repository:

```bash
git clone https://github.com/usergenv/ademdb.git
cd ademdb
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the base package:

```bash
python -m pip install -e .
```

Install optional AI dependencies:

```bash
python -m pip install -e '.[ai]'
```

Install development and test dependencies:

```bash
python -m pip install -e '.[dev]'
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
```

## Scraper usage / Uso do scraper

### First run / Primeira execução

Recommended: limit the number of offer details downloaded:

```bash
python adem_scraper.py --limit 50 --delay 0.5
```

The `--limit 50` option downloads details for up to 50 offers. This avoids downloading thousands of details in a single first run.

A opção `--limit 50` baixa os detalhes de até 50 ofertas, evitando uma primeira execução muito longa.

### Full run / Execução completa

```bash
python adem_scraper.py --delay 0.5
```

Without `--limit`, the scraper downloads all remaining pending details.

Sem `--limit`, o scraper baixa todos os detalhes pendentes restantes.

### Options / Opções

| Option | Description |
|--------|-------------|
| `--limit N` | Maximum number of details to download. `0` means all. |
| `--delay S` | Delay between requests in seconds. Default: `0.5`. |

## Database / Banco de dados

The default database path is:

```text
data/adem_jobs.sqlite3
```

O banco é criado automaticamente na pasta `data/` do projeto.

You can override the database location using the `ADEMDB_DATABASE` environment variable:

```bash
export ADEMDB_DATABASE="$HOME/ademdb_data/adem_jobs.sqlite3"
```

This allows the database to be stored separately from the application source code.

Isso permite manter o banco separado dos arquivos do aplicativo.

### Main table / Tabela principal

The `offers` table stores job listings.

| Field | Description |
|-------|-------------|
| `ref` | Unique offer reference |
| `title` | Offer title |
| `url` | Full offer URL |
| `listing_json` | Raw listing data in JSON |
| `detail_json` | Full offer details in JSON |
| `first_seen` | First detection timestamp |
| `last_seen` | Last update timestamp |
| `active` | `1` = active, `0` = inactive |
| `notification_state` | Telegram notification status |
| `telegram_message_id` | Telegram message identifier, if sent |
| `submitted` | Whether the application was marked as submitted |
| `submitted_at` | Submission timestamp, when recorded |

The complete offer description is stored inside `detail_json`.

A descrição completa da oferta fica dentro de `detail_json`.

The Core database layer validates listing references and prevents an empty listing from deactivating all existing offers.

O Core valida as referências das ofertas e impede que uma listagem vazia desative todas as ofertas existentes.

## Local AI / LM Studio

ADEMDB includes an AI provider interface and an LM Studio provider compatible with the OpenAI API format.

O ADEMDB inclui uma interface de provider de IA e um provider LM Studio compatível com o formato OpenAI API.

Install the optional AI dependency:

```bash
python -m pip install -e '.[ai]'
```

Configure the environment variables in `.env`:

```env
ADEMDB_LMSTUDIO_BASE_URL=http://127.0.0.1:1234/v1
ADEMDB_LMSTUDIO_MODEL=local-model
ADEMDB_LMSTUDIO_API_KEY=
```

For a remote LM Studio server, set `ADEMDB_LMSTUDIO_BASE_URL` to the server's OpenAI-compatible endpoint.

Para um servidor LM Studio remoto, configure `ADEMDB_LMSTUDIO_BASE_URL` com o endpoint compatível com OpenAI do servidor.

The provider is implemented. Local AI is used by profile and application-document workflows. The complete automated job-classification and ranking workflow is still being developed.

O provider está implementado. A IA local é utilizada nos fluxos de perfil e documentos de candidatura. O fluxo completo de classificação e ranking automático de vagas ainda está em desenvolvimento.

## Profile and CV / Perfil e CV

ADEMDB supports importing a private master CV from PDF or DOCX.

O ADEMDB permite importar um CV principal privado em PDF ou DOCX.

The master CV is used as the factual source for application documents. Generated documents must not invent qualifications, work experience, language skills or other personal details.

O CV principal é utilizado como fonte factual para os documentos de candidatura. Os documentos gerados não devem inventar qualificações, experiência profissional, idiomas ou outros dados pessoais.

### CV tailoring / Adaptação do CV

The CV tailoring workflow uses local AI to adapt the master CV to a specific job offer.

O fluxo de adaptação do CV utiliza IA local para direcionar o CV principal a uma oferta específica.

Generated CV files are stored locally and use private file permissions.

Os CVs gerados são armazenados localmente com permissões de arquivo privadas.

### Motivation letters / Cartas de motivação

The motivation letter module generates a job-specific letter using the private profile and offer information.

O módulo de cartas de motivação gera uma carta específica para a vaga utilizando o perfil privado e as informações da oferta.

The generated letter can be rendered as PDF and combined with other application documents.

A carta gerada pode ser convertida em PDF e combinada com outros documentos de candidatura.

## Email drafts / Rascunhos de e-mail

The local AI email draft module can prepare an email subject and body using the user's profile and job offer context.

O módulo local de rascunhos de e-mail pode preparar assunto e corpo da mensagem utilizando o perfil do usuário e o contexto da oferta.

The module is implemented and tested. Integration into the complete Telegram application workflow remains pending.

O módulo está implementado e testado. A integração no fluxo completo de candidatura pelo Telegram ainda está pendente.

## Telegram notifications / Notificações Telegram

The optional `adem_notify.py` script supports previewing offers and the legacy Telegram notification workflow.

O script opcional `adem_notify.py` permite pré-visualizar ofertas e utilizar o fluxo legado de notificações Telegram.

### Configuration / Configuração

Copy the example environment file:

```bash
cp .env.example .env
```

Set your Telegram bot token and chat ID in `.env`.

Configure o token do bot Telegram e o ID do chat no arquivo `.env`.

Keep `.env` private. It is ignored by Git.

Mantenha o `.env` privado. Ele é ignorado pelo Git.

### Preview offers / Pré-visualizar ofertas

Preview up to 10 pending offers without sending messages:

```bash
python adem_notify.py --limit 10
```

### Filter offers / Filtrar ofertas

Use `--keywords` to filter offer titles using comma-separated terms. Matching is case-insensitive; any matching term includes the offer.

```bash
python adem_notify.py --limit 10 --keywords "helpdesk,IT support,serveur,barista"
```

### Send notifications / Enviar notificações

Send up to 10 pending offers:

```bash
python adem_notify.py --limit 10 --send
```

Only use `--send` when you intend to send messages. Successfully sent offers are marked as `notified` in the local database to avoid duplicate notifications.

Use `--send` somente quando quiser enviar mensagens. As ofertas enviadas com sucesso são marcadas como `notified` no banco local para evitar notificações duplicadas.

The notifier does not submit job applications. It sends offer information and supports application preparation workflows.

O notifier não envia candidaturas. Ele envia informações das ofertas e dá suporte aos fluxos de preparação de candidatura.

## Privacy and local data / Privacidade e dados locais

The following data should remain local and must not be committed to the repository:

- Personal master CV
- Imported profile data
- Tailored CVs and motivation letters
- Generated application PDFs
- SQLite database files
- `.env` files and Telegram credentials
- Personal application history

Os seguintes dados devem permanecer locais e não devem ser enviados ao repositório:

- CV principal pessoal
- Dados de perfil importados
- CVs adaptados e cartas de motivação
- PDFs de candidatura gerados
- Arquivos de banco SQLite
- Arquivos `.env` e credenciais Telegram
- Histórico pessoal de candidaturas

The repository contains fictional PDF fixtures for testing only.

O repositório contém apenas PDFs fictícios utilizados como fixtures de teste.

## Development and tests / Desenvolvimento e testes

Install development dependencies:

```bash
python -m pip install -e '.[dev]'
```

Run the test suite:

```bash
PYTHONPATH=src pytest -q
```

The test suite covers configuration, database operations, offer handling, legacy scraper compatibility, LM Studio, CV processing, motivation letter generation, email drafts and PDF combining.

A suíte de testes cobre configuração, operações de banco, processamento de ofertas, compatibilidade com o scraper legado, LM Studio, processamento de CV, geração de cartas de motivação, rascunhos de e-mail e combinação de PDFs.

## Roadmap / O que falta implementar

### Next steps / Próximos passos

- [ ] Integrate AI-generated email subject and body into the Telegram application workflow.
- [ ] Add a humanizer module for motivation letters and email drafts, preserving factual accuracy.
- [ ] Complete end-to-end job classification and profile-to-offer matching.
- [ ] Improve candidate ranking and explain why each offer is recommended.
- [ ] Add a clear review step before the user marks an application as submitted.
- [ ] Improve documentation for configuration and application workflow commands.
- [ ] Continue expanding automated tests for the complete application flow.

- [ ] Integrar assunto e corpo de e-mail gerados por IA ao fluxo de candidatura do Telegram.
- [ ] Implementar um módulo humanizer para cartas e e-mails, mantendo a precisão factual.
- [ ] Completar a classificação automática de vagas e o matching entre perfil e oferta.
- [ ] Melhorar o ranking de oportunidades e explicar por que cada vaga foi recomendada.
- [ ] Adicionar uma etapa clara de revisão antes de marcar uma candidatura como enviada.
- [ ] Melhorar a documentação de configuração e dos comandos do fluxo de candidatura.
- [ ] Expandir os testes automatizados do fluxo completo de candidatura.

### Future application interfaces / Interfaces futuras

- Desktop application
- Android application
- Local or remote API

These interfaces are planned and are not part of the current completed workflow.

Essas interfaces estão planejadas e ainda não fazem parte do fluxo concluído.

## Complete workflow / Fluxo completo

1. Collect job listings from ADEM.
2. Store offers in the local SQLite database.
3. Download offer details.
4. Score and select candidate offers.
5. Use the private master CV to prepare a tailored CV.
6. Generate a motivation letter.
7. Prepare an email draft.
8. Review the generated documents and message.
9. Submit the application manually and record its status.

1. Coletar ofertas da ADEM.
2. Armazenar as ofertas no banco SQLite local.
3. Baixar os detalhes das ofertas.
4. Pontuar e selecionar oportunidades.
5. Utilizar o CV principal privado para preparar um CV direcionado.
6. Gerar uma carta de motivação.
7. Preparar um rascunho de e-mail.
8. Revisar os documentos e a mensagem gerados.
9. Enviar a candidatura manualmente e registrar seu estado.

Job collection, scoring, profile analysis and document generation are separate workflows. Application submission remains under the user's control.

A coleta, pontuação, análise de perfil e geração de documentos são fluxos separados. O envio da candidatura permanece sob controle do usuário.

## Responsible use / Uso responsável

Respect the ADEM website's terms and avoid excessive requests. Use a reasonable delay between requests. For slower and more conservative scraping, use:

```bash
python adem_scraper.py --delay 1.0
```

Respeite os termos do site ADEM e evite requisições excessivas. Utilize um intervalo razoável entre as requisições.

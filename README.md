# ADEMDB — ADEM Job Database

A local job-search platform for collecting public job listings from the ADEM Luxembourg portal, storing them in SQLite, and preparing job applications with local AI assistance.

Uma plataforma local para coletar ofertas públicas de emprego do portal ADEM Luxembourg, armazená-las em SQLite e preparar candidaturas com assistência de IA local.

## Getting Started / Primeiros Passos

### 1. Install dependencies

```bash
cd ademdb_upstream_review
python -m venv .venv
source .venv/bin/activate
pip install -e '.[ai,dev]'
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your Telegram bot token and chat ID
# Ensure LM Studio is running at http://127.0.0.1:1234/v1
```

### 3. Import your CV (one-time)

Place your master CV as `data/private/master_cv.pdf` or `data/private/master_cv.docx`, then generate the candidate profile:

```bash
PYTHONPATH=src python -c "
from ademdb.profile.cv_import import import_cv
import_cv('data/private/master_cv.pdf', 'data/private/candidate_profile.txt')
"
```

### 4. Collect job listings (one-time or periodic)

```bash
# First run: limit details to avoid long downloads
PYTHONPATH=src python adem_scraper.py --limit 50 --delay 0.5

# Full run: download all remaining details
PYTHONPATH=src python adem_scraper.py --delay 0.5
```

### 5. Score offers (one-time, then incremental)

```bash
# Run scoring — saves to data/qwen_scores.json
# Subsequent runs only score new offers with details
PYTHONPATH=src python -m ademdb.scoring.service
```

This scores all offers that have `detail_json` filled (>50 chars). With the available scored offers, the ranking is ready.

### 6. Preview top offers via Telegram

```bash
# Preview top 10 offers (no messages sent)
PYTHONPATH=src python -m ademdb.notifications.telegram_legacy notify --top 10
```

This generates CV, motivation letter, combined PDF, and email draft for each offer, then sends them to your Telegram chat with inline copy buttons.

### 7. Run tests

```bash
PYTHONPATH=src pytest -v --tb=short
```

---

## Telegram Commands / Comandos do Telegram

The Telegram bot supports these commands and inline buttons:

| Command | Description |
|---------|-------------|
| `/notify --top N` | Send top N offers via Telegram (default: 5) |
| `/enviados` | List submitted applications |
| `/submit <REF>` | Mark application as submitted |
| `/undo <REF>` | Undo submitted status |
| `/status` | Show project status summary |

### Inline buttons on notification messages

Each notification message includes:
- **📋 Copy subject** — copies the email subject to clipboard (Telegram copyText)
- **📋 Copy email body** — copies the email body (if ≤256 chars)
- **📋 Copy recipient** — copies the application email address
- **🔗 Open application** — opens the offer URL in browser
- **✅ Mark as sent** / **↩️ Undo sent** — updates database and Telegram message

### Workflow

1. Run `notify --top N` to receive offers in Telegram
2. Copy subject, body, and recipient using inline buttons
3. Attach the combined PDF (CV + motivation letter) to your email
4. Send the email manually to the employer
5. Press **✅ Mark as sent** in Telegram to record the submission
6. Use `/enviados` to see all submitted applications

## Project status / Estado do projeto

**Current checkpoint:** 2026-11-30 — Web app + Fase H validation complete

The project includes the legacy-compatible scraper, SQLite database layer, job scoring modules, LM Studio integration, private profile/CV processing, application document generation, Telegram notification workflows, and a full web application with 8 pages and 28+ API endpoints. The automated test suite passes.

O projeto já inclui o scraper compatível com o sistema legado, banco SQLite, módulos de scoring de vagas, integração LM Studio, processamento privado de perfil/CV, geração de documentos de candidatura e fluxos de notificação Telegram.

### Implemented / Implementado

- ADEM job listing scraper and detail scraper.
- Local SQLite database with offer tracking (sample offers).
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
- Humanizer module for motivation letters and email drafts.
- **Web application** with 8 pages, 28+ API endpoints, dark theme UI.
- **AI provider configuration page** (LM Studio / Gemini / Anthropic).
- **Applications generation flow** (CV → letter → email via web API).
- Score enrichment in offers API and detail pages.
- Activity log with filters and JSON export.
- Database backup/restore/reset functionality.
- Fictional PDF fixtures and 46 automated tests (all passing).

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
│   ├── writing/
│   │   └── email_draft.py
│   └── web/
│       ├── app.py          # FastAPI application (28+ routes)
│       └── templates/      # Jinja2 HTML templates (11 pages)
├── tests/
│   ├── ai/
│   ├── core/
│   ├── notifications/
│   ├── scoring/
│   ├── scraper/
│   ├── fixtures/
│   ├── test_e2e.py
│   └── test_pdf_combining.py
├── data/
│   ├── adem_jobs.sqlite3   # Main database
│   ├── qwen_scores.json    # Scoring output (sample scores)
│   ├── private/            # Candidate profile & master CV
│   └── applications/       # Generated application documents
├── apps/
│   ├── desktop/
│   └── android/
├── services/
│   └── api/
├── adem_scraper.py
├── adem_notify.py
└── README.md
```

The current implementation includes the legacy-compatible scraper, SQLite database layer, job scoring modules, LM Studio integration, private profile/CV processing, application document generation, Telegram notification workflows, and a full web application with FastAPI + Jinja2.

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

The `telegram_legacy.py` module provides the complete Telegram notification workflow, now powered by `qwen_scores.json` for ranking.

O módulo `telegram_legacy.py` fornece o fluxo completo de notificações Telegram, agora alimentado por `qwen_scores.json` para ranking.

### Configuration / Configuração

Copy the example environment file:

```bash
cp .env.example .env
```

Set your Telegram bot token and chat ID in `.env`.

Configure o token do bot Telegram e o ID do chat no arquivo `.env`.

Keep `.env` private. It is ignored by Git.

Mantenha o `.env` privado. Ele é ignorado pelo Git.

### How ranking works / Como funciona o ranking

The notifier reads scores from `data/qwen_scores.json` (primary) or `_final_results.json` (fallback). Offers are ranked by `career_score + job_score` — the combined compatibility score.

O notificador lê os scores de `data/qwen_scores.json` (primário) ou `_final_results.json` (fallback). As ofertas são ranqueadas por `career_score + job_score` — a pontuação combinada de compatibilidade.

### Send notifications / Enviar notificações

Send up to N offers via Telegram:

```bash
PYTHONPATH=src python -m ademdb.notifications.telegram_legacy notify --top 5
```

Only use `--top N` when you intend to send messages. Successfully sent offers are marked as `notified` in the local database to avoid duplicate notifications.

Use `--top N` somente quando quiser enviar mensagens. As ofertas enviadas com sucesso são marcadas como `notified` no banco local para evitar notificações duplicadas.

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

## Web Application / Aplicação Web

ADEMDB includes a web-based interface for browsing offers, generating application documents, and managing your job search — all running locally.

O ADEMDB inclui uma interface web para navegar ofertas, gerar documentos de candidatura e gerenciar sua busca por emprego — tudo rodando localmente.

### Starting the Web App / Iniciar a Aplicação Web

```bash
cd ademdb_upstream_review
source .venv/bin/activate
export PYTHONPATH=src
uvicorn ademdb.web.app:app --host 127.0.0.1 --port 8000
```

Then open **http://127.0.0.1:8000** in your browser.

Depois abra **http://127.0.0.1:8000** no seu navegador.

### Pages / Páginas

| Page | Description |
|------|-------------|
| `/` | Dashboard with metrics (offers, scores, notifications) |
| `/offers` | Paginated offer list with career/job/combined scores |
| `/offer/{ref}` | Full offer details with score breakdown and analysis |
| `/profile` | Professional profile view + CV upload (PDF/DOCX) |
| `/database` | Database info, backup, restore, reset |
| `/applications` | Generate CV, motivation letter, and email for selected offers |
| `/statistics` | Funnel, score distributions, LM Studio & Telegram status |
| `/activity` | System activity log with filters and JSON export |
| `/config/providers` | Unified AI provider configuration (LM Studio / Gemini / Anthropic) |

### AI Provider Configuration / Configuração de Provedores IA

Before generating documents, configure your AI provider on the **Provedores IA** page (`/config/providers`) or via API:

```bash
# View current configuration
curl http://127.0.0.1:8000/api/config/providers

# Save LM Studio configuration
curl -X POST http://127.0.0.1:8000/api/config/providers \
  -H "Content-Type: application/json" \
  -d '{"active_provider": "lm_studio", "lm_studio": {"base_url": "http://127.0.0.1:1234/v1", "model": "local-model"}}'

# Test connection
curl -X POST http://127.0.0.1:8000/api/config/providers/test \
  -H "Content-Type: application/json" \
  -d '{"provider": "lm_studio", "base_url": "http://127.0.0.1:1234/v1", "model": "local-model"}'
```

The configuration is saved to `.env` and persists across server restarts.

A configuração é salva no `.env` e persiste entre reinícios do servidor.

### Generating Documents via API / Gerar Documentos via API

```bash
# Generate CV, letter, and email for selected offers
curl -X POST http://127.0.0.1:8000/api/applications/generate \
  -H "Content-Type: application/json" \
  -d '{"refs": ["OFFER-REF-1", "OFFER-REF-2"]}'

# Download generated PDF for an offer
curl http://127.0.0.1:8000/api/applications/download/OFFER-REF-1 -o application.pdf
```

### Health Check / Verificação de Saúde

```bash
curl http://127.0.0.1:8000/api/health
# Returns: {"database": true, "scores": true, "lm_studio": true, "telegram": true}
```

## Roadmap / O que falta implementar

### Next steps / Próximos passos

- [x] Integrate AI-generated email subject and body into the Telegram application workflow.
- [x] Add a humanizer module for motivation letters and email drafts, preserving factual accuracy.
- [ ] Complete end-to-end job classification and profile-to-offer matching (scoring done for sample offers).
- [x] Improve candidate ranking and explain why each offer is recommended (career_score + job_score).
- [x] Add a clear review step before the user marks an application as submitted.
- [x] Improve documentation for configuration and application workflow commands.
- [ ] Continue expanding automated tests for the complete application flow.

- [ ] Integrar assunto e corpo de e-mail gerados por IA ao fluxo de candidatura do Telegram.
- [x] Implementar um módulo humanizer para cartas e e-mails, mantendo a precisão factual.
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

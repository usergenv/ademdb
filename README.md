# ADEMDB — ADEM Job Database

A local job-search platform for collecting public job listings from the ADEM Luxembourg portal, storing them in SQLite, and preparing the data for AI-assisted job classification.

Uma plataforma local para coletar ofertas públicas de emprego do portal ADEM Luxembourg, armazená-las em SQLite e preparar os dados para classificação assistida por IA.

## What it does / O que faz

- Collects public job listings from ADEM.
- Stores offers locally in SQLite.
- Saves each offer with its reference, title, URL and listing data.
- Downloads full details of active offers through the legacy scraper.
- Updates existing offers when they appear again.
- Marks offers as inactive when they disappear from a complete listing.
- Provides a reusable Core package for database operations and offer data.
- Includes an AI provider interface and an LM Studio-compatible provider.
- Preserves compatibility with the existing scraper and database structure.

- Coleta ofertas públicas de emprego da ADEM.
- Armazena as ofertas localmente em SQLite.
- Salva referência, título, URL e dados da listagem.
- Baixa os detalhes completos das ofertas ativas através do scraper legado.
- Atualiza ofertas já existentes quando elas aparecem novamente.
- Marca ofertas como inativas quando desaparecem de uma listagem completa.
- Disponibiliza um Core reutilizável para operações de banco e dados das ofertas.
- Inclui uma interface de provider de IA e um provider compatível com LM Studio.
- Mantém compatibilidade com o scraper e a estrutura de banco existentes.

The scraper does **not** submit job applications automatically.

O scraper **não envia** candidaturas automaticamente.

## Architecture / Arquitetura

```text
ADEMDB
├── src/ademdb/
│   ├── core/
│   │   ├── offer.py       # Offer data model
│   │   └── database.py    # SQLite operations
│   ├── ai/
│   │   ├── provider.py    # AI provider interface
│   │   └── providers/
│   │       └── lm_studio.py
│   ├── scraper/           # Scraper package
│   └── config.py          # Environment configuration
├── apps/
│   ├── desktop/
│   └── android/
├── services/
│   └── api/
├── tests/
├── adem_scraper.py        # Legacy-compatible scraper
└── adem_notify.py         # Telegram notifications
```

The Core and AI provider interface are available. Desktop, Android and API directories are reserved for future application development.

O Core e a interface de provider de IA já estão disponíveis. Os diretórios Desktop, Android e API estão reservados para desenvolvimento futuro.

## Requirements / Requisitos

- Python 3.10 or newer
- Git
- `beautifulsoup4`
- Optional: LM Studio for local AI inference
- Optional: PySide6 for desktop development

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

On Windows, activate the virtual environment with:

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

The complete offer description is stored inside `detail_json`.

A descrição completa da oferta fica dentro de `detail_json`.

The Core database layer validates listing references and prevents an empty listing from deactivating all existing offers.

O Core valida as referências das ofertas e impede que uma listagem vazia desative todas as ofertas existentes.

## LM Studio / Local AI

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

The provider is implemented, but the complete AI job-classification workflow is still under development.

O provider já está implementado, mas o fluxo completo de classificação de vagas por IA ainda está em desenvolvimento.

## Telegram notifications / Notificações Telegram

The optional `adem_notify.py` script can preview active offers with downloaded details and send them to a Telegram chat.

O script opcional `adem_notify.py` permite pré-visualizar ofertas ativas com detalhes baixados e enviá-las para um chat do Telegram.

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

### Send notifications / Enviar notificações

Send up to 10 pending offers:

```bash
python adem_notify.py --limit 10 --send
```

Only use `--send` when you intend to send messages. Successfully sent offers are marked as sent in the local database to avoid duplicate notifications.

Use `--send` somente quando quiser enviar mensagens. As ofertas enviadas com sucesso são marcadas no banco local para evitar notificações duplicadas.

The notifier does not submit job applications. It only sends offer information to Telegram.

O notifier não envia candidaturas. Ele apenas envia informações das ofertas para o Telegram.

## Development and tests / Desenvolvimento e testes

Install development dependencies:

```bash
python -m pip install -e '.[dev]'
```

Run the test suite:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

The tests cover configuration, database operations, legacy scraper compatibility, listing safety and the LM Studio provider.

Os testes cobrem configuração, operações de banco, compatibilidade com o scraper legado, segurança da listagem e o provider LM Studio.

## Complete workflow / Fluxo completo

1. Collect job listings from ADEM.
2. Store the offers in the local SQLite database.
3. Download offer details.
4. Use the stored data with an AI provider to help classify job opportunities.
5. Use a separate AI workflow to analyze your profile and prepare targeted CVs or motivation letters.

1. Coletar ofertas da ADEM.
2. Armazenar as ofertas no banco SQLite local.
3. Baixar os detalhes das ofertas.
4. Utilizar os dados armazenados com um provider de IA para auxiliar na classificação das oportunidades.
5. Utilizar um fluxo de IA separado para analisar o perfil e preparar CVs ou cartas de motivação direcionadas.

Job classification, profile analysis, CV generation and motivation letters are separate workflows and do not automatically submit applications.

A classificação de vagas, análise de perfil, geração de CV e cartas de motivação são fluxos separados e não enviam candidaturas automaticamente.

## Responsible use / Uso responsável

Respect the ADEM website's terms and avoid excessive requests. Use a reasonable delay between requests. For slower and more conservative scraping, use:

```bash
python adem_scraper.py --delay 1.0
```

Respeite os termos do site ADEM e evite requisições excessivas. Utilize um intervalo razoável entre as requisições.

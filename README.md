# ADEMDB — ADEM Job Database

Collects public job listings from the ADEM Luxembourg portal and stores them locally in SQLite.
Coleta ofertas de emprego públicas do portal ADEM (Luxembourg) e as armazena localmente em SQLite.

## What it does / O que faz

- Downloads the current ADEM job listing.
- Saves each offer with reference, title and URL.
- Downloads full details of each active offer.
- Automatically updates on subsequent runs (only what is missing).
- Marks as inactive offers that no longer appear in the listing.

The scraper **does not send** applications automatically. It only collects and stores data for later use.

O scraper **não envia** candidaturas automaticamente. Ele apenas coleta e armazena os dados para uso posterior.

## Requisitos

- Python 3.10+
- `beautifulsoup4`

## Instalação

```bash
pip install beautifulsoup4
```

## Uso

### Primeira execução (recomendado: limitado)

```bash
python adem_scraper.py --limit 50 --delay 0.5
```

O `--limit 50` baixa detalhes de até 50 ofertas. Isso evita que a primeira execução tente baixar milhares de detalhes de uma vez.

### Execução completa

```bash
python adem_scraper.py --delay 0.5
```

Sem `--limit`, o scraper baixa todos os detalhes pendentes restantes.

### Opções

| Opção | Descrição |
|-------|-----------|
| `--limit N` | Baixa no máximo N detalhes nesta execução (0 = todas) |
| `--delay S` | Intervalo entre requisições em segundos (padrão: 0.5) |

## Estrutura de arquivos

```
adem_scraper.py          # Scraper principal
data/                    # Criada automaticamente pelo scraper
  adem_jobs.sqlite3      # Banco SQLite com as ofertas
INSTRUCOES.md            # Instruções detalhadas de uso
README.md                # Este arquivo
```

## Banco de dados

O banco é criado automaticamente em `data/adem_jobs.sqlite3` na pasta do projeto.

Tabela `offers`:

| Campo | Descrição |
|-------|-----------|
| `ref` | Referência única da vaga |
| `title` | Título da oferta |
| `url` | URL completa da vaga |
| `listing_json` | Dados brutos da listagem (JSON) |
| `detail_json` | Detalhes completos da vaga (JSON) |
| `first_seen` | Data/hora da primeira detecção |
| `last_seen` | Última atualização |
| `active` | 1 = ativa, 0 = removida da listagem |

A descrição completa fica dentro de `detail_json`.

## Complete flow / Fluxo completo

1. Install the dependency: `pip install beautifulsoup4`
2. Run the scraper to collect job offers
3. Use the data with your favourite AI agent to classify jobs, generate targeted CVs and cover letters

Job classification, profile analysis, CV generation and cover letters are tasks that the agent can perform separately from the stored data.

1. Instale a dependência: `pip install beautifulsoup4`
2. Execute o scraper para coletar as ofertas
3. Use os dados com seu agente de IA favorito para classificar vagas, gerar CVs direcionados e cartas de motivação

A classificação das vagas, análise de perfil, geração de CV e cartas de motivação são tarefas que o agente pode realizar separadamente a partir dos dados armazenados no banco.

## Aviso

Respeite os termos do site ADEM e evite requisições excessivas. Use `--delay 1.0` para maior segurança.

## Telegram notifications / Notificações Telegram

The optional `adem_notify.py` script can preview active job offers with downloaded details and send them to a Telegram chat.

O script opcional `adem_notify.py` permite pré-visualizar ofertas ativas com detalhes baixados e enviá-las para um chat do Telegram.

### Configuration / Configuração

1. Copy the example environment file:
   `cp .env.example .env`
2. Edit `.env` and set your Telegram bot token and chat ID.
3. Keep `.env` private. It is ignored by Git.

### Preview offers / Pré-visualizar ofertas

Preview up to 10 pending offers without sending anything:

`python adem_notify.py --limit 10`

### Send notifications / Enviar notificações

Send up to 10 pending offers to Telegram:

`python adem_notify.py --limit 10 --send`

Only use `--send` when you want to send messages. Successfully sent offers are marked as `sent` in the local database to avoid duplicate notifications.

The notifier does not submit job applications. It only sends offer information to Telegram.

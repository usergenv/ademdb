# ADEMDB — Instruções de Uso

Projeto para coletar vagas da ADEM (Luxembourg), classificar compatibilidade e preparar candidaturas com CV direcionado e carta de motivação.

---

## 1. Pré-requisitos

- Python 3.10+
- `beautifulsoup4` — instalar com: `pip install beautifulsoup4`

**Sem Docker, sem GitHub Actions, sem instalador.**

---

## 2. Instalar e executar o scraper

1. Copie `adem_scraper.py` para qualquer pasta.
2. Abra um terminal nessa pasta.
3. Instale a dependência:

```bash
pip install beautifulsoup4
```

4. Execute uma primeira coleta limitada:

```bash
python adem_scraper.py --limit 50
```

O `--limit 50` baixa detalhes de até 50 ofertas pendentes. Isso evita que a primeira execução tente baixar milhares de detalhes de uma vez.

5. Para continuar a coleta, execute novamente:

```bash
python adem_scraper.py
```

Sem `--limit`, o scraper baixa todos os detalhes restantes.

O scraper vai:

- Criar automaticamente a pasta `data/` na mesma pasta do script.
- Criar o banco `adem_jobs.sqlite3` dentro de `data/`.
- Baixar a listagem atual de ofertas da ADEM.
- Salvar cada oferta com referência, título e URL.
- Baixar os detalhes completos de cada vaga ativa (campo `detail_json`).
- Marcar como inativas as vagas que não aparecem mais na listagem.

Execuções seguintes reutilizam o banco existente e baixam apenas o que falta.

### Opções

```bash
python adem_scraper.py --limit 50        # baixa no máximo 50 detalhes nesta execução
python adem_scraper.py --delay 1.0       # intervalo de 1s entre requisições (recomendado)
```

---

## 3. Estrutura do banco de dados

O banco é criado automaticamente em `data/adem_jobs.sqlite3` na pasta do projeto.

Tabela `offers`:

| Campo | Descrição |
|-------|-----------|
| `ref` | Referência única da vaga (ex: `804142`) |
| `title` | Título da oferta |
| `url` | URL completa da vaga |
| `listing_json` | Dados brutos da listagem (JSON) |
| `detail_json` | Detalhes completos da vaga (JSON) — preenchido pelo scraper |
| `first_seen` | Data/hora da primeira detecção |
| `last_seen` | Última atualização |
| `active` | 1 = ativa, 0 = removida da listagem |

A descrição completa fica dentro de `detail_json`, não em uma coluna separada.

---

## 4. Parte 1 — Classificação das vagas

Fluxo para selecionar as melhores oportunidades:

1. Ler ofertas ativas do banco (`WHERE active = 1`).
2. Filtrar vagas relevantes para suporte técnico / informática.
3. Enviar o resumo das vagas filtradas para um modelo de IA (Qwen, DeepSeek ou similar) via endpoint compatível com API OpenAI e pedir um score de compatibilidade de 0 a 10.
4. Selecionar as 10 melhores.

**Exemplo de endpoint LM Studio:** `http://127.0.0.1:<porta>/v1` (consultar o endpoint configurado no computador do usuário — o endereço e porta podem variar).

O scraper **não executa a classificação**. Ele apenas coleta e armazena as ofertas. A análise é feita pelo agente do usuário.

---

## 5. Parte 2 — Preparação de candidaturas

Para cada vaga do Top 10:

1. Verificar se a vaga continua ativa acessando a URL no banco.
2. Pesquisar a empresa (site oficial, atividades, contexto).
3. Ler o CV base e preservar dados reais.
4. Gerar CV direcionado em DOCX com `python-docx`.
5. Converter DOCX → PDF com LibreOffice:

```bash
libreoffice --headless --convert-to pdf CV_direcionado.docx
```

6. Gerar carta de motivação personalizada via IA.
7. Salvar tudo na pasta: `Applications/REF_ADEM/` (ex: `Applications/804142/`).

---

## 6. Perfil do candidato

Substitua os dados abaixo pelo perfil da pessoa que vai usar o projeto.

**Nome:** Alex Example
**Email:** alex@example.invalid
**Telefone:** +000 000 000
**LinkedIn:** https://example.invalid/profile
**Localização:** Example City

### Idiomas
- Example language — B2
- Sample language — A1

### Experiências profissionais
1. Example Company — Sample Role (2020–2022)
2. Fictional Organization — Example Technician (2022–2024)
3. ...

### Formação
- Example Training Program
- Fictional Technical Certificate

---

## 7. Regras importantes

- O scraper **não envia** candidaturas automaticamente.
- Não sobrescrever o CV original.
- Idiomas aparecem apenas na seção Languages, não em Technical Skills.
- Uma bolinha = nível mais baixo (A1). Cinco bolinhas = fluência máxima (C2).
- O CV final deve caber em uma página A4.
- Salvar resultados após cada vaga concluída.

---

## 8. Arquivos do projeto

| Arquivo | Descrição |
|---------|-----------|
| `adem_scraper.py` | Scraper principal — coleta e banco de dados |
| `data/adem_jobs.sqlite3` | Banco SQLite (criado automaticamente pelo scraper) |
| `INSTRUCOES.md` | Este arquivo |

---

## 9. Exemplo de fluxo completo

```bash
# 1. Instalar dependência
pip install beautifulsoup4

# 2. Primeira coleta limitada
python adem_scraper.py --limit 50 --delay 0.5

# 3. Continuar a coleta (baixa todos os detalhes restantes)
python adem_scraper.py --delay 0.5

# 4. Verificar resultados no banco
sqlite3 data/adem_jobs.sqlite3 "SELECT ref, title FROM offers WHERE active = 1 LIMIT 10;"

# 5. Usar os dados com seu agente de IA favorito
```

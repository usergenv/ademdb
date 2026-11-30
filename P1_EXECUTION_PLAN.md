# Plano de Execução — P1: Coleta de Dados Real + Importação CV

> Gerado em 2026-11-29. Baseado na inspeção do estado atual do projeto ADEMDB.

---

## Estado Atual (verificado)

| Item | Status |
|------|--------|
| Testes unitários | ✅ 31/31 passing |
| Banco SQLite (`data/adem_jobs.sqlite3`) | ❌ Não existe |
| CV principal importado | ❌ Não existe |
| Scores (`qwen_scores.json`) | ❌ Não existe |
| `_final_results.json` (legado) | ✅ arquivo de resultados local presente |
| LM Studio | Configuração local; detalhes mantidos fora da documentação pública |
| Telegram config | Configuração local em `.env`, mantida fora do Git |

---

## Operações a Realizar (em ordem)

### Passo 1 — Criar estrutura de diretórios
```bash
mkdir -p ~/ademdb_upstream_review/data/private
```

### Passo 2 — Importar CV principal
**Origem:** CV local privado (detalhes e métricas omitidos)

**Destinos:**
- `data/private/master_cv.pdf` → cópia do PDF original
- `data/private/candidate_profile.txt` → texto extraído do PDF (permissões 0o600)

**Comando:**
```bash
cd /path/to/ademdb_upstream_review
PYTHONPATH=src python3 -c "
from ademdb.profile.cv_import import extract_cv_text, import_cv
import shutil
shutil.copy('/path/to/private_cv.pdf', 'data/private/master_cv.pdf')
import_cv('data/private/master_cv.pdf')
"
```

**Verificação pós-importação:**
- `data/private/candidate_profile.txt` deve existir com ~2500+ chars
- Permissão do arquivo: 0o600

### Passo 3 — Executar scraper modular (coleta de vagas)
**Comando:**
```bash
cd /path/to/ademdb_upstream_review
PYTHONPATH=src python3 src/ademdb/scraper/service.py --limit 50 --delay 0.5
```

**O que será feito:**
1. Conectar ao banco (cria `data/adem_jobs.sqlite3` se não existir)
2. Inicializar schema com migrações automáticas
3. Buscar listagem atual da ADEM (`adem.public.lu`)
4. Salvar ofertas na tabela `offers`
5. Baixar detalhes de até 50 vagas ativas
6. Registrar scan no `scan_log`

**Preservação:** Se o banco já existisse, ofertas existentes seriam atualizadas (mesmo ref) ou mantidas. Vagas removidas da listagem seriam marcadas como inativas (`active=0`).

### Passo 4 — Executar scraper completo (detalhes restantes)
```bash
cd /path/to/ademdb_upstream_review
PYTHONPATH=src python3 src/ademdb/scraper/service.py --delay 0.5
```

**O que será feito:** Baixa detalhes de todas as vagas ativas restantes (sem limite).

### Passo 5 — Validar resultados
```bash
cd /path/to/ademdb_upstream_review
PYTHONPATH=src python3 -c "
from ademdb.core.database import connect
conn = connect()
total = conn.execute('SELECT COUNT(*) FROM offers').fetchone()[0]
active = conn.execute('SELECT COUNT(*) FROM offers WHERE active = 1').fetchone()[0]
with_details = conn.execute('SELECT COUNT(*) FROM offers WHERE detail_json IS NOT NULL AND detail_json != \"\"').fetchone()[0]
print(f'Total ofertas: {total}')
print(f'Ativas: {active}')
print(f'Com detalhes: {with_details}')
conn.close()
"
```

---

## O que NÃO será feito neste P1

- ❌ Scoring com LM Studio (P2)
- ❌ Reavaliação de ofertas antigas
- ❌ Chamadas em lote ao LM Studio
- ❌ Envio via Telegram (P3)
- ❌ Unificação de formatos de scoring (P2)

## Preservação garantida

- Arquivos locais privados de resultados — preservados e fora do Git
- `data/private/master_cv.pdf` — cópia do original, não modificado
- Banco SQLite — criado novo; se já existisse, ofertas existentes são preservadas

## Critérios de sucesso do P1

- [ ] `data/adem_jobs.sqlite3` existe e é acessível
- [ ] `data/private/candidate_profile.txt` existe com texto válido (>2000 chars)
- [ ] `data/private/master_cv.pdf` existe (cópia do original)
- [ ] Ofertas ativas no banco com `detail_json` preenchido
- [ ] Pelo menos 1 scan registrado em `scan_log`

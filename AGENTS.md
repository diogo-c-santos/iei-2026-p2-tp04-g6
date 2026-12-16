# AGENTS.md — Engenharia de Contexto e Guardrails

## 1. Contexto do Projeto
- **UC**: Introdução à Engenharia Informática (IEI) 2026 — Universidade de Aveiro
- **Projeto**: Projetos 02 — **Tema 2: Dashboard Interativo de Geo-Dados** (`TP04` | Grupo `6`, repo `iei-2026-p2-tp04-g6`)
- **Equipa**: Diogo Santos (`139990`, `@diogo-c-santos`) e Tomás Ribeiro (`140400`, `@tomasribeiro23`)
- **Domínio**: Meteorologia e Qualidade do Ar em 20 localidades portuguesas (18 capitais de distrito + Funchal e Ponta Delgada) via API **Open-Meteo**, com cache JSON persistente em volume Docker.

## 2. Arquitetura e Módulos
- `backend/` (`Python 3.12`, `FastAPI`, `Pydantic`, `Pandas`, `httpx`):
  - `app/locations.py`: coordenadas das 20 localidades, códigos WMO e limiares de AQI Europeu (`Boa` <= 40, `Moderada` <= 60, `Fraca` > 60).
  - `app/cleaning.py`: validação de coordenadas (`[-90, 90]`, `[-180, 180]`), remoção de duplicados/temperaturas nulas, imputação segura (`humidity_pct` permanece `None` se todos os valores faltarem) e saída JSON sem `NaN`.
  - `app/services.py`: recolha em lote Open-Meteo, escrita atómica da cache (`tempfile.mkstemp` + `os.replace`) protegida por `threading.Lock` e *fallback* para `stale-cache` em `httpx.HTTPError`.
  - `app/analytics.py` & `app/main.py`: endpoints `GET /api/health`, `GET /api/data` e `GET /api/stats` (ambos com filtros `region`, `air_quality`, `search` e `refresh`).
  - `tests/`: suite `pytest` isolada com `TestClient`, `monkeypatch` e `tmp_path` (zero pedidos de rede externos).
- `frontend/` (`Nginx 1.27 Alpine` + `HTML5`/`CSS3`/`JS` + `Leaflet` + `MarkerCluster` + `Chart.js`):
  - `nginx.conf`: serve estáticos em `/`, `/nginx-health` e faz **Reverse Proxy** de `/api/` para `http://backend:8000/api/`.
  - `public/js/`: `map.js` (popups seguros via `createElement`/`textContent`, `fitBounds` incluindo Ilhas, `ResizeObserver`), `chart.js` (gráfico e KPIs ligados a `/api/stats`, tabela acessível) e `main.js` (`fetch` com debounce e botão *Atualizar dados*).
  - `.dockerignore`: exclui `public/mock-data.json` da imagem de produção.
- `report/` & `Makefile`: `report/relatorio.md` compilado para `report/relatorio.pdf` via `pandoc/latex:latest` (`--platform linux/amd64`).

## 3. Comandos Verificáveis
```bash
# Arrancar e aguardar healthchecks dos dois contentores
docker compose up -d --build --wait

# Correr suite de testes automatizados dentro do contentor backend
docker compose exec -T backend pytest -v

# Validar Reverse Proxy e endpoints da API
curl -fsS http://localhost:8080/nginx-health
curl -fsS http://localhost:8080/api/health
curl -fsS "http://localhost:8080/api/data?region=Centro"
curl -fsS http://localhost:8080/api/stats

# Compilar relatório técnico para PDF (reprodutível via Docker)
make report

# Parar e limpar contentores
docker compose down
```

## 4. Guardrails Técnicos e Regras de IA (IA Condicionada — UA)
- **Proibido *one-shot***: a IA não pode gerar o projeto nem o relatório por inteiro; toda a arquitetura, código e texto são revistos, testados e validados manualmente pela equipa.
- **Segurança Backend/Rede**:
  - Nunca usar `allow_origins=["*"]` no FastAPI; restringir a `ALLOWED_ORIGINS` (`http://localhost:8080`) e manter a porta `8000` apenas interna (`expose`) atrás do Reverse Proxy Nginx.
  - Nunca commitar `.env`, credenciais, `__pycache__`, `.venv` ou ficheiros temporários de cache.
- **Segurança & Acessibilidade Frontend**:
  - Nunca injetar dados da API via `innerHTML`; usar sempre `document.createElement` e `textContent`.
  - Manter conformidade WCAG 2.1 AA (paleta *Okabe-Ito*, `aria-live`, `:focus-visible`, *skip link* e tabela alternativa).
- **Workflow Git**: *Conventional Commits* (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), *feature branches* ligadas a Issues (`Closes #N`) e revisão cruzada antes de *merge* na `main`.
- **Transparência (Relatório)**: registar excertos literais dos prompts mais relevantes e fundamentar criticamente o que foi aceite, adaptado ou rejeitado na **Declaração de Uso de IA**.

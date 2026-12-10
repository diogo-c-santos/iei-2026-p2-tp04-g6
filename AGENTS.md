# AGENTS.md — Contexto e Regras do Projeto

## Contexto
- **UC**: Introdução à Engenharia Informática (IEI) 2026 — Universidade de Aveiro
- **Projeto**: Projetos 02 — **Tema 2: Dashboard Interativo de Geo-Dados** (`TP04` | Grupo `6`)
- **Domínio**: Meteorologia e Qualidade do Ar em localidades portuguesas via API **Open-Meteo**, com cache JSON persistente em volume Docker.

## Arquitetura Alvo
- `backend/` (`Python 3.12`, `FastAPI`, `Pandas`, `httpx`, `Pydantic`): consulta Open-Meteo, limpa registos inválidos/em falta com Pandas, guarda cache JSON em volume Docker e expõe `GET /api/health`, `GET /api/data` (com filtros) e `GET /api/stats`.
- `frontend/` (`Nginx`, `HTML5`, `CSS3`, `JavaScript`, `Leaflet`, `Leaflet.markercluster`, `Chart.js`): serve a interface estática em `/` e faz **Reverse Proxy** de `/api/` para `http://backend:8000/api/`.
- `docker-compose.yml`: dois contentores (`backend`, `frontend`), rede dedicada, volume para cache e `healthchecks`.
- `backend/tests/`: testes `pytest` (limpeza de dados, filtros, cache e `TestClient` com mocks).
- `report/`: relatório técnico (4–6 páginas) em Markdown (Pandoc) ou LaTeX + PDF compilado e Declaração de Uso de IA.

## Convenções
- **Python**: PEP 8, *type hints*, docstrings curtas e separação por módulos (rotas, serviços, limpeza, schemas).
- **Frontend**: HTML5 semântico e acessível (`aria-*`), CSS3 responsivo e JS modular com tratamento de erros no `fetch()`.
- **Git**: *Conventional Commits* (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), *feature branches*, Pull Requests com revisão cruzada e ligação a Issues (`Closes #N`).

## Regras de IA (IA Condicionada — UA) & Guardrails
- **Proibido *one-shot***: a IA não pode gerar o projeto nem o relatório por inteiro; a arquitetura e a lógica central são do grupo.
- **Compreensão obrigatória**: todo o código e configuração devem ser revistos, testados e compreendidos pela equipa.
- **Segurança**: evitar `Access-Control-Allow-Origin: *` (privilegiar Reverse Proxy Nginx/origens restritas); nunca commitar `.env`, credenciais ou ficheiros temporários de cache.
- **Declaração de Uso de IA**: guardar excertos dos prompts relevantes e justificar criticamente o que foi aceite, adaptado ou rejeitado.

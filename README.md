# Dashboard Interativo de Geo-Dados (Open-Meteo)

IEI 2026 — Universidade de Aveiro | Projeto 02, **Tema 2**: Dashboard web em Docker Compose para visualização de dados meteorológicos e de qualidade do ar (API **Open-Meteo**) num mapa interativo.

## Arquitetura

- **Backend (`backend/`)**: `Python` + `FastAPI` + `Pandas` — consulta a API Open-Meteo, limpa registos inválidos/em falta, mantém cache JSON num volume Docker e expõe `/api/health`, `/api/data` (com filtros) e `/api/stats`.
- **Frontend (`frontend/`)**: `Nginx` (Reverse Proxy para `/api/`) + `HTML5`/`CSS3`/`JS` + `Leaflet` (`MarkerCluster`) + `Chart.js`.
- **Qualidade**: *Healthchecks* no `docker-compose.yml` e testes automatizados com `pytest`.

## Estrutura do Repositório

```text
iei-2026-p2-tp04-g6/
├── backend/            # API FastAPI, limpeza Pandas, cache JSON e testes pytest
├── frontend/           # Interface Leaflet/Chart.js e Reverse Proxy Nginx
├── report/             # Fonte do relatório (Markdown/LaTeX) e PDF final
├── docker-compose.yml  # Orquestração dos serviços, volume e healthchecks
├── AGENTS.md           # Contexto do projeto, convenções e regras de IA
├── LICENSE             # Licença MIT
└── README.md           # Documentação e instruções de execução
```

## Como Executar

1. Clonar o repositório:
   ```bash
   git clone git@github.com:diogo-c-santos/iei-2026-p2-tp04-g6.git
   cd iei-2026-p2-tp04-g6
   ```
2. Iniciar os contentores (`make up` ou `docker compose up -d --build`):
   ```bash
   docker compose up -d --build
   ```
3. Abrir `http://localhost:8080` (API em `http://localhost:8080/api/data` e `http://localhost:8080/api/stats`).
4. Correr testes automatizados do backend (`make test`):
   ```bash
   docker compose exec backend pytest -v
   ```
5. Compilar o relatório técnico em PDF (`report/relatorio.pdf`):
   ```bash
   make report
   ```
6. Parar os contentores (`make down`):
   ```bash
   docker compose down
   ```

## Equipa (TP04 — Grupo 6)

| Nome | NMec | GitHub |
| :--- | :--- | :--- |
| Diogo Santos | 139990 | [@diogo-c-santos](https://github.com/diogo-c-santos) |
| Tomás Ribeiro | 140400 | [@tomasribeiro23](https://github.com/tomasribeiro23) |

---

Regras de desenvolvimento e IA em [`AGENTS.md`](./AGENTS.md) | Licença [`MIT`](./LICENSE).

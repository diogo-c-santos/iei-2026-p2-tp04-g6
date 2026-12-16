---
title: "Dashboard Interativo de Geo-Dados (Meteorologia e Qualidade do Ar)"
subtitle: "Introdução à Engenharia Informática — Projeto 02 (Tema 2)"
author:
  - "Diogo Santos (NMec 139990)"
  - "Tomás Ribeiro (NMec 140400)"
date: "Dezembro de 2026"
---

# 1. Introdução e Enquadramento

A monitorização de variáveis meteorológicas e de qualidade do ar tem impacto direto no planeamento urbano, na mobilidade e na saúde pública. Embora existam dados abertos disponíveis em tempo real, a sua consulta em bruto através de múltiplos pedidos a APIs externas dificulta a análise comparativa entre regiões.

Este projeto, desenvolvido no âmbito da unidade curricular de Introdução à Engenharia Informática (IEI) da Universidade de Aveiro (Turma `TP04`, Grupo `6` / `g6`), implementa o **Tema 2 (Dashboard Interativo de Geo-Dados)**. O objetivo principal é disponibilizar uma aplicação web contentorizada em **Docker Compose** que recolhe, limpa e apresenta dados georreferenciados de meteorologia e qualidade do ar para **20 localidades portuguesas** (as 18 capitais de distrito de Portugal Continental, Funchal e Ponta Delgada), agrupadas em seis regiões (`Norte`, `Centro`, `Lisboa`, `Alentejo`, `Algarve` e `Ilhas`).

As principais tecnologias utilizadas são:

- **Backend**: `Python 3.12`, `FastAPI`, `Pydantic`, `Pandas` e `httpx`, consumindo as APIs públicas gratuitas da **Open-Meteo** (*Forecast* e *Air Quality*, sem necessidade de chave de acesso).
- **Frontend**: `Nginx` (servidor estático e *Reverse Proxy*), `HTML5` semântico, `CSS3` responsivo, `JavaScript` modular (`fetch`/`async`/`await`), `Leaflet`, `Leaflet.markercluster` e `Chart.js`.
- **Qualidade e Operação**: `Docker Compose` com rede dedicada, volume persistente para cache JSON, `healthchecks`, testes automatizados com `pytest` e compilação reprodutível deste relatório via `pandoc/latex`.

# 2. Arquitetura da Solução

A solução segue uma arquitetura multi-serviço composta por dois contentores (`backend` e `frontend`) ligados numa rede *bridge* isolada (`geo_net`), evitando expor diretamente a porta da API ao exterior.

```text
+--------------------+         HTTP :8080          +----------------------------------+
|                    | --------------------------> |  frontend (Nginx 1.27-alpine)    |
|   Navegador Web    |                             |  - /       -> HTML/CSS/JS        |
| (Leaflet+Chart.js) | <-------------------------- |  - /api/*  -> proxy_pass         |
+--------------------+                             +-----------------+----------------+
                                                                     |
                                                          geo_net    | :8000
                                                                     v
+--------------------+     HTTPS (Forecast/AQI)    +----------------------------------+
|  API Open-Meteo    | <-------------------------- |  backend (Python 3.12 + FastAPI) |
| (Dados em Direto)  | --------------------------> |  - Limpeza Pandas (cleaning.py)  |
+--------------------+                             |  - Filtros/Stats (analytics.py)  |
                                                   +-----------------+----------------+
                                                                     |
                                                                     v
                                                   +----------------------------------+
                                                   |  Volume Docker: geo_cache        |
                                                   |  /data/cache/geo_data.json       |
                                                   +----------------------------------+
```

## 2.1 Serviços, Portas, Volumes e Endpoints

| Componente | Tecnologia | Porta / Rede | Função Principal |
| :--- | :--- | :--- | :--- |
| `frontend` | Nginx 1.27 Alpine | `8080:80` (`geo_net`) | Serve a interface web e encaminha `/api/` para `backend:8000`. |
| `backend` | Python 3.12 + FastAPI | `8000` interna (`geo_net`) | Recolha Open-Meteo, limpeza Pandas, cache JSON e API REST. |
| `geo_cache` | Volume Docker | `/data/cache` | Persiste `geo_data.json` com TTL configurável (600 s). |

Os dois serviços incluem `healthchecks` no `docker-compose.yml` (`/api/health` no backend e `/nginx-health` no frontend), garantindo que o contentor `frontend` só arranca após o `backend` estar saudável (`condition: service_healthy`).

A API REST expõe três *endpoints*:

- `GET /api/health`: devolve o estado do serviço e metadados da cache (`exists`, `fresh`, `age_seconds`, `records_count`).
- `GET /api/data`: devolve os registos limpos com suporte para filtragem dinâmica por `region`, `air_quality`, pesquisa textual (`search`) e atualização forçada (`refresh=true`), bem como `available_regions` para sincronização dos filtros na UI.
- `GET /api/stats`: devolve estatísticas globais (`total_locations`, média/mínimo/máximo de temperatura, `global_avg_european_aqi` e distribuição de qualidade do ar) e agregações por região (`by_region`), suportando os mesmos parâmetros (`region`, `air_quality`, `search`, `refresh`) e alimentando diretamente os cartões KPI e o gráfico `Chart.js` no frontend.

## 2.2 Justificação das Decisões Técnicas

1. **Nginx como Reverse Proxy e CORS restrito**: ao unificar `/` e `/api/` na mesma origem (`http://localhost:8080`), o navegador evita pedidos *cross-origin*. Adicionalmente, no FastAPI (`main.py`), `CORSMiddleware` foi restringido à variável `ALLOWED_ORIGINS` (`http://localhost:8080`), e `frontend/.dockerignore` exclui `mock-data.json` da imagem de produção.
2. **Limpeza e validação de dados com Pandas (`cleaning.py`)**: os dados passam por conversão numérica segura (`pd.to_numeric`), validação de coordenadas (`lat` em `[-90, 90]`, `lon` em `[-180, 180]`), remoção de registos sem temperatura ou com `id` duplicado, e imputação segura de valores opcionais (mantendo `humidity_pct` como `None` quando todos os valores faltam, evitando um valor fisicamente implausível de `0%`, e sem gerar `NaN` em JSON).
3. **Cache JSON atómica com `threading.Lock` e *fallback***: a escrita em disco (`services.py`) usa `tempfile.mkstemp` seguido de `os.replace`, protegida por um `threading.Lock` (*double-checked locking*) para impedir chamadas duplicadas à Open-Meteo em pedidos concorrentes quando o TTL expira. Em falha de rede (`httpx.HTTPError`), recorre à última cache válida (*stale-cache*), devolvendo HTTP `503` apenas sem cache local.
4. **Segurança, acessibilidade e responsividade no Frontend**: popups Leaflet são construídos com `document.createElement` e `textContent` (prevenção de XSS); a interface adota HTML5 semântico, *skip link*, `aria-live`, paleta *Okabe-Ito* com diferenciação por forma nos marcadores, `fitBounds` incluindo Portugal Continental e Ilhas (20 marcadores visíveis), `ResizeObserver` no mapa, botão *Atualizar dados* (`?refresh=true`) e tabela alternativa em `<details>`.

# 3. Testes e Resultados

## 3.1 Demonstração Visual da Aplicação

Após o arranque com `docker compose up -d --build --wait`, a aplicação em `http://localhost:8080` apresenta todas as **20 localidades** (incluindo Funchal e Ponta Delgada) agrupadas por proximidade no mapa Leaflet (`MarkerCluster`), os cartões KPI alimentados por `/api/stats` (`20` localidades visíveis, temperatura média de `12.7 °C` e AQI europeu médio de `26.1`), o botão **Atualizar dados** e o gráfico comparativo por região em `Chart.js`.

![Dashboard Interativo em execução via Docker Compose (Portugal Continental e Ilhas)](img/dashboard.png){ width=95% }

## 3.2 Exemplos de Respostas da API (Excertos Resumidos)

Os blocos abaixo representam **excertos resumidos** das respostas JSON reais obtidas via Reverse Proxy Nginx (apenas 1 registo/região incluído por brevidade, omitindo metadados auxiliares como `filters`, `weather_code` e `observed_at`):

Consulta filtrada para a região Centro (`GET /api/data?region=Centro`, 6 registos no total):

```json
{
  "source": "cache",
  "fetched_at_iso": "2026-12-16T12:14:00+00:00",
  "count": 6,
  "total_available": 20,
  "available_regions": ["Alentejo", "Algarve", "Centro", "Ilhas", "Lisboa", "Norte"],
  "records": [
    {
      "id": "aveiro",
      "name": "Aveiro",
      "region": "Centro",
      "lat": 40.6405,
      "lon": -8.6538,
      "temperature_c": 13.1,
      "humidity_pct": 90,
      "wind_speed_kmh": 16.2,
      "precipitation_mm": 0.8,
      "weather_label": "Chuva",
      "european_aqi": 26,
      "air_quality_category": "Boa"
    }
  ]
}
```

Agregação estatística global e por região (`GET /api/stats`, 6 regiões no total):

```json
{
  "source": "cache",
  "total_locations": 20,
  "global_avg_temperature_c": 12.7,
  "global_min_temperature_c": 3.0,
  "global_max_temperature_c": 18.4,
  "global_avg_european_aqi": 26.1,
  "air_quality_distribution": { "Boa": 20 },
  "by_region": [
    {
      "region": "Centro",
      "count": 6,
      "avg_temperature_c": 10.8,
      "min_temperature_c": 5.3,
      "max_temperature_c": 14.6,
      "avg_humidity_pct": 87.3,
      "avg_european_aqi": 25.5
    }
  ]
}
```

## 3.3 Testes Automatizados (`pytest`)

Foram implementados 8 testes unitários e de integração em `backend/tests/test_cleaning.py` e `backend/tests/test_api.py` com `TestClient`, `monkeypatch` e `tmp_path` (sem dependência de rede externa):

- `test_cleaning.py` (4 testes): entrada vazia, remoção de coordenadas inválidas/duplicados, ausência de `NaN` e preservação de `humidity_pct=None` quando todos os campos opcionais faltam, e mapeamento WMO/limiares de AQI.
- `test_api.py` (4 testes): `/api/health`, ciclo recolha/cache/`refresh=true`/filtros em `/api/data`, agregação global/regional/pesquisa em `/api/stats`, e *fallback* para *stale-cache* vs. erro `503`.

Executados dentro do contentor (`docker compose exec -T backend pytest -v`), todos os 8 testes passaram em `0.47s`:

```text
tests/test_api.py::test_health_endpoint PASSED                           [ 12%]
tests/test_api.py::test_data_endpoint_fetch_cache_and_filters PASSED     [ 25%]
tests/test_api.py::test_stats_endpoint PASSED                            [ 37%]
tests/test_api.py::test_upstream_failure_uses_stale_cache_or_returns_503 PASSED [ 50%]
tests/test_cleaning.py::test_clean_geo_records_empty_input PASSED        [ 62%]
tests/test_cleaning.py::test_clean_geo_records_drops_invalid_and_duplicates PASSED [ 75%]
tests/test_cleaning.py::test_clean_geo_records_all_optional_missing_produces_no_nan PASSED [ 87%]
tests/test_cleaning.py::test_wmo_weather_label_and_air_quality_thresholds PASSED [100%]
========================= 8 passed, 1 warning in 0.47s =========================
```

# 4. Dificuldades e Conclusões

Durante o desenvolvimento surgiram obstáculos técnicos reais que motivaram revisões concretas:

- **Sincronização de estrutura no PR `#10`**: numa refatoração intermédia do frontend, os ficheiros JavaScript foram removidos da pasta antiga antes de entrarem em `frontend/public/js/`. A revisão cruzada no GitHub detetou o erro antes do *merge*, evitando 404 nos scripts.
- **Séries vazias e imputação em Pandas**: nos testes com colunas opcionais totalmente nulas, `series.median()` emitia `RuntimeWarning: Mean of empty slice` e a imputação inicial preenchia `humidity_pct` com `0%`. Corrigimos `_safe_median` para verificar `series.dropna().empty` e passámos a manter `humidity_pct` como `None` quando não existem valores válidos.
- **Alinhamento entre `/api/stats` e frontend**: inicialmente o frontend recalculava médias apenas a partir de `/api/data` e o enquadramento inicial do mapa cortava Funchal e Ponta Delgada. Passámos a consumir `/api/stats` (com suporte a `search`) para os KPIs e gráfico, e aplicámos `fitBounds` no arranque e ao limpar filtros.
- **Compatibilidade ARM64 na compilação do relatório**: `pandoc/latex:latest` não disponibiliza manifesto `linux/arm64/v8` (Apple Silicon/OrbStack), resolvido com `--platform linux/amd64` no `Makefile`.
- **Reorganização da equipa**: a redução do grupo de três para dois elementos exigiu redistribuir as *Issues* no GitHub (3 por membro) mantendo o equilíbrio de commits e revisões cruzadas.

Em conclusão, a arquitetura alcançada cumpre integralmente os requisitos do Tema 2 e as extensões opcionais (Reverse Proxy Nginx, `MarkerCluster`, `Chart.js`, acessibilidade WCAG, `pytest`, `healthchecks` e `Makefile`), resultando numa aplicação robusta e facilmente reprodutível.

\newpage

# Anexo: Declaração de Uso de Inteligência Artificial

- **Turma:** TP04 | **Grupo:** g6
- **Membros do Grupo:**
  - Diogo Santos (NMec: 139990)
  - Tomás Ribeiro (NMec: 140400)

1. **Ferramenta(s) utilizada(s):** Gemini (integrado no ambiente de desenvolvimento Antigravity).
2. **Tarefas apoiadas:** Apoio iterativo na arquitetura Docker Compose e Nginx Reverse Proxy; depuração da limpeza Pandas e concorrência na cache; criação de testes `pytest` com *mocks*; revisão de acessibilidade/segurança XSS no frontend; automação do `Makefile` e revisão linguística do relatório.
3. **Excertos de prompts estruturados e justificação crítica (aceites, adaptadas ou rejeitadas):**

   - **Prompt 1 — Limpeza Pandas e valores em falta (`backend/app/cleaning.py`):**
     *"Em `cleaning.py`, a função `clean_geo_records` recebe registos da Open-Meteo que podem ter coordenadas inválidas, duplicados ou `humidity_pct` nulo. Como evitar `NaN` em JSON e o `RuntimeWarning: Mean of empty slice` nos testes com colunas vazias?"*
     - **Decisão crítica (Adaptada / Rejeitada parcialmente):** Aceitámos a validação com `series.dropna().empty` em `_safe_median`, mas **rejeitámos** imputar `0.0` em `humidity_pct` quando toda a série está vazia, pois `0%` de humidade relativa é fisicamente implausível; mantivemos `None` para esse caso e atualizámos `test_cleaning.py`.

   - **Prompt 2 — Construção segura de popups Leaflet (`frontend/public/js/map.js`):**
     *"No `map.js`, preciso de mostrar nome, região, AQI, PM2.5/PM10 e meteorologia num popup Leaflet a partir do JSON de `/api/data`, sem risco de XSS."*
     - **Decisão crítica (Rejeitada alternativa / Aceite versão segura):** Rejeitámos a abordagem habitual de *template strings* HTML interpoladas (vulnerável a injeção se a fonte de dados contiver marcação) e implementámos `criarConteudoPopup` exclusivamente com `document.createElement` e `textContent`, combinando com a paleta *Okabe-Ito* para daltonismo.

   - **Prompt 3 — Escrita atómica e concorrência na cache (`backend/app/services.py`):**
     *"O ficheiro `/data/cache/geo_data.json` é partilhado entre pedidos concorrentes no FastAPI. Como evitar corrupção na escrita e pedidos duplicados à Open-Meteo quando o TTL de 600s expira?"*
     - **Decisão crítica (Aceite e adaptada):** Adotámos escrita atómica com `tempfile.mkstemp` + `os.replace` no mesmo diretório do volume, *fallback* para `stale-cache` em caso de `httpx.HTTPError`, e acrescentámos `_CACHE_LOCK` (`threading.Lock`) com dupla verificação do TTL antes de contactar a API externa.

   - **Prompt 4 — Compilação PDF em Apple Silicon (`Makefile`):**
     *"Ao correr `make report` no OrbStack (macOS ARM64), `pandoc/latex:latest` falha com `no matching manifest for linux/arm64/v8`. Como tornar o `Makefile` portátil entre ARM64 e x86_64?"*
     - **Decisão crítica (Aceite após verificação):** Adicionámos `--platform linux/amd64` ao comando `docker run` no `Makefile` e validámos a geração limpa do PDF (`report/relatorio.pdf`).

4. **Verificação Humana:** O código, as configurações, as análises de dados e o texto submetidos foram integralmente testados, revistos e validados manualmente pelo grupo, garantindo a sua fidelidade aos requisitos técnicos e o seu correto funcionamento.
5. **Responsabilidade e Autoria:** Os autores declaram que compreendem e dominam a totalidade da solução apresentada, assumindo a integral responsabilidade académica pelo código e conteúdo do relatório, e que nenhuma componente foi gerada em regime *one-shot* não verificado.

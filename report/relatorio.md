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

Este projeto, desenvolvido no âmbito da unidade curricular de Introdução à Engenharia Informática (IEI) da Universidade de Aveiro, implementa o **Tema 2 (Dashboard Interativo de Geo-Dados)**. O objetivo principal é disponibilizar uma aplicação web contentorizada em **Docker Compose** que recolhe, limpa e apresenta dados georreferenciados de meteorologia e qualidade do ar para **20 localidades portuguesas** (as 18 capitais de distrito de Portugal Continental, Funchal e Ponta Delgada), agrupadas em seis regiões (`Norte`, `Centro`, `Lisboa`, `Alentejo`, `Algarve` e `Ilhas`).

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
- `GET /api/data`: devolve os registos limpos com suporte para filtragem dinâmica por `region`, `air_quality`, pesquisa textual (`search`) e atualização forçada (`refresh=true`).
- `GET /api/stats`: devolve estatísticas globais (média, mínimo e máximo de temperatura; distribuição por categoria de qualidade do ar) e agregações por região para o gráfico.

## 2.2 Justificação das Decisões Técnicas

1. **Nginx como Reverse Proxy e CORS restrito**: ao unificar `/` e `/api/` na mesma origem (`http://localhost:8080`), o navegador não necessita de pedidos *cross-origin*, eliminando erros de CORS em produção local. Adicionalmente, no FastAPI (`main.py`), `CORSMiddleware` foi restringido à variável `ALLOWED_ORIGINS` (por omissão `http://localhost:8080`), evitando o uso permissivo de `*`.
2. **Limpeza e validação de dados com Pandas (`cleaning.py`)**: os dados recolhidos passam por conversão numérica segura (`pd.to_numeric`), validação de coordenadas geográficas (`lat` em `[-90, 90]`, `lon` em `[-180, 180]`), remoção de registos sem temperatura ou com `id` duplicado, e imputação de valores opcionais em falta (`precipitation_mm`, `wind_speed_kmh`, `humidity_pct`) sem gerar `NaN` inválidos em JSON.
3. **Cache JSON atómica com TTL e *fallback***: a escrita em disco (`services.py`) utiliza um ficheiro temporário seguido de `os.replace`, prevenindo leituras corrompidas. Se a API Open-Meteo falhar (`httpx.HTTPError`), o sistema recorre automaticamente à última cache válida disponível (*stale-cache*), devolvendo HTTP `503` apenas se não existir qualquer cache local.
4. **Acessibilidade e responsividade no Frontend**: a interface utiliza HTML5 semântico, *skip link*, anúncios `aria-live`, paleta de cores *Okabe-Ito* segura para daltonismo com diferenciação por forma nos marcadores, adaptação automática a ecrãs móveis/desktop (`ResizeObserver` no mapa) e tabela alternativa em `<details>` para leitura dos dados do gráfico.

# 3. Testes e Resultados

## 3.1 Demonstração Visual da Aplicação

Após o arranque completo com `docker compose up -d --build --wait`, a aplicação ficou acessível em `http://localhost:8080`, exibindo as 20 localidades agrupadas por proximidade no mapa Leaflet (`MarkerCluster`), os cartões KPI sincronizados (20 localidades visíveis, temperatura média global de `12.1 °C` e AQI europeu médio de `27.4`) e o gráfico comparativo por região em `Chart.js`.

![Dashboard Interativo em execução via Docker Compose](img/dashboard.png){ width=95% }

## 3.2 Exemplos de Respostas da API

A consulta filtrada para a região Centro (`GET /api/data?region=Centro`) devolveu 6 localidades limpas a partir da cache em volume:

```json
{
  "source": "cache",
  "fetched_at_iso": "2026-12-16T11:47:04.468511+00:00",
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
      "air_quality_category": "Boa",
      "pm2_5": 7.9,
      "pm10": 10.3
    }
  ]
}
```

O *endpoint* de estatísticas (`GET /api/stats`) calcula os agregados globais e por região em Pandas:

```json
{
  "source": "cache",
  "total_locations": 20,
  "global_avg_temperature_c": 12.1,
  "global_min_temperature_c": 3.0,
  "global_max_temperature_c": 18.4,
  "air_quality_distribution": { "Boa": 20 },
  "by_region": [
    {
      "region": "Alentejo",
      "count": 3,
      "avg_temperature_c": 12.2,
      "min_temperature_c": 10.4,
      "max_temperature_c": 13.4,
      "avg_humidity_pct": 89.3,
      "avg_european_aqi": 29.7
    }
  ]
}
```

## 3.3 Testes Automatizados (`pytest`)

Foram implementados 8 testes unitários e de integração em `backend/tests/test_cleaning.py` e `backend/tests/test_api.py` utilizando `TestClient` e *mocks* (`monkeypatch` + `tmp_path`) para validar o comportamento sem depender de ligação à Internet:

- `test_cleaning.py` (4 testes): entrada vazia, remoção de coordenadas inválidas/duplicados, imputação quando todos os campos opcionais faltam sem gerar `NaN`, e mapeamento WMO/limiares de AQI.
- `test_api.py` (4 testes): `/api/health`, ciclo recolha/cache/`refresh=true`/filtros em `/api/data`, agregação global e filtrada em `/api/stats`, e *fallback* para *stale cache* vs. erro `503`.

Executados dentro do contentor com `docker compose exec -T backend pytest -v`, todos passaram (`8 passed`):

```text
tests/test_api.py::test_health_endpoint PASSED                           [ 12%]
tests/test_api.py::test_data_endpoint_fetch_cache_and_filters PASSED     [ 25%]
tests/test_api.py::test_stats_endpoint PASSED                            [ 37%]
tests/test_api.py::test_upstream_failure_uses_stale_cache_or_returns_503 PASSED [ 50%]
tests/test_cleaning.py::test_clean_geo_records_empty_input PASSED        [ 62%]
tests/test_cleaning.py::test_clean_geo_records_drops_invalid_and_duplicates PASSED [ 75%]
tests/test_cleaning.py::test_clean_geo_records_all_optional_missing_produces_no_nan PASSED [ 87%]
tests/test_cleaning.py::test_wmo_weather_label_and_air_quality_thresholds PASSED [100%]
========================= 8 passed, 1 warning in 0.49s =========================
```

# 4. Dificuldades e Conclusões

Durante o desenvolvimento surgiram alguns desafios concretos que contribuíram para amadurecer a solução:

- **Sincronização de estrutura entre Backend e Frontend**: numa refatoração intermédia do frontend (PR `#10`), os ficheiros JavaScript foram removidos da pasta antiga antes de serem adicionados em `frontend/public/js/`. A revisão cruzada no GitHub detetou o problema antes do *merge*, evitando que a aplicação entrasse em produção sem scripts.
- **Tratamento de séries vazias em Pandas**: nos testes com todos os valores opcionais ausentes, `series.median()` emitia um `RuntimeWarning: Mean of empty slice` do NumPy. A função `_safe_median` foi corrigida para verificar `series.dropna().empty` antes do cálculo.
- **Compatibilidade ARM64 na compilação do relatório**: a imagem oficial `pandoc/latex:latest` não publica manifesto para `linux/arm64/v8` (Apple Silicon/OrbStack), obrigando à especificação explícita de `--platform linux/amd64` no `Makefile`.
- **Reorganização da equipa**: o grupo passou de três para dois elementos a meio do projeto, exigindo a redistribuição das *Issues* no GitHub para manter o equilíbrio de contribuições e revisões cruzadas.

Em conclusão, a arquitetura alcançada cumpre todos os requisitos funcionais e de qualidade do Tema 2, oferecendo uma plataforma resiliente, acessível, testada automaticamente e facilmente reprodutível através de Docker Compose.

\newpage

# Anexo: Declaração de Uso de Inteligência Artificial

- **Turma:** TP04 | **Grupo:** g06
- **Membros do Grupo:**
  - Diogo Santos (NMec: 139990)
  - Tomás Ribeiro (NMec: 140400)

1. **Ferramenta(s) utilizada(s):** Gemini (integrado no ambiente de desenvolvimento Antigravity).
2. **Tarefas apoiadas:** Apoio iterativo na definição da arquitetura Docker Compose e configuração de *Reverse Proxy* Nginx; depuração de limpeza de dados em Pandas e testes automatizados `pytest`; apoio na revisão de acessibilidade/responsividade no frontend; estruturação do `Makefile` e revisão linguística do relatório.
3. **Excertos de prompts relevantes e justificação crítica (aceites, adaptadas ou rejeitadas):**
   - **Configuração de CORS e Reverse Proxy Nginx:** A sugestão inicial padrão para APIs FastAPI incluía `allow_origins=["*"]`. Rejeitámos a abertura total e adaptámos a solução para restringir `CORSMiddleware` à variável `ALLOWED_ORIGINS` (`http://localhost:8080`), encaminhando `/api/` através do *Reverse Proxy* Nginx.
   - **Engenharia de contexto e controlo de fluxo (`AGENTS.md` e revisão cruzada):** Estruturámos o ficheiro `AGENTS.md` na raiz do repositório com convenções de código, limites de segurança e regras do regime de *IA Condicionada*, garantindo desenvolvimento incremental por *feature branches* e revisão manual antes de cada *merge* (o que permitiu intercetar ficheiros JS em falta no PR `#10`).
   - **Compilação reprodutível do relatório em Apple Silicon:** Quando `docker run pandoc/latex:latest` falhou por ausência de manifesto `arm64`, validámos a adaptação proposta (`--platform linux/amd64` no `Makefile`) e confirmámos a geração correta do PDF.
4. **Verificação Humana:** O código, as configurações, as análises de dados e o texto submetidos foram integralmente testados, revistos e validados manualmente pelo grupo, garantindo a sua fidelidade aos requisitos técnicos e o seu correto funcionamento.
5. **Responsabilidade e Autoria:** Os autores declaram que compreendem e dominam a totalidade da solução apresentada, assumindo a integral responsabilidade académica pelo código e conteúdo do relatório, e que nenhuma componente foi gerada em regime *one-shot* não verificado.

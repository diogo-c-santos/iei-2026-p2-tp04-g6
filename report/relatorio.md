---
title: "Dashboard Interativo de Geo-Dados (Meteorologia e Qualidade do Ar)"
subtitle: "Introdução à Engenharia Informática — Projeto 02 (Tema 2)"
author:
  - "Diogo Santos (NMec 139990)"
  - "Tomás Ribeiro (NMec 140400)"
date: "Dezembro de 2026"
---

# 1. Introdução e Enquadramento

- **[TODO]** Descrever o problema abordado (visualização georreferenciada de dados meteorológicos e de qualidade do ar em Portugal) e os objetivos do projeto.
- **[TODO]** Justificar a escolha da API pública **Open-Meteo** (dados em tempo real sem chave de acesso, cobertura das 20 localidades portuguesas) e resumir as tecnologias utilizadas (`Docker Compose`, `FastAPI`, `Pandas`, `Nginx`, `Leaflet`, `Chart.js`, `pytest`).

# 2. Arquitetura da Solução

- **[TODO]** Incluir diagrama conceptual da arquitetura multi-serviço (contentores `backend` e `frontend`, portas `8080:80` e `8000`, fluxo `Navegador -> Nginx Reverse Proxy (/api/) -> FastAPI -> Open-Meteo`, volume persistente `geo_cache` em `/data/cache` e `healthchecks`).
- **[TODO]** Justificar as principais decisões técnicas:
  - Uso de **Nginx como Reverse Proxy** para unificar `/` e `/api/` na mesma origem (`http://localhost:8080`) e restringir CORS.
  - Limpeza, validação de coordenadas e imputação de valores em falta com **Pandas** (`cleaning.py`).
  - Cache JSON atómica com TTL de 600s e *fallback* para *stale cache* em caso de falha da API externa.

# 3. Testes e Resultados

- **[TODO]** Inserir capturas de ecrã do dashboard em funcionamento (mapa Leaflet com `MarkerCluster`, popups informativos, filtros dinâmicos e gráfico `Chart.js`).
- **[TODO]** Apresentar exemplos reais de respostas JSON obtidas em `GET /api/health`, `GET /api/data?region=Centro` e `GET /api/stats`.
- **[TODO]** Documentar a execução e os resultados dos testes automatizados com `pytest` (`docker compose exec backend pytest -v`).

# 4. Dificuldades e Conclusões

- **[TODO]** Refletir honestamente sobre os obstáculos técnicos encontrados (ex.: alinhamento de schemas entre frontend e backend, gestão da cache/Docker, acessibilidade e responsividade) e as lições aprendidas.

---

# Anexo: Declaração de Uso de Inteligência Artificial

- **Turma:** TP04 | **Grupo:** g06
- **Membros do Grupo:**
  - Diogo Santos (NMec: 139990)
  - Tomás Ribeiro (NMec: 140400)

1. **Ferramenta(s) utilizada(s):** [TODO: indicar modelos/ferramentas utilizados, ex.: Gemini, GitHub Copilot, etc.]
2. **Tarefas apoiadas:** [TODO: discriminar apoio técnico na configuração Docker/Nginx, depuração FastAPI/Pandas, sugestões de testes `pytest` e revisão linguística do relatório.]
3. **Excertos de prompts relevantes e justificação crítica (aceites, adaptadas ou rejeitadas):**
   - **[TODO]** Exemplo 1 (ex.: CORS e Reverse Proxy Nginx — porque restringimos `ALLOWED_ORIGINS` em vez de usar `*`).
   - **[TODO]** Exemplo 2 (ex.: limpeza de dados com Pandas / testes `pytest` — o que foi adaptado ou validado manualmente).
4. **Verificação Humana:** O código, as configurações, as análises de dados e o texto submetidos foram integralmente testados, revistos e validados manualmente pelo grupo, garantindo a sua fidelidade aos requisitos técnicos e o seu correto funcionamento.
5. **Responsabilidade e Autoria:** Os autores declaram que compreendem e dominam a totalidade da solução apresentada, assumindo a integral responsabilidade académica pelo código e conteúdo do relatório, e que nenhuma componente foi gerada em regime *one-shot* não verificado.

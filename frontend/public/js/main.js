const API_URL = '/api/data';
const STATS_API_URL = '/api/stats';
const FALLBACK_MOCK_URL = 'mock-data.json';

let ultimosDadosFiltrados = [];
let ultimasStats = null;
let pesquisaTimer = null;

function filtrarLocalmente(lista, region, airQuality, search) {
  const termo = search.trim().toLowerCase();
  return lista.filter((item) => {
    const cumpreRegiao = !region || String(item.region || '').toLowerCase() === region.toLowerCase();
    const cumpreQualidade = !airQuality || String(item.air_quality_category || '').toLowerCase() === airQuality.toLowerCase();
    const cumprePesquisa = !termo
      || String(item.name || '').toLowerCase().includes(termo)
      || String(item.region || '').toLowerCase().includes(termo);
    return cumpreRegiao && cumpreQualidade && cumprePesquisa;
  });
}

function sincronizarSelectRegioes(availableRegions) {
  if (!Array.isArray(availableRegions) || availableRegions.length === 0) return;
  const select = document.getElementById('filtro-regiao');
  if (!select) return;
  const valorAtual = select.value;

  select.innerHTML = '';
  const optTodos = document.createElement('option');
  optTodos.value = '';
  optTodos.textContent = 'Todas as regiões';
  select.appendChild(optTodos);

  for (const regiao of availableRegions) {
    const opt = document.createElement('option');
    opt.value = regiao;
    opt.textContent = regiao;
    select.appendChild(opt);
  }
  select.value = valorAtual;
}

async function carregarEFiltrarDados(ajustarZoomMapa = false, forcarRefresh = false) {
  const region = document.getElementById('filtro-regiao').value;
  const airQuality = document.getElementById('filtro-qualidade').value;
  const search = document.getElementById('filtro-pesquisa').value.trim();
  const modoGrafico = document.getElementById('tipo-metrica').value;
  const bannerErro = document.getElementById('alerta-erro');
  const pillFonte = document.getElementById('fonte-dados');
  const btnAtualizar = document.getElementById('btn-atualizar');

  const params = new URLSearchParams();
  if (region) params.set('region', region);
  if (airQuality) params.set('air_quality', airQuality);
  if (search) params.set('search', search);

  const dataParams = new URLSearchParams(params);
  if (forcarRefresh) dataParams.set('refresh', 'true');

  const urlData = dataParams.toString() ? `${API_URL}?${dataParams.toString()}` : API_URL;
  const urlStats = params.toString() ? `${STATS_API_URL}?${params.toString()}` : STATS_API_URL;

  try {
    bannerErro.hidden = true;
    if (forcarRefresh && btnAtualizar) {
      btnAtualizar.disabled = true;
      btnAtualizar.textContent = 'A atualizar...';
    }

    let resposta = await fetch(urlData);
    let usouMock = false;

    // Fallback para mock-data.json apenas quando testado num servidor estático sem Nginx/FastAPI (404)
    if (resposta.status === 404) {
      resposta = await fetch(FALLBACK_MOCK_URL);
      usouMock = true;
    }

    if (!resposta.ok) {
      let detalhe = `HTTP ${resposta.status}`;
      try {
        const errJson = await resposta.json();
        if (errJson && errJson.detail) detalhe = errJson.detail;
      } catch (_) {}
      throw new Error(detalhe);
    }

    const payload = await resposta.json();
    const listaBruta = Array.isArray(payload) ? payload : (payload.records || []);

    if (!usouMock && Array.isArray(payload.available_regions)) {
      sincronizarSelectRegioes(payload.available_regions);
    }

    ultimosDadosFiltrados = usouMock
      ? filtrarLocalmente(listaBruta, region, airQuality, search)
      : listaBruta;

    ultimasStats = null;
    if (!usouMock) {
      try {
        const respStats = await fetch(urlStats);
        if (respStats.ok) {
          ultimasStats = await respStats.json();
        }
      } catch (_) {
        ultimasStats = null;
      }
    }

    if (pillFonte) {
      const origem = payload.source || (usouMock ? 'mock-local' : 'api');
      pillFonte.textContent = `Fonte: ${origem}`;
    }

    atualizarMapa(ultimosDadosFiltrados, ajustarZoomMapa);
    atualizarPainelEstatistico(ultimosDadosFiltrados, modoGrafico, ultimasStats);
  } catch (erro) {
    console.error('Falha ao carregar dados:', erro);
    bannerErro.textContent = `Não foi possível obter dados da API: ${erro.message}`;
    bannerErro.hidden = false;
  } finally {
    if (forcarRefresh && btnAtualizar) {
      btnAtualizar.disabled = false;
      btnAtualizar.textContent = 'Atualizar dados';
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  inicializarMapa();

  const filtroRegiao = document.getElementById('filtro-regiao');
  const filtroQualidade = document.getElementById('filtro-qualidade');
  const filtroPesquisa = document.getElementById('filtro-pesquisa');
  const tipoMetrica = document.getElementById('tipo-metrica');
  const btnLimpar = document.getElementById('btn-limpar');
  const btnAtualizar = document.getElementById('btn-atualizar');

  filtroRegiao.addEventListener('change', () => carregarEFiltrarDados(true, false));
  filtroQualidade.addEventListener('change', () => carregarEFiltrarDados(true, false));

  filtroPesquisa.addEventListener('input', () => {
    clearTimeout(pesquisaTimer);
    pesquisaTimer = setTimeout(() => carregarEFiltrarDados(true, false), 250);
  });

  tipoMetrica.addEventListener('change', () => {
    atualizarPainelEstatistico(ultimosDadosFiltrados, tipoMetrica.value, ultimasStats);
  });

  if (btnAtualizar) {
    btnAtualizar.addEventListener('click', () => {
      carregarEFiltrarDados(false, true);
    });
  }

  btnLimpar.addEventListener('click', () => {
    filtroRegiao.value = '';
    filtroQualidade.value = '';
    filtroPesquisa.value = '';
    carregarEFiltrarDados(true, false);
  });

  carregarEFiltrarDados(true, false);
});

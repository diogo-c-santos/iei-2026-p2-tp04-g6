const API_URL = '/api/data';
const FALLBACK_MOCK_URL = 'mock-data.json';

let ultimosDadosFiltrados = [];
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

async function carregarEFiltrarDados(ajustarZoomMapa = false) {
  const region = document.getElementById('filtro-regiao').value;
  const airQuality = document.getElementById('filtro-qualidade').value;
  const search = document.getElementById('filtro-pesquisa').value.trim();
  const modoGrafico = document.getElementById('tipo-metrica').value;
  const bannerErro = document.getElementById('alerta-erro');
  const pillFonte = document.getElementById('fonte-dados');

  const params = new URLSearchParams();
  if (region) params.set('region', region);
  if (airQuality) params.set('air_quality', airQuality);
  if (search) params.set('search', search);

  const urlApi = params.toString() ? `${API_URL}?${params.toString()}` : API_URL;

  try {
    bannerErro.hidden = true;
    let resposta = await fetch(urlApi);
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

    ultimosDadosFiltrados = usouMock
      ? filtrarLocalmente(listaBruta, region, airQuality, search)
      : listaBruta;

    if (pillFonte) {
      const origem = payload.source || (usouMock ? 'mock-local' : 'api');
      pillFonte.textContent = `Fonte: ${origem}`;
    }

    atualizarMapa(ultimosDadosFiltrados, ajustarZoomMapa);
    atualizarPainelEstatistico(ultimosDadosFiltrados, modoGrafico);
  } catch (erro) {
    console.error('Falha ao carregar dados:', erro);
    bannerErro.textContent = `Não foi possível obter dados da API: ${erro.message}`;
    bannerErro.hidden = false;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  inicializarMapa();

  const filtroRegiao = document.getElementById('filtro-regiao');
  const filtroQualidade = document.getElementById('filtro-qualidade');
  const filtroPesquisa = document.getElementById('filtro-pesquisa');
  const tipoMetrica = document.getElementById('tipo-metrica');
  const btnLimpar = document.getElementById('btn-limpar');

  filtroRegiao.addEventListener('change', () => carregarEFiltrarDados(true));
  filtroQualidade.addEventListener('change', () => carregarEFiltrarDados(true));

  filtroPesquisa.addEventListener('input', () => {
    clearTimeout(pesquisaTimer);
    pesquisaTimer = setTimeout(() => carregarEFiltrarDados(true), 250);
  });

  tipoMetrica.addEventListener('change', () => {
    atualizarPainelEstatistico(ultimosDadosFiltrados, tipoMetrica.value);
  });

  btnLimpar.addEventListener('click', () => {
    filtroRegiao.value = '';
    filtroQualidade.value = '';
    filtroPesquisa.value = '';
    carregarEFiltrarDados(false);
  });

  carregarEFiltrarDados(false);
});

const API_URL = 'mock-data.json';

let ultimosDadosFiltrados = [];

async function carregarEFiltrarDados(ajustarZoomMapa = false) {
  const selectRegiao = document.getElementById('filtro-regiao');
  const selectQualidade = document.getElementById('filtro-qualidade');
  const selectMetrica = document.getElementById('tipo-metrica');
  const bannerErro = document.getElementById('alerta-erro');

  const regiao = selectRegiao.value;
  const qualidade = selectQualidade.value;
  const modoGrafico = selectMetrica.value;

  const params = new URLSearchParams();
  if (regiao) params.set('regiao', regiao);
  if (qualidade) params.set('qualidade', qualidade);

  const urlFinal = (!API_URL.endsWith('.json') && params.toString())
    ? `${API_URL}?${params.toString()}`
    : API_URL;

  try {
    bannerErro.hidden = true;

    const resposta = await fetch(urlFinal);
    if (!resposta.ok) {
      throw new Error(`Erro HTTP ${resposta.status} ao consultar dados.`);
    }

    const payload = await resposta.json();
    const listaBruta = Array.isArray(payload) ? payload : (payload.data || []);

    ultimosDadosFiltrados = listaBruta.filter((item) => {
      const cumpreRegiao = !regiao || item.regiao === regiao;
      const cumpreQualidade = !qualidade || item.qualidade === qualidade;
      return cumpreRegiao && cumpreQualidade;
    });

    const unidadePadrao = ultimosDadosFiltrados[0]?.unidade || 'µg/m³';

    atualizarMapa(ultimosDadosFiltrados, ajustarZoomMapa);

    if (typeof atualizarPainelEstatistico === 'function') {
      atualizarPainelEstatistico(ultimosDadosFiltrados, modoGrafico, unidadePadrao);
    }
  } catch (erro) {
    console.error('Falha ao carregar dados:', erro);
    bannerErro.textContent = 'Não foi possível carregar os dados. Verifica se mock-data.json ou a API estão disponíveis.';
    bannerErro.hidden = false;
  }
}

document.addEventListener('DOMContentLoaded', () => {
  inicializarMapa();

  const filtroRegiao = document.getElementById('filtro-regiao');
  const filtroQualidade = document.getElementById('filtro-qualidade');
  const tipoMetrica = document.getElementById('tipo-metrica');
  const btnLimpar = document.getElementById('btn-limpar');

  filtroRegiao.addEventListener('change', () => carregarEFiltrarDados(true));
  filtroQualidade.addEventListener('change', () => carregarEFiltrarDados(true));

  tipoMetrica.addEventListener('change', () => {
    if (typeof atualizarPainelEstatistico === 'function') {
      const unidade = ultimosDadosFiltrados[0]?.unidade || 'µg/m³';
      atualizarPainelEstatistico(ultimosDadosFiltrados, tipoMetrica.value, unidade);
    }
  });

  btnLimpar.addEventListener('click', () => {
    filtroRegiao.value = '';
    filtroQualidade.value = '';
    carregarEFiltrarDados(false);
  });

  carregarEFiltrarDados(false);
});
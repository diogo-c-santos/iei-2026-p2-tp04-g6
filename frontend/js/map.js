let map = null;
let clusterGroup = null;

const COORD_PORTUGAL = [39.6, -8.0];
const ZOOM_INICIAL = 7;

// Liga cada nível de qualidade do ar à respetiva classe CSS
const CLASSES_QUALIDADE = {
  Boa: 'qualidade-boa',
  Moderada: 'qualidade-moderada',
  Fraca: 'qualidade-fraca'
};
function inicializarMapa() {
  map = L.map('map').setView(COORD_PORTUGAL, ZOOM_INICIAL);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);

  // Grupo responsável por agrupar marcadores próximos em clusters
  clusterGroup = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 50,
    spiderfyOnMaxZoom: true
  });

  map.addLayer(clusterGroup);

  // Recalcula o tamanho do mapa automaticamente quando o ecrã muda (Responsividade)
  const mapContainer = document.getElementById('map');
  if ('ResizeObserver' in window && mapContainer) {
    new ResizeObserver(() => map.invalidateSize()).observe(mapContainer);
  } else {
    window.addEventListener('resize', () => map.invalidateSize());
  }
}
function criarIconeQualidade(qualidade) {
  const classe = CLASSES_QUALIDADE[qualidade] || 'qualidade-default';
  return L.divIcon({
    className: 'custom-marker-wrapper',
    html: `<span class="marker-pin ${classe}" aria-hidden="true"></span>`,
    iconSize: [22, 22],
    iconAnchor: [11, 11],
    popupAnchor: [0, -12]
  });
}

function criarConteudoPopup(ponto) {
  const wrapper = document.createElement('div');
  wrapper.className = 'station-popup';

  const titulo = document.createElement('h3');
  titulo.textContent = ponto.nome || 'Estação sem nome';

  const badge = document.createElement('span');
  const classeBadge = CLASSES_QUALIDADE[ponto.qualidade] || 'qualidade-default';
  badge.className = `badge ${classeBadge}`;
  badge.textContent = `Qualidade: ${ponto.qualidade || 'N/D'}`;

  const lista = document.createElement('dl');
  lista.className = 'popup-details';

  const campos = [
    ['Região', ponto.regiao || 'N/D'],
    ['Poluente', ponto.poluente || 'Índice Geral'],
    ['Medição', `${ponto.valor ?? '—'} ${ponto.unidade || ''}`.trim()],
    ['Coordenadas', `${Number(ponto.lat).toFixed(4)}, ${Number(ponto.lon).toFixed(4)}`]
  ];

  for (const [rotulo, valor] of campos) {
    const dt = document.createElement('dt');
    dt.textContent = rotulo;
    const dd = document.createElement('dd');
    dd.textContent = valor;
    lista.append(dt, dd);
  }

  wrapper.append(titulo, badge, lista);
  return wrapper;
}
function atualizarMapa(dados, ajustarZoom = false) {
  if (!map || !clusterGroup) return;

  // 1. Remove os marcadores anteriores antes de aplicar o novo filtro
  clusterGroup.clearLayers();

  if (!Array.isArray(dados) || dados.length === 0) {
    map.setView(COORD_PORTUGAL, ZOOM_INICIAL);
    return;
  }

  // 2. Cria cada marcador validando as coordenadas
  const marcadores = [];

  for (const ponto of dados) {
    const lat = Number(ponto.lat);
    const lon = Number(ponto.lon);
    if (Number.isNaN(lat) || Number.isNaN(lon)) continue;

    const marker = L.marker([lat, lon], {
      icon: criarIconeQualidade(ponto.qualidade),
      title: `${ponto.nome} (${ponto.qualidade || 'N/D'})`,
      alt: `Estação ${ponto.nome} — Qualidade ${ponto.qualidade || 'N/D'}`
    });

    marker.bindPopup(criarConteudoPopup(ponto), { maxWidth: 260 });
    marcadores.push(marker);
  }

  // 3. Adiciona todos em lote ao MarkerCluster
  clusterGroup.addLayers(marcadores);

  // 4. Se o utilizador filtrou, aproxima o zoom à região escolhida
  if (ajustarZoom && marcadores.length > 0) {
    map.fitBounds(clusterGroup.getBounds(), { padding: [35, 35], maxZoom: 12 });
  }
}
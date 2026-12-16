let map = null;
let clusterGroup = null;

const COORD_PORTUGAL = [39.3, -8.5];
const ZOOM_INICIAL = 6;

const CLASSES_QUALIDADE = {
  Boa: 'qualidade-boa',
  Moderada: 'qualidade-moderada',
  Fraca: 'qualidade-fraca',
  Desconhecida: 'qualidade-desconhecida'
};

function inicializarMapa() {
  map = L.map('map').setView(COORD_PORTUGAL, ZOOM_INICIAL);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);

  clusterGroup = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 50,
    spiderfyOnMaxZoom: true
  });

  map.addLayer(clusterGroup);

  const mapContainer = document.getElementById('map');
  if ('ResizeObserver' in window && mapContainer) {
    new ResizeObserver(() => map.invalidateSize()).observe(mapContainer);
  } else {
    window.addEventListener('resize', () => map.invalidateSize());
  }
}

function criarIconeQualidade(qualidade) {
  const classe = CLASSES_QUALIDADE[qualidade] || 'qualidade-desconhecida';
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
  titulo.textContent = ponto.name || 'Localidade';

  const categoriaAr = ponto.air_quality_category || 'Desconhecida';
  const badge = document.createElement('span');
  const classeBadge = CLASSES_QUALIDADE[categoriaAr] || 'qualidade-desconhecida';
  badge.className = `badge ${classeBadge}`;
  badge.textContent = `Qualidade do Ar: ${categoriaAr}`;

  const lista = document.createElement('dl');
  lista.className = 'popup-details';

  const aqiTexto = ponto.european_aqi != null ? String(ponto.european_aqi) : 'N/D';
  const pmTexto = `${ponto.pm2_5 ?? '—'} / ${ponto.pm10 ?? '—'} µg/m³`;
  const tempTexto = `${ponto.temperature_c ?? '—'} °C (${ponto.weather_label || 'N/D'})`;
  const humVento = `${ponto.humidity_pct ?? '—'}% · ${ponto.wind_speed_kmh ?? '—'} km/h`;

  const campos = [
    ['Região', ponto.region || 'N/D'],
    ['AQI Europeu', aqiTexto],
    ['PM2.5 / PM10', pmTexto],
    ['Tempo', tempTexto],
    ['Humidade / Vento', humVento]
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

  clusterGroup.clearLayers();

  if (!Array.isArray(dados) || dados.length === 0) {
    map.setView(COORD_PORTUGAL, ZOOM_INICIAL);
    return;
  }

  const marcadores = [];
  for (const ponto of dados) {
    const lat = Number(ponto.lat);
    const lon = Number(ponto.lon);
    if (Number.isNaN(lat) || Number.isNaN(lon)) continue;

    const categoriaAr = ponto.air_quality_category || 'Desconhecida';
    const marker = L.marker([lat, lon], {
      icon: criarIconeQualidade(categoriaAr),
      title: `${ponto.name} (${categoriaAr})`,
      alt: `${ponto.name} — Qualidade do ar ${categoriaAr}`
    });

    marker.bindPopup(criarConteudoPopup(ponto), { maxWidth: 270 });
    marcadores.push(marker);
  }

  clusterGroup.addLayers(marcadores);

  if (ajustarZoom && marcadores.length > 0) {
    map.fitBounds(clusterGroup.getBounds(), { padding: [30, 30], maxZoom: 11 });
  }
}

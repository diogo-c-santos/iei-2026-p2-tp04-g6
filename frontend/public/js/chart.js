const CORES_QUALIDADE = {
  Boa: '#009E73',
  Moderada: '#E69F00',
  Fraca: '#D55E00',
  Desconhecida: '#64748b'
};

const ORDEM_QUALIDADE = ['Boa', 'Moderada', 'Fraca', 'Desconhecida'];
const PALETA_REGIOES = ['#0072B2', '#56B4E9', '#009E73', '#E69F00', '#CC79A7', '#D55E00'];

let statsChart = null;

function agregarDados(dados, campoGrupo, campoValor) {
  const grupos = {};

  for (const item of dados) {
    const chave = item[campoGrupo] || 'Desconhecida';
    if (!grupos[chave]) {
      grupos[chave] = { soma: 0, validos: 0, contagem: 0 };
    }
    grupos[chave].contagem += 1;

    if (campoValor && item[campoValor] != null) {
      const val = Number(item[campoValor]);
      if (!Number.isNaN(val)) {
        grupos[chave].soma += val;
        grupos[chave].validos += 1;
      }
    }
  }

  const labels = Object.keys(grupos).sort((a, b) => {
    if (campoGrupo === 'air_quality_category') {
      return ORDEM_QUALIDADE.indexOf(a) - ORDEM_QUALIDADE.indexOf(b);
    }
    return a.localeCompare(b, 'pt');
  });

  const medias = labels.map((k) =>
    grupos[k].validos > 0 ? Number((grupos[k].soma / grupos[k].validos).toFixed(1)) : 0
  );
  const temMediaValida = labels.map((k) => grupos[k].validos > 0);
  const contagens = labels.map((k) => grupos[k].contagem);

  return { labels, medias, temMediaValida, contagens };
}

function atualizarPainelEstatistico(dados, modo = 'aqi_regiao') {
  const emptyMsg = document.getElementById('chart-empty');
  const canvas = document.getElementById('statsChart');
  const wrapper = canvas.parentElement;
  const thGrupo = document.getElementById('th-grupo');
  const thValor = document.getElementById('th-valor');

  if (!dados || dados.length === 0) {
    emptyMsg.hidden = false;
    wrapper.hidden = true;
    atualizarKPIs([]);
    atualizarTabelaAcessivel([], [], [], [], '');
    anunciarLeitorEcra('Nenhuma localidade encontrada para os filtros selecionados.');
    return;
  }

  emptyMsg.hidden = true;
  wrapper.hidden = false;

  const porQualidade = modo === 'contagem_qualidade';
  const porTemp = modo === 'temp_regiao';

  const campoGrupo = porQualidade ? 'air_quality_category' : 'region';
  const campoValor = porTemp ? 'temperature_c' : 'european_aqi';
  const unidade = porQualidade ? 'localidades' : (porTemp ? '°C' : 'AQI');

  if (thGrupo) thGrupo.textContent = porQualidade ? 'Qualidade do Ar' : 'Região';
  if (thValor) thValor.textContent = porQualidade ? 'AQI Médio' : `Média (${unidade})`;

  const { labels, medias, temMediaValida, contagens } = agregarDados(dados, campoGrupo, campoValor);
  const valoresGrafico = porQualidade ? contagens : medias;
  const labelDataset = porQualidade
    ? 'Número de Localidades'
    : (porTemp ? 'Temperatura Média (°C)' : 'AQI Europeu Médio');

  const coresBarras = labels.map((lbl, idx) =>
    porQualidade ? (CORES_QUALIDADE[lbl] || '#64748b') : PALETA_REGIOES[idx % PALETA_REGIOES.length]
  );

  const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!statsChart) {
    statsChart = new Chart(canvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [{
          label: labelDataset,
          data: valoresGrafico,
          backgroundColor: coresBarras,
          borderColor: '#0f172a',
          borderWidth: 1.5,
          borderRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: reduzirMovimento ? false : { duration: 350 },
        plugins: {
          legend: {
            display: true,
            labels: { color: '#0f172a', font: { size: 13, weight: '600' } }
          }
        },
        scales: {
          x: { ticks: { color: '#1e293b' }, grid: { display: false } },
          y: { beginAtZero: true, ticks: { color: '#1e293b' }, grid: { color: '#e2e8f0' } }
        }
      }
    });
  } else {
    statsChart.data.labels = labels;
    statsChart.data.datasets[0].label = labelDataset;
    statsChart.data.datasets[0].data = valoresGrafico;
    statsChart.data.datasets[0].backgroundColor = coresBarras;
    statsChart.update();
  }

  atualizarKPIs(dados);
  atualizarTabelaAcessivel(labels, contagens, medias, temMediaValida, porTemp ? '°C' : 'AQI');

  canvas.setAttribute('aria-label', `Gráfico de barras: ${labelDataset} (${labels.length} categorias).`);
  anunciarLeitorEcra(`Filtro aplicado: ${dados.length} localidades visíveis.`);
}

function atualizarKPIs(dados) {
  const elTotal = document.getElementById('kpi-total');
  const elTemp = document.getElementById('kpi-temp');
  const elAqi = document.getElementById('kpi-aqi');

  if (dados.length === 0) {
    elTotal.textContent = '0';
    elTemp.textContent = '—';
    elAqi.textContent = '—';
    return;
  }

  const temps = dados.map((d) => Number(d.temperature_c)).filter((v) => !Number.isNaN(v));
  const aqis = dados
    .filter((d) => d.european_aqi != null)
    .map((d) => Number(d.european_aqi))
    .filter((v) => !Number.isNaN(v));

  elTotal.textContent = String(dados.length);
  elTemp.textContent = temps.length
    ? `${(temps.reduce((a, b) => a + b, 0) / temps.length).toFixed(1)} °C`
    : '—';
  elAqi.textContent = aqis.length
    ? (aqis.reduce((a, b) => a + b, 0) / aqis.length).toFixed(1)
    : '—';
}

function atualizarTabelaAcessivel(labels, contagens, medias, temMediaValida, sufixoMedia) {
  const tbody = document.getElementById('tabela-acessivel-body');
  tbody.innerHTML = '';

  labels.forEach((grupo, i) => {
    const tr = document.createElement('tr');
    const tdGrupo = document.createElement('td');
    const tdContagem = document.createElement('td');
    const tdMedia = document.createElement('td');

    tdGrupo.textContent = grupo;
    tdContagem.textContent = String(contagens[i]);
    tdMedia.textContent = temMediaValida[i]
      ? (sufixoMedia ? `${medias[i]} ${sufixoMedia}` : String(medias[i]))
      : 'N/D';

    tr.append(tdGrupo, tdContagem, tdMedia);
    tbody.appendChild(tr);
  });
}

function anunciarLeitorEcra(mensagem) {
  const regiaoLive = document.getElementById('estado-filtro');
  if (regiaoLive) regiaoLive.textContent = mensagem;
}

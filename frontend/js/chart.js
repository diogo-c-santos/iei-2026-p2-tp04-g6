// Paleta Okabe-Ito (segura para daltonismo e consistente com a legenda do mapa)
const CORES_QUALIDADE = {
  Boa: '#009E73',      // Verde-azulado
  Moderada: '#E69F00', // Laranja-âmbar
  Fraca: '#D55E00'     // Vermelho-alaranjado escuro
};

const PALETA_REGIOES = ['#0072B2', '#56B4E9', '#009E73', '#E69F00', '#CC79A7', '#D55E00'];

let statsChart = null;

function agregarDados(dados, campoGrupo) {
  const grupos = {};

  for (const item of dados) {
    const chave = item[campoGrupo] || 'Outros';
    const val = Number(item.valor);
    if (Number.isNaN(val)) continue;

    if (!grupos[chave]) {
      grupos[chave] = { soma: 0, contagem: 0 };
    }
    grupos[chave].soma += val;
    grupos[chave].contagem += 1;
  }

  const labels = Object.keys(grupos).sort();
  const medias = labels.map((k) => Number((grupos[k].soma / grupos[k].contagem).toFixed(2)));
  const contagens = labels.map((k) => grupos[k].contagem);

  return { labels, medias, contagens };
}

function atualizarPainelEstatistico(dados, modo = 'media_regiao', unidade = 'µg/m³') {
  const emptyMsg = document.getElementById('chart-empty');
  const canvas = document.getElementById('statsChart');
  const wrapper = canvas.parentElement;
  const thGrupo = document.getElementById('th-grupo');

  // 1. Tratar estado vazio (0 resultados no filtro)
  if (!dados || dados.length === 0) {
    emptyMsg.hidden = false;
    wrapper.hidden = true;
    atualizarKPIs([], unidade);
    atualizarTabelaAcessivel([], [], [], unidade);
    anunciarLeitorEcra('Nenhuma estação encontrada para os filtros selecionados.');
    return;
  }

  emptyMsg.hidden = true;
  wrapper.hidden = false;

  // 2. Escolher agrupamento (por Região ou por Qualidade do Ar)
  const porQualidade = modo === 'contagem_qualidade';
  const campoAgrupamento = porQualidade ? 'qualidade' : 'regiao';
  if (thGrupo) thGrupo.textContent = porQualidade ? 'Qualidade do Ar' : 'Região';

  const { labels, medias, contagens } = agregarDados(dados, campoAgrupamento);
  const valoresGrafico = porQualidade ? contagens : medias;
  const labelDataset = porQualidade
    ? 'Número de Estações'
    : `Concentração Média (${unidade})`;

  const coresBarras = labels.map((lbl, idx) =>
    porQualidade
      ? (CORES_QUALIDADE[lbl] || '#0072B2')
      : PALETA_REGIOES[idx % PALETA_REGIOES.length]
  );

  // 3. Acessibilidade: verificar preferência de movimento reduzido
  const reduzirMovimento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 4. Criar gráfico na 1.ª vez ou atualizar instância existente com .update()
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

  // 5. Atualizar KPIs, tabela acessível e descrição para leitores de ecrã
  atualizarKPIs(dados, unidade);
  atualizarTabelaAcessivel(labels, contagens, medias, unidade);

  canvas.setAttribute(
    'aria-label',
    `Gráfico de barras: ${labelDataset} (${labels.length} categorias apresentadas).`
  );
  anunciarLeitorEcra(
    `Filtro aplicado: ${dados.length} estações visíveis no mapa e no gráfico.`
  );
}

function atualizarKPIs(dados, unidade) {
  const elTotal = document.getElementById('kpi-total');
  const elMedia = document.getElementById('kpi-media');
  const elMax = document.getElementById('kpi-max');

  if (dados.length === 0) {
    elTotal.textContent = '0';
    elMedia.textContent = '—';
    elMax.textContent = '—';
    return;
  }

  const valores = dados.map((d) => Number(d.valor)).filter((v) => !Number.isNaN(v));
  const media = (valores.reduce((a, b) => a + b, 0) / valores.length).toFixed(1);
  const max = Math.max(...valores).toFixed(1);

  elTotal.textContent = String(dados.length);
  elMedia.textContent = `${media} ${unidade}`;
  elMax.textContent = `${max} ${unidade}`;
}

function atualizarTabelaAcessivel(labels, contagens, medias, unidade) {
  const tbody = document.getElementById('tabela-acessivel-body');
  tbody.innerHTML = '';

  labels.forEach((grupo, i) => {
    const tr = document.createElement('tr');
    const tdGrupo = document.createElement('td');
    const tdContagem = document.createElement('td');
    const tdMedia = document.createElement('td');

    tdGrupo.textContent = grupo;
    tdContagem.textContent = String(contagens[i]);
    tdMedia.textContent = `${medias[i]} ${unidade}`;

    tr.append(tdGrupo, tdContagem, tdMedia);
    tbody.appendChild(tr);
  });
}

function anunciarLeitorEcra(mensagem) {
  const regiaoLive = document.getElementById('estado-filtro');
  if (regiaoLive) regiaoLive.textContent = mensagem;
}
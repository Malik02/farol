import { lineChart, paraData, rankedBars } from "./charts.js";

// 90 dias por padrão: mostra os quatro incidentes já na primeira tela.
const state = { cliente: "todos", dias: 90 };

const PLATAFORMAS = { meta: "Meta", google: "Google Ads", tiktok: "TikTok" };
const TIPOS = {
  tracking_gap: "Tracking",
  spend_spike: "Gasto",
  cpa_drift: "CPA",
  creative_fatigue: "Criativo",
};

const fmtMoeda = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  maximumFractionDigits: 0,
});
const fmtMoeda2 = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const fmtMoedaCompacta = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
  notation: "compact",
  maximumFractionDigits: 2,
});
const fmtNumero = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
const fmtCompacto = new Intl.NumberFormat("pt-BR", { notation: "compact", maximumFractionDigits: 1 });
const fmtData = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "short" });
const fmtDecimal1 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
const fmtDecimal2 = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const els = {
  clientesFiltro: document.getElementById("clientes-filtro"),
  periodoFiltro: document.getElementById("periodo-filtro"),
  anuncio: document.getElementById("anuncio"),
  kpis: document.getElementById("kpis"),
  chartInvestimento: document.getElementById("chart-investimento"),
  chartCpa: document.getElementById("chart-cpa"),
  tabelaInvestimento: document.getElementById("tabela-investimento"),
  tabelaCpa: document.getElementById("tabela-cpa"),
  clientesTabela: document.getElementById("clientes-tabela"),
  plataformas: document.getElementById("plataformas"),
  alertas: document.getElementById("alertas"),
  alertaContagem: document.getElementById("alerta-contagem"),
  perguntasAgente: document.getElementById("perguntas-agente"),
  respostaAgente: document.getElementById("resposta-agente"),
};

let dados = null;

iniciar();

async function iniciar() {
  try {
    const resposta = await fetch("data/demo.json");
    if (!resposta.ok) throw new Error(String(resposta.status));
    dados = await resposta.json();
  } catch {
    els.kpis.replaceChildren(erroCarregamento());
    return;
  }
  montarFiltros();
  montarPerguntas();
  ligarTabelas();
  renderizar();
}

function erroCarregamento() {
  const p = document.createElement("p");
  p.className = "erro";
  p.textContent = "Não foi possível carregar os dados. Rode `make data` e recarregue a página.";
  return p;
}

function montarFiltros() {
  const clientes = [{ id: "todos", name: "Todos" }, ...dados.meta.clients];
  els.clientesFiltro.replaceChildren(
    ...clientes.map((c) => {
      const botao = chip(c.name, () => {
        state.cliente = c.id;
        renderizar();
      });
      botao.dataset.cliente = c.id;
      return botao;
    }),
  );
  const periodos = [
    { dias: 30, rotulo: "30 dias" },
    { dias: 90, rotulo: "90 dias" },
    { dias: 180, rotulo: "180 dias" },
  ];
  els.periodoFiltro.replaceChildren(
    ...periodos.map((p) => {
      const botao = chip(p.rotulo, () => {
        state.dias = p.dias;
        renderizar();
      });
      botao.dataset.dias = String(p.dias);
      return botao;
    }),
  );
}

function chip(rotulo, aoClicar) {
  const botao = document.createElement("button");
  botao.type = "button";
  botao.className = "chip";
  botao.textContent = rotulo;
  botao.addEventListener("click", aoClicar);
  return botao;
}

function montarPerguntas() {
  const perguntas = dados.questions ?? [];
  els.perguntasAgente.replaceChildren(
    ...perguntas.map((pergunta) => {
      const botao = chip(pergunta.pergunta, () => mostrarResposta(pergunta));
      botao.dataset.pergunta = pergunta.id;
      return botao;
    }),
  );
  // Abre a resposta mais curta: o visitante vê o agente funcionando sem clicar.
  const inicial = perguntas.find((p) => p.id === "gasto") ?? perguntas[0];
  if (inicial) mostrarResposta(inicial);
}

function mostrarResposta(pergunta) {
  for (const botao of els.perguntasAgente.querySelectorAll(".chip")) {
    botao.setAttribute("aria-pressed", String(botao.dataset.pergunta === pergunta.id));
  }
  const titulo = document.createElement("p");
  titulo.className = "answer-question";
  titulo.textContent = pergunta.pergunta;
  const texto = document.createElement("p");
  texto.className = "answer-text";
  texto.textContent = pergunta.resposta;
  els.respostaAgente.replaceChildren(titulo, texto);
  els.anuncio.textContent = `Resposta calculada: ${pergunta.pergunta}`;
}

function ligarTabelas() {
  document.querySelectorAll(".table-toggle").forEach((botao) => {
    botao.addEventListener("click", () => {
      const alvo = document.getElementById(botao.dataset.table);
      alvo.hidden = !alvo.hidden;
      botao.setAttribute("aria-expanded", String(!alvo.hidden));
      botao.textContent = alvo.hidden ? "Ver tabela" : "Ocultar tabela";
    });
  });
}

function renderizar() {
  const datas = dadosDisponiveis();
  const corte = Math.max(0, datas.length - state.dias);
  const inicio = datas[corte];
  const fim = datas[datas.length - 1];
  const anteriorFim = corte > 0 ? datas[corte - 1] : null;
  const anteriorInicio = datas[Math.max(0, datas.length - state.dias * 2)];

  const doCliente = dados.series.filter((s) => state.cliente === "todos" || s.client === state.cliente);
  const atualLinhas = doCliente.filter((s) => s.date >= inicio);
  const anteriorLinhas = anteriorFim
    ? doCliente.filter((s) => s.date >= anteriorInicio && s.date <= anteriorFim)
    : [];

  const alertas = dados.alerts
    .filter(
      (a) =>
        (state.cliente === "todos" || a.client === state.cliente) && a.end >= inicio && a.start <= fim,
    )
    .sort((a, b) => b.start.localeCompare(a.start));

  atualizarChips();
  renderizarKpis(agregar(atualLinhas), anteriorFim ? agregar(anteriorLinhas) : null, alertas);
  renderizarGraficoInvestimento(atualLinhas, datas.slice(corte), alertas);
  renderizarGraficoCpa(atualLinhas, datas.slice(corte), alertas);
  renderizarClientes(atualLinhas, alertas);
  renderizarPlataformas(atualLinhas);
  renderizarAlertas(alertas);

  els.anuncio.textContent = `${rotuloPeriodo()}, ${rotuloCliente()}: ${alertas.length} alertas no período.`;
}

function dadosDisponiveis() {
  return [...new Set(dados.series.map((s) => s.date))].sort();
}

function atualizarChips() {
  for (const botao of els.clientesFiltro.querySelectorAll(".chip")) {
    botao.setAttribute("aria-pressed", String(botao.dataset.cliente === state.cliente));
  }
  for (const botao of els.periodoFiltro.querySelectorAll(".chip")) {
    botao.setAttribute("aria-pressed", String(Number(botao.dataset.dias) === state.dias));
  }
}

function rotuloCliente() {
  if (state.cliente === "todos") return "todos os clientes";
  return dados.meta.clients.find((c) => c.id === state.cliente)?.name ?? state.cliente;
}

function rotuloPeriodo() {
  return `últimos ${state.dias} dias`;
}

function agregar(linhas) {
  const total = { spend: 0, conversions: 0, revenue: 0 };
  for (const linha of linhas) {
    total.spend += linha.spend;
    total.conversions += linha.conversions;
    total.revenue += linha.revenue;
  }
  return total;
}

function renderizarKpis(atual, anterior, alertas) {
  const cpaAtual = atual.conversions > 0 ? atual.spend / atual.conversions : null;
  const cpaAnterior = anterior && anterior.conversions > 0 ? anterior.spend / anterior.conversions : null;
  const altas = alertas.filter((a) => a.severity === "alta").length;

  const tiles = [
    tile("Investimento", fmtMoedaKpi(atual.spend), delta(atual.spend, anterior?.spend, null)),
    tile(
      "Conversões",
      fmtNumero.format(Math.round(atual.conversions)),
      delta(atual.conversions, anterior?.conversions, "maior"),
    ),
    tile(
      "CPA",
      cpaAtual === null ? "—" : fmtMoeda.format(cpaAtual),
      delta(cpaAtual, cpaAnterior, "menor"),
    ),
    tile("Receita", fmtMoedaKpi(atual.revenue), delta(atual.revenue, anterior?.revenue, "maior")),
    tile("Alertas", String(alertas.length), {
      texto: altas ? `${altas} de severidade alta` : "nenhum de severidade alta",
      classe: "",
    }),
  ];
  els.kpis.replaceChildren(...tiles);
}

// Acima de um milhão o valor compacto evita estourar o tile no celular.
function fmtMoedaKpi(valor) {
  return Math.abs(valor) >= 1_000_000 ? fmtMoedaCompacta.format(valor) : fmtMoeda.format(valor);
}

function delta(atual, anterior, sentido) {
  if (atual === null || anterior === null || anterior === undefined || anterior === 0) {
    return { texto: "sem base de comparação", classe: "" };
  }
  const variacao = (atual / anterior - 1) * 100;
  const sinal = variacao >= 0 ? "+" : "-";
  const texto = `${sinal}${fmtDecimal1.format(Math.abs(variacao))}% vs período anterior`;
  if (!sentido) return { texto, classe: "" };
  const bom = sentido === "maior" ? variacao > 0 : variacao < 0;
  return { texto, classe: bom ? "good" : "bad" };
}

function tile(rotulo, valor, variacao) {
  const caixa = document.createElement("div");
  caixa.className = "kpi";
  const label = document.createElement("p");
  label.className = "kpi-label";
  label.textContent = rotulo;
  const value = document.createElement("p");
  value.className = "kpi-value";
  value.textContent = valor;
  const deltaEl = document.createElement("p");
  deltaEl.className = `kpi-delta ${variacao.classe}`.trim();
  deltaEl.textContent = variacao.texto;
  caixa.append(label, value, deltaEl);
  return caixa;
}

function mapaPorDia(linhas) {
  const mapa = new Map();
  for (const linha of linhas) {
    const atual = mapa.get(linha.date) ?? { spend: 0, conversions: 0 };
    atual.spend += linha.spend;
    atual.conversions += linha.conversions;
    mapa.set(linha.date, atual);
  }
  return mapa;
}

function renderizarGraficoInvestimento(linhas, datas, alertas) {
  const mapa = mapaPorDia(linhas);
  const pontos = datas.map((data) => ({ data, valor: mapa.get(data)?.spend ?? 0 }));
  lineChart(els.chartInvestimento, {
    pontos,
    formatar: (v) => fmtMoeda.format(v),
    formatarEixo: (v) => fmtCompacto.format(v),
    rotulo: `Investimento diário em reais, ${rotuloPeriodo()}`,
    alertas: datasDeAlerta(alertas, datas),
  });
  montarTabela(
    els.tabelaInvestimento,
    ["Data", { texto: "Investimento", num: true }],
    pontos.map((p) => [
      { texto: fmtData.format(paraData(p.data)) },
      { texto: fmtMoeda2.format(p.valor), num: true },
    ]),
  );
}

function renderizarGraficoCpa(linhas, datas, alertas) {
  const mapa = mapaPorDia(linhas);
  const pontos = datas.map((data) => {
    const dia = mapa.get(data);
    return { data, valor: dia && dia.conversions > 0 ? dia.spend / dia.conversions : null };
  });
  lineChart(els.chartCpa, {
    pontos,
    formatar: (v) => fmtMoeda.format(v),
    formatarEixo: (v) => fmtCompacto.format(v),
    rotulo: `CPA diário em reais, ${rotuloPeriodo()}`,
    alertas: datasDeAlerta(alertas, datas),
  });
  montarTabela(
    els.tabelaCpa,
    ["Data", { texto: "CPA", num: true }],
    pontos.map((p) => [
      { texto: fmtData.format(paraData(p.data)) },
      { texto: p.valor === null ? "—" : fmtMoeda2.format(p.valor), num: true },
    ]),
  );
}

function datasDeAlerta(alertas, datas) {
  const conjunto = new Set(datas);
  return [...new Set(alertas.map((a) => a.start))].filter((data) => conjunto.has(data));
}

function renderizarClientes(linhas, alertas) {
  const visiveis = dados.meta.clients.filter((c) => state.cliente === "todos" || c.id === state.cliente);
  const corpo = visiveis.map((cliente) => {
    const doCliente = linhas.filter((s) => s.client === cliente.id);
    const total = agregar(doCliente);
    const cpa = total.conversions > 0 ? total.spend / total.conversions : null;
    const quantidadeAlertas = alertas.filter((a) => a.client === cliente.id).length;
    return [
      { texto: cliente.name },
      { texto: fmtMoeda.format(total.spend), num: true },
      { texto: fmtNumero.format(Math.round(total.conversions)), num: true },
      { texto: cpa === null ? "—" : fmtMoeda.format(cpa), num: true },
      { texto: String(quantidadeAlertas), num: true },
    ];
  });
  montarTabela(
    els.clientesTabela,
    [
      "Cliente",
      { texto: "Investimento", num: true },
      { texto: "Conversões", num: true },
      { texto: "CPA", num: true },
      { texto: "Alertas", num: true },
    ],
    corpo,
  );
}

function renderizarPlataformas(linhas) {
  const porPlataforma = new Map();
  for (const linha of linhas) {
    porPlataforma.set(linha.platform, (porPlataforma.get(linha.platform) ?? 0) + linha.spend);
  }
  const itens = [...porPlataforma.entries()]
    .map(([plataforma, valor]) => ({ rotulo: PLATAFORMAS[plataforma] ?? plataforma, valor }))
    .sort((a, b) => b.valor - a.valor);
  rankedBars(els.plataformas, { itens, formatar: (v) => fmtMoeda.format(v) });
}

function renderizarAlertas(alertas) {
  els.alertaContagem.textContent = alertas.length ? `${alertas.length} no período` : "";
  if (!alertas.length) {
    const vazio = document.createElement("li");
    vazio.className = "empty";
    vazio.append(
      iconeCheck(),
      document.createTextNode("Nenhum alerta no período — a carteira está limpa para este filtro."),
    );
    els.alertas.replaceChildren(vazio);
    return;
  }
  els.alertas.replaceChildren(...alertas.map(itemAlerta));
}

function itemAlerta(alerta) {
  const item = document.createElement("li");

  const cabecalho = document.createElement("div");
  cabecalho.className = "alert-head";
  const severidade = document.createElement("span");
  severidade.className = `sev ${alerta.severity === "alta" ? "sev-alta" : "sev-media"}`;
  severidade.append(
    iconeSeveridade(alerta.severity),
    document.createTextNode(alerta.severity === "alta" ? "Alta" : "Média"),
  );
  const tipo = document.createElement("span");
  tipo.className = "alert-type";
  tipo.textContent = TIPOS[alerta.type] ?? alerta.type;
  cabecalho.append(severidade, tipo);

  const titulo = document.createElement("p");
  titulo.className = "alert-title";
  titulo.textContent = alerta.campaign_name;

  const sub = document.createElement("p");
  sub.className = "alert-sub";
  sub.textContent = `${alerta.client_name} · ${PLATAFORMAS[alerta.platform] ?? alerta.platform} · ${periodoAlerta(alerta)}`;

  const mensagem = document.createElement("p");
  mensagem.className = "alert-msg";
  mensagem.textContent = alerta.message;

  const evidenciaEl = document.createElement("p");
  evidenciaEl.className = "alert-evidence";
  evidenciaEl.textContent = evidencia(alerta);

  item.append(cabecalho, titulo, sub, mensagem, evidenciaEl);
  return item;
}

function periodoAlerta(alerta) {
  const inicio = fmtData.format(paraData(alerta.start));
  const fim = fmtData.format(paraData(alerta.end));
  return inicio === fim ? inicio : `${inicio} – ${fim}`;
}

function evidencia(alerta) {
  switch (alerta.metric) {
    case "spend":
      return `Gasto máximo ${fmtMoeda.format(alerta.value)} vs ${fmtMoeda.format(alerta.baseline)} de referência`;
    case "conversions":
      return `Conversões ${fmtDecimal1.format(alerta.value)}/dia vs ${fmtDecimal1.format(alerta.baseline)}/dia esperadas`;
    case "cpa":
      return `CPA ${fmtMoeda2.format(alerta.value)} vs ${fmtMoeda2.format(alerta.baseline)} de referência`;
    case "ctr":
      return `CTR ${fmtDecimal2.format(alerta.value * 100)}% vs ${fmtDecimal2.format(alerta.baseline * 100)}%`;
    default:
      return "";
  }
}

function montarTabela(container, cabecalhos, linhas) {
  const tabela = document.createElement("table");
  const thead = tabela.createTHead();
  const linhaCabecalho = thead.insertRow();
  for (const cabecalho of cabecalhos) {
    const objeto = typeof cabecalho === "string" ? { texto: cabecalho } : cabecalho;
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = objeto.texto;
    if (objeto.num) th.className = "num";
    linhaCabecalho.append(th);
  }
  const corpo = tabela.createTBody();
  for (const linha of linhas) {
    const tr = corpo.insertRow();
    for (const celula of linha) {
      const td = tr.insertCell();
      td.textContent = celula.texto;
      if (celula.num) td.className = "num";
    }
  }
  container.replaceChildren(tabela);
}

function iconeSeveridade(severidade) {
  const svg = criarIcone();
  if (severidade === "alta") {
    svg.append(
      caminho("M8 2.5 14 13H2L8 2.5Z"),
      caminho("M8 6.6v3"),
      novoCirculo(8, 11.5, 0.6, true),
    );
  } else {
    svg.append(novoCirculo(8, 8, 6, false), caminho("M8 7.2v3.4"), novoCirculo(8, 4.8, 0.6, true));
  }
  return svg;
}

function iconeCheck() {
  const svg = criarIcone();
  svg.append(novoCirculo(8, 8, 6, false), caminho("M5.2 8.2 7.2 10.2 10.8 6.4"));
  return svg;
}

function criarIcone() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.5");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  return svg;
}

function caminho(d) {
  const elemento = document.createElementNS("http://www.w3.org/2000/svg", "path");
  elemento.setAttribute("d", d);
  return elemento;
}

function novoCirculo(cx, cy, r, preenchido) {
  const elemento = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  elemento.setAttribute("cx", cx);
  elemento.setAttribute("cy", cy);
  elemento.setAttribute("r", r);
  if (preenchido) {
    elemento.setAttribute("fill", "currentColor");
    elemento.setAttribute("stroke", "none");
  }
  return elemento;
}

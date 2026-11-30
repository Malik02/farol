const NS = "http://www.w3.org/2000/svg";

const fmtDataCurta = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "short" });
const fmtDataLonga = new Intl.DateTimeFormat("pt-BR", {
  day: "2-digit",
  month: "long",
  year: "numeric",
});
const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)");
const observadores = new WeakMap();

/**
 * Gráfico de linha de série única, com área, crosshair e marcadores de alerta.
 * @param {HTMLElement} host
 * @param {{
 *   pontos: Array<{data: string, valor: number|null}>,
 *   formatar: (v: number) => string,
 *   formatarEixo: (v: number) => string,
 *   rotulo: string,
 *   alertas?: string[]
 * }} opcoes
 */
export function lineChart(host, { pontos, formatar, formatarEixo, rotulo, alertas = [] }) {
  host.replaceChildren();

  const tooltip = document.createElement("div");
  tooltip.className = "tooltip";
  tooltip.hidden = true;
  host.append(tooltip);

  let svg = null;
  let larguraAnterior = 0;

  // Um gráfico por host: sem desconectar o observer antigo, cada filtro deixaria
  // um observer vivo reinjetando o SVG com os dados velhos.
  observadores.get(host)?.disconnect();
  const observador = new ResizeObserver(() => {
    if (host.clientWidth !== larguraAnterior) desenhar(false);
  });
  observadores.set(host, observador);
  observador.observe(host);
  desenhar(true);

  function desenhar(animar) {
    const largura = host.clientWidth;
    if (!largura) return;
    larguraAnterior = largura;

    const altura = Math.round(Math.min(260, Math.max(200, largura * 0.3)));
    if (svg) svg.remove();
    svg = criar("svg", {
      width: largura,
      height: altura,
      viewBox: `0 0 ${largura} ${altura}`,
      role: "img",
      "aria-label": rotulo,
      tabindex: "0",
    });
    host.prepend(svg);
    tooltip.hidden = true;

    const m = { topo: 14, direita: 64, baixo: 26, esquerda: 46 };
    const plotL = largura - m.esquerda - m.direita;
    const plotA = altura - m.topo - m.baixo;
    const valores = pontos.map((p) => p.valor).filter((v) => v !== null);
    const n = pontos.length;

    if (!valores.length || plotL <= 0) {
      svg.append(texto("Sem dados no período", m.esquerda, m.topo + 40, "tick"));
      return;
    }

    const maxV = Math.max(...valores, 1);
    const passo = passoBonito(maxV / 4.5);
    const intervalos = Math.min(6, Math.ceil(maxV / passo));
    const maxEixo = passo * intervalos;
    const y = (v) => m.topo + plotA - (v / maxEixo) * plotA;
    const x = (i) => m.esquerda + (n > 1 ? (i / (n - 1)) * plotL : plotL / 2);

    // Grade e eixo Y
    for (let k = 0; k <= intervalos; k += 1) {
      svg.append(
        criar("line", {
          x1: m.esquerda,
          y1: y(passo * k),
          x2: largura - m.direita,
          y2: y(passo * k),
          stroke: "var(--grid)",
          "stroke-width": 1,
        }),
      );
      svg.append(texto(formatarEixo(passo * k), m.esquerda - 8, y(passo * k) + 4, "tick", "end"));
    }
    svg.append(
      criar("line", {
        x1: m.esquerda,
        y1: y(0),
        x2: largura - m.direita,
        y2: y(0),
        stroke: "var(--axis)",
        "stroke-width": 1,
      }),
    );

    // Rótulos do eixo X
    const qtd = Math.min(largura < 520 ? 3 : 6, n);
    const indices = [
      ...new Set(
        Array.from({ length: qtd }, (_, k) => Math.round((k * (n - 1)) / Math.max(qtd - 1, 1))),
      ),
    ];
    for (const i of indices) {
      const ancora = i === 0 ? "start" : i === n - 1 ? "end" : "middle";
      svg.append(texto(fmtDataCurta.format(paraData(pontos[i].data)), x(i), altura - 8, "tick", ancora));
    }

    // Segmentos (valor nulo quebra a linha)
    const segmentos = [];
    let atual = [];
    pontos.forEach((p, i) => {
      if (p.valor === null) {
        if (atual.length) segmentos.push(atual);
        atual = [];
      } else {
        atual.push(i);
      }
    });
    if (atual.length) segmentos.push(atual);

    const animarAgora = animar && !reduzido.matches;
    for (const seg of segmentos) {
      const area = criar("path", {
        d: caminhoArea(seg, pontos, x, y, y(0)),
        fill: "var(--series-wash)",
        stroke: "none",
      });
      svg.append(area);

      const linha = criar("path", {
        d: caminhoLinha(seg, pontos, x, y),
        fill: "none",
        stroke: "var(--series)",
        "stroke-width": 2,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      });
      svg.append(linha);

      if (animarAgora) {
        area.style.opacity = "0";
        area.style.transition = "opacity 500ms ease-out 120ms";
        requestAnimationFrame(() => {
          area.style.opacity = "1";
        });
        const comprimento = linha.getTotalLength();
        if (comprimento > 0) {
          linha.style.strokeDasharray = `${comprimento}`;
          linha.style.strokeDashoffset = `${comprimento}`;
          requestAnimationFrame(() => {
            linha.style.transition = "stroke-dashoffset 700ms cubic-bezier(0.16, 1, 0.3, 1)";
            linha.style.strokeDashoffset = "0";
          });
        }
      }
    }

    // Ponta da série
    const ultimo = [...pontos]
      .map((p, i) => ({ ...p, i }))
      .reverse()
      .find((p) => p.valor !== null);
    if (ultimo) {
      svg.append(
        criar("circle", {
          cx: x(ultimo.i),
          cy: y(ultimo.valor),
          r: 4,
          fill: "var(--series)",
          stroke: "var(--surface)",
          "stroke-width": 2,
        }),
      );
      svg.append(texto(formatar(ultimo.valor), x(ultimo.i) + 8, y(ultimo.valor) + 4, "rotulo-final"));
    }

    // Marcadores de alerta
    const datasAlerta = new Set(alertas);
    for (let i = 0; i < n; i += 1) {
      if (!datasAlerta.has(pontos[i].data) || pontos[i].valor === null) continue;
      const marcador = criar("circle", {
        cx: x(i),
        cy: y(pontos[i].valor),
        r: 4.5,
        fill: "var(--critical)",
        stroke: "var(--surface)",
        "stroke-width": 2,
      });
      const titulo = criar("title");
      titulo.textContent = `Início de alerta em ${fmtDataLonga.format(paraData(pontos[i].data))}`;
      marcador.append(titulo);
      svg.append(marcador);
    }

    // Camada de interação
    const mira = criar("line", {
      class: "mira",
      x1: 0,
      y1: m.topo,
      x2: 0,
      y2: m.topo + plotA,
      visibility: "hidden",
    });
    const pontoMira = criar("circle", {
      r: 4,
      fill: "var(--series)",
      stroke: "var(--surface)",
      "stroke-width": 2,
      visibility: "hidden",
    });
    svg.append(mira, pontoMira);
    const alvo = criar("rect", {
      x: m.esquerda,
      y: m.topo,
      width: plotL,
      height: plotA,
      fill: "transparent",
    });
    svg.append(alvo);

    let ativo = -1;

    function mostrar(i) {
      ativo = i;
      const px = x(i);
      const valor = pontos[i].valor;
      mira.setAttribute("x1", px);
      mira.setAttribute("x2", px);
      mira.setAttribute("visibility", "visible");
      if (valor !== null) {
        pontoMira.setAttribute("cx", px);
        pontoMira.setAttribute("cy", y(valor));
        pontoMira.setAttribute("visibility", "visible");
      } else {
        pontoMira.setAttribute("visibility", "hidden");
      }
      tooltip.hidden = false;
      tooltip.replaceChildren();
      const forte = document.createElement("strong");
      forte.textContent = valor === null ? "—" : formatar(valor);
      const fraco = document.createElement("span");
      fraco.textContent = fmtDataLonga.format(paraData(pontos[i].data));
      tooltip.append(forte, fraco);
      const esquerda = Math.min(Math.max(px, 82), largura - 82);
      tooltip.style.left = `${esquerda}px`;
      tooltip.style.top = `${(valor === null ? m.topo + plotA : y(valor)) - 10}px`;
    }

    function esconder() {
      ativo = -1;
      tooltip.hidden = true;
      mira.setAttribute("visibility", "hidden");
      pontoMira.setAttribute("visibility", "hidden");
    }

    alvo.addEventListener("pointermove", (evento) => {
      const caixa = svg.getBoundingClientRect();
      const rel = (evento.clientX - caixa.left - m.esquerda) / plotL;
      mostrar(Math.max(0, Math.min(n - 1, Math.round(rel * (n - 1)))));
    });
    alvo.addEventListener("pointerleave", esconder);
    svg.addEventListener("focus", () => mostrar(ativo >= 0 ? ativo : n - 1));
    svg.addEventListener("blur", esconder);
    svg.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        esconder();
        return;
      }
      const base = ativo < 0 ? n - 1 : ativo;
      let destino = null;
      if (evento.key === "ArrowRight") destino = Math.min(n - 1, base + 1);
      else if (evento.key === "ArrowLeft") destino = Math.max(0, base - 1);
      else if (evento.key === "Home") destino = 0;
      else if (evento.key === "End") destino = n - 1;
      if (destino === null) return;
      evento.preventDefault();
      mostrar(destino);
    });
  }
}

/**
 * Barras horizontais rankeadas (uma cor, valores no fim, sem eixo).
 * @param {HTMLElement} host
 * @param {{ itens: Array<{rotulo: string, valor: number}>, formatar: (v: number) => string }} opcoes
 */
export function rankedBars(host, { itens, formatar }) {
  host.replaceChildren();
  if (!itens.length) {
    const vazio = document.createElement("p");
    vazio.className = "caption";
    vazio.textContent = "Sem dados no período.";
    host.append(vazio);
    return;
  }
  const max = Math.max(...itens.map((i) => i.valor), 1);
  const lista = document.createElement("div");
  lista.className = "barras";
  for (const item of itens) {
    const linha = document.createElement("div");
    linha.className = "barra-linha";
    linha.title = `${item.rotulo}: ${formatar(item.valor)}`;

    const rotulo = document.createElement("span");
    rotulo.className = "barra-rotulo";
    rotulo.textContent = item.rotulo;

    const trilha = document.createElement("div");
    trilha.className = "barra-trilha";
    const preenchimento = document.createElement("div");
    preenchimento.className = "barra-preenchimento";
    preenchimento.style.width = `${(item.valor / max) * 100}%`;
    trilha.append(preenchimento);

    const valor = document.createElement("span");
    valor.className = "barra-valor";
    valor.textContent = formatar(item.valor);

    linha.append(rotulo, trilha, valor);
    lista.append(linha);
  }
  host.append(lista);
}

function criar(tag, atributos = {}) {
  const elemento = document.createElementNS(NS, tag);
  for (const [nome, valor] of Object.entries(atributos)) {
    elemento.setAttribute(nome, String(valor));
  }
  return elemento;
}

function texto(conteudo, x, y, classe, ancora = "start") {
  const elemento = criar("text", { x, y, class: classe, "text-anchor": ancora });
  elemento.textContent = conteudo;
  return elemento;
}

function caminhoLinha(indices, pontos, x, y) {
  return indices
    .map((i, posicao) => `${posicao === 0 ? "M" : "L"}${x(i).toFixed(2)} ${y(pontos[i].valor).toFixed(2)}`)
    .join(" ");
}

function caminhoArea(indices, pontos, x, y, yBase) {
  const primeiro = indices[0];
  const ultimo = indices[indices.length - 1];
  const partes = [`M${x(primeiro).toFixed(2)} ${yBase.toFixed(2)}`];
  for (const i of indices) {
    partes.push(`L${x(i).toFixed(2)} ${y(pontos[i].valor).toFixed(2)}`);
  }
  partes.push(`L${x(ultimo).toFixed(2)} ${yBase.toFixed(2)}`, "Z");
  return partes.join(" ");
}

export function paraData(iso) {
  return new Date(`${iso}T12:00:00`);
}

function passoBonito(alvo) {
  const magnitude = 10 ** Math.floor(Math.log10(alvo));
  for (const passo of [1, 2, 5, 10]) {
    if (passo * magnitude >= alvo) return passo * magnitude;
  }
  return 10 * magnitude;
}

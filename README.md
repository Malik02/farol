# Farol — central de observabilidade de campanhas

> Projeto de demonstração: mostra, em um painel único, o que está acontecendo com uma carteira de campanhas — e avisa antes de o problema virar crise.

**No ar:** https://malik02.github.io/farol/

**Dados 100% simulados.** A carteira (3 clientes fictícios × 3 plataformas) é gerada por código, com incidentes plantados de propósito: quebra de tracking, estouro de gasto, CPA em deriva e fadiga de criativo. Nenhum dado real de cliente é usado.

## O que demonstra

- **Observabilidade:** pipeline que unifica gasto, impressões, cliques, conversões e receita por campanha.
- **Detecção explicável:** quatro regras estatísticas simples (sem caixa-preta) que geram alertas com janela, evidência e o que verificar.
- **Agente:** perguntas em linguagem natural sobre a carteira — respostas pré-calculadas na página e versão local com LLM consultando os dados via SQL somente leitura.
- **Produto:** painel estático (sem build) que consome um JSON gerado pelo pipeline.

## Como rodar

```bash
make setup   # cria .venv e instala dependências
make data    # gera a carteira simulada e escreve web/data/demo.json
make serve   # case em http://localhost:8040 e painel em /painel.html
make check   # lint (ruff + mypy) e testes (pytest)
make agent Q="por que o CPA da Aurora subiu?"   # agente local; requer credencial da Anthropic
```

## Estrutura

```
farol/
├── src/farol/        # pipeline em Python
│   ├── config.py     # carteira fictícia e incidentes plantados
│   ├── generator.py  # gerador determinístico (seed)
│   ├── detectors.py  # regras de anomalia
│   ├── respostas.py  # respostas pré-calculadas do agente (página)
│   ├── agent.py      # agente local com LLM + SQL somente leitura
│   └── export.py     # contrato JSON do painel
├── tests/            # pytest: determinismo, incidentes, contrato
└── web/              # site estático (HTML/CSS/JS puro)
    ├── index.html    # página de case (raiz)
    ├── painel.html   # painel de observabilidade
    ├── css/          # identidade do site e estilos do case
    ├── js/           # gráficos e painel
    └── data/demo.json  # gerado por `make data`
```

## Decisões

| Decisão | Por quê |
|---|---|
| Dados simulados com seed | Demonstração reprodutível e honesta, sem depender de cliente. |
| Regras explicáveis em vez de ML | Alertas que o time de mídia entende e confia; modelo entra depois, com histórico. |
| JSON único como contrato | O painel estático funciona sem backend; fácil de versionar e publicar. |
| Janela do alerta = janela de detecção | A regra confirma quando o desvio se sustenta; a janela mostra quando ela disparou, não a duração inteira do incidente. |
| Cascata detectada de propósito | A fadiga de criativo derruba conversões, então o CPA em deriva também dispara na mesma campanha — dois sintomas reais, não duplicação. |
| Agente honesto na página | Respostas pré-calculadas dos mesmos dados, sem backend; o LLM roda só localmente (`agent.py`), consultando a carteira via SQL somente leitura. |

## Sistema visual (auditoria nimbuu-ui-ux)

Sistema de decisões de UI aplicado sobre a identidade existente (guia MIT: `Haamiahphp/nimbuu-ui-ux`). Tokens em `web/css/farol.css`:

| Grupo | Valores |
|---|---|
| Tipo | 12 / 13 / 14 / 16 / 18 / 28 / 32 px |
| Espaço (8pt) | 8 / 16 / 24 / 32 / 48 / 80 px |
| Raio | 8 / 12 / pílula |
| Peso | 400 / 600 |

Regras aplicadas: um CTA primário por tela (secundário é contorno); alvos de toque ≥44px; links no corpo do texto sublinhados; cor nunca é o único sinal; espaço dentro de um grupo menor que o espaço em volta (card 24, calha 32).

## Próximos passos

- [x] Agente de IA que responde perguntas sobre a carteira (versão local + demo roteirizada)
- [ ] Aba de incrementalidade (teste geo/holdout)
- [ ] Análise de criativo por peça
- [ ] Página de case para agências

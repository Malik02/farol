# Farol — central de observabilidade de campanhas

> Projeto de demonstração: mostra, em um painel único, o que está acontecendo com uma carteira de campanhas — e avisa antes de o problema virar crise.

**Dados 100% simulados.** A carteira (3 clientes fictícios × 3 plataformas) é gerada por código, com incidentes plantados de propósito: quebra de tracking, estouro de gasto, CPA em deriva e fadiga de criativo. Nenhum dado real de cliente é usado.

## O que demonstra

- **Observabilidade:** pipeline que unifica gasto, impressões, cliques, conversões e receita por campanha.
- **Detecção explicável:** quatro regras estatísticas simples (sem caixa-preta) que geram alertas com janela, evidência e o que verificar.
- **Produto:** painel estático (sem build) que consome um JSON gerado pelo pipeline.

## Como rodar

```bash
make setup   # cria .venv e instala dependências
make data    # gera a carteira simulada e escreve web/data/demo.json
make serve   # abre o painel em http://localhost:8040
make check   # lint (ruff + mypy) e testes (pytest)
```

## Estrutura

```
farol/
├── src/farol/        # pipeline em Python
│   ├── config.py     # carteira fictícia e incidentes plantados
│   ├── generator.py  # gerador determinístico (seed)
│   ├── detectors.py  # regras de anomalia
│   └── export.py     # contrato JSON do painel
├── tests/            # pytest: determinismo, incidentes, contrato
└── web/              # painel estático (HTML/CSS/JS puro)
```

## Decisões

| Decisão | Por quê |
|---|---|
| Dados simulados com seed | Demonstração reprodutível e honesta, sem depender de cliente. |
| Regras explicáveis em vez de ML | Alertas que o time de mídia entende e confia; modelo entra depois, com histórico. |
| JSON único como contrato | O painel estático funciona sem backend; fácil de versionar e publicar. |
| Janela do alerta = janela de detecção | A regra confirma quando o desvio se sustenta; a janela mostra quando ela disparou, não a duração inteira do incidente. |
| Cascata detectada de propósito | A fadiga de criativo derruba conversões, então o CPA em deriva também dispara na mesma campanha — dois sintomas reais, não duplicação. |

## Próximos passos

- [ ] Agente de IA que responde perguntas sobre a carteira (versão local + demo roteirizada)
- [ ] Aba de incrementalidade (teste geo/holdout)
- [ ] Análise de criativo por peça
- [ ] Página de case para agências

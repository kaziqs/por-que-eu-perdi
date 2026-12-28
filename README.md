# Por que eu perdi?

Analisador das minhas partidas de League of Legends. O objetivo é descobrir, com dados, em quais situações eu mais perco: depois de uma sequência de derrotas, de madrugada, em partidas longas ou com certos campeões.

> **Em construção.** Hoje o programa busca a minha partida mais recente na API da Riot e resume os números dela.

## Como vai funcionar

```text
API da Riot  →  banco SQLite  →  análise com pandas  →  dados.json  →  página em React
```

## Testes

```powershell
.\.venv\Scripts\python -m pytest
```

Os testes usam respostas falsas no lugar da Riot, então rodam sem chave e sem internet.
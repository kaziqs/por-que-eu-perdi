# cria o dados.json, que tem tudo o que a página vai mostrar.

import json
from datetime import datetime
from pathlib import Path

from coleta import banco, padroes

ARQUIVO = Path("pagina/src/dados.json")


# os 5 campeões que eu mais joguei, do mais jogado para o menos jogado
def mais_jogados(campeoes):
    # reverse=True inverte a ordem: do maior número de partidas para o menor
    em_ordem = sorted(campeoes, key=lambda campeao: campeao["partidas"], reverse=True)
    return em_ordem[:5]


# separa o que a página mostra de uma partida
def resumir_partida(partida):
    comeco = datetime.fromtimestamp(partida["inicio"] / 1000, padroes.FUSO)

    # o id fica de fora de propósito: com ele dá para achar os nomes dos outros jogadores
    return {
        "campeao": partida["campeao"],
        "venceu": partida["venceu"] == 1,  # o banco guarda 1 ou 0
        "abates": partida["abates"],
        "mortes": partida["mortes"],
        "assistencias": partida["assistencias"],
        "farm": partida["farm"],
        "minutos": partida["duracao"] // 60,  # // divide e joga fora o que sobra
        "data": comeco.strftime("%d/%m"),  # dia e mês, como 27/12
    }


# junta a análise, as últimas 20 partidas e a data em um dicionário só
def montar(partidas, hoje):
    pagina = padroes.analisar(partidas)
    pagina["grupos"]["campeao"] = mais_jogados(pagina["grupos"]["campeao"])
    pagina["atualizado_em"] = hoje

    # venceu vale 1 ou 0, então a soma é o número de vitórias. A página desenha um quadrado para cada uma
    pagina["vitorias"] = sum(partida["venceu"] for partida in partidas)

    pagina["ultimas"] = []
    for partida in partidas[:20]:  # as 20 primeiras são as mais novas, porque o banco já entrega em ordem
        pagina["ultimas"].append(resumir_partida(partida))

    return pagina


if __name__ == "__main__":
    conexao = banco.abrir("partidas.db")
    partidas = banco.validas(conexao, 100)
    conexao.close()

    hoje = datetime.now(padroes.FUSO).strftime("%d/%m/%Y")
    pagina = montar(partidas, hoje)

    ARQUIVO.parent.mkdir(parents=True, exist_ok=True)  # cria a pasta pagina/src se ela não existir
    # ensure_ascii=False mantém os acentos, e indent=2 deixa o arquivo fácil de ler
    ARQUIVO.write_text(json.dumps(pagina, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Pronto: {pagina['total']} partidas em {ARQUIVO}")

# calcula em quais situações eu mais ganho e mais perco.

from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

from coleta import banco

FUSO = ZoneInfo("America/Sao_Paulo")
HORA = 60 * 60 * 1000  # 1 hora em milissegundos, como o "inicio" da riot
MINIMO = 10  # com menos partidas que isso, a taxa pode ser só sorte ou azar


# qual período do dia a partida começou
def faixa_horario(inicio):
    # o datetime trabalha com segundos e a riot manda milissegundos, por isso o / 1000
    hora = datetime.fromtimestamp(inicio / 1000, FUSO).hour

    if hora < 6:
        return "Madrugada"
    if hora < 12:
        return "Manhã"
    if hora < 18:
        return "Tarde"
    return "Noite"


def faixa_duracao(segundos):
    if segundos < 25 * 60:
        return "Menos de 25 min"
    if segundos <= 35 * 60:
        return "De 25 a 35 min"
    return "Mais de 35 min"


# em qual lado do mapa eu joguei
def nome_lado(lado):
    if lado == 100:
        return "Blue side"
    if lado == 200:
        return "Red side"
    return None  # sem essa informação, o groupby deixa a partida fora da conta dos lados


# Diz se a partida veio depois de vitória ou de derrotas seguidas
def streak(partidas):
    # recebe as partidas da mais antiga para a mais nova e devolve um nome para cada uma
    nomes = []
    derrotas = 0  # derrotas seguidas até agora
    fim_anterior = None  # None: ainda não passou por nenhuma partida

    for partida in partidas:
        # uma hora ou mais sem jogar começa uma sessão nova, e a contagem volta para zero
        if fim_anterior is None or partida["inicio"] - fim_anterior >= HORA:
            nomes.append("Primeira da sessão")
            derrotas = 0
        elif derrotas == 0:
            nomes.append("Depois de vitória")
        elif derrotas == 1:
            nomes.append("Depois de 1 derrota")
        else:
            nomes.append("Depois de 2 ou mais derrotas")

        # o resultado desta partida só vale para a próxima, por isso vem depois do nome
        if partida["venceu"]:
            derrotas = 0
        else:
            derrotas = derrotas + 1
        fim_anterior = partida["inicio"] + partida["duracao"] * 1000

    return nomes


# diz ao sorted como ordenar: da pior taxa para a melhor, com as de poucas partidas no fim
def ordem(item):
    # o sorted compara primeiro "poucas" (False vem antes de True) e, se empatar, a taxa
    return (item["poucas"], item["taxa"])

# calcula a winrate de várias coisas, como: campeão e horário
def calcular_winrate(tabela, coluna):
    itens = []

    # o groupby separa a tabela em pedaços: um para cada campeão, um para cada horário...
    for nome, pedaco in tabela.groupby(coluna):
        partidas = len(pedaco)
        # venceu vale 1 ou 0, então a soma é o número de vitórias
        # int() porque a soma do pandas é de um tipo que não dá para salvar em JSON
        vitorias = int(pedaco["venceu"].sum())
        itens.append({
            "nome": nome,
            "partidas": partidas,
            "vitorias": vitorias,
            "taxa": round(100 * vitorias / partidas),
            "poucas": partidas < MINIMO,
        })

    return sorted(itens, key=ordem)  # da pior taxa para a melhor


def piores_winrates(grupos, taxa_geral):
    candidatos = []
    for itens in grupos.values():
        for item in itens:
            if not item["poucas"] and item["taxa"] < taxa_geral:
                candidatos.append(item)

    return sorted(candidatos, key=ordem)[:3]  # [:3] fica só com os 3 primeiros


# recebe as partidas e devolve o total, a winrate geral, as piores situações e os grupos
def analisar(partidas):
    # sem partidas, a divisão da taxa seria por zero
    if len(partidas) == 0:
        grupos = {"sequencia": [], "horario": [], "duracao": [], "lado": [], "campeao": []}
        return {"total": 0, "taxa": 0, "piores": [], "grupos": grupos}

    # o banco entrega da mais nova para a mais antiga, e a sequência precisa do contrário
    antigas_primeiro = sorted(partidas, key=lambda partida: partida["inicio"])

    # o DataFrame é uma tabela: uma linha por partida. Aqui ela ganha quatro colunas
    tabela = pd.DataFrame(antigas_primeiro)
    tabela["sequencia"] = streak(antigas_primeiro)
    tabela["horario"] = tabela["inicio"].apply(faixa_horario)  # apply usa a função em cada linha
    tabela["faixa_duracao"] = tabela["duracao"].apply(faixa_duracao)
    tabela["nome_lado"] = tabela["lado"].apply(nome_lado)

    grupos = {
        "sequencia": calcular_winrate(tabela, "sequencia"),
        "horario": calcular_winrate(tabela, "horario"),
        "duracao": calcular_winrate(tabela, "faixa_duracao"),
        "lado": calcular_winrate(tabela, "nome_lado"),
        "campeao": calcular_winrate(tabela, "campeao"),
    }

    total = len(tabela)
    taxa = round(100 * int(tabela["venceu"].sum()) / total)
    return {"total": total, "taxa": taxa, "piores": piores_winrates(grupos, taxa), "grupos": grupos}


def mostrar(titulo, itens):
    print(f"\n{titulo}")
    for item in itens:
        aviso = " (poucas partidas)" if item["poucas"] else ""
        print(f"  {item['nome']}: {item['taxa']}% em {item['partidas']}{aviso}")


if __name__ == "__main__":
    conexao = banco.abrir("partidas.db")
    analise = analisar(banco.validas(conexao, 100))
    conexao.close()

    print(f"{analise['total']} partidas, {analise['taxa']}% de vitória")
    mostrar("Onde eu perco mais", analise["piores"])
    mostrar("Por sequência", analise["grupos"]["sequencia"])
    mostrar("Por horário", analise["grupos"]["horario"])
    mostrar("Por duração", analise["grupos"]["duracao"])
    mostrar("Por lado do mapa", analise["grupos"]["lado"])
    mostrar("Por campeão", analise["grupos"]["campeao"])

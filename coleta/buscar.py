# baixa da riot as partidas que ainda não estão no banco.

import os

from coleta import banco, riot


def buscar_novas(conexao, puuid):
    olhadas = []  # todos os ids que a riot listou nesta busca

    # a riot lista no máximo 100 ids por pedido. Três voltas olham até 300 partidas
    for comeco in (0, 100, 200):
        ids = riot.buscar_ids(puuid, comeco, 100)

        for id in ids:
            if not banco.ja_tem(conexao, id):  # só gasta um pedido com o que falta
                resumo = riot.resumir(riot.buscar_partida(id), puuid)
                banco.salvar(conexao, resumo)
                print(f"Guardei {id}: {resumo['campeao']}")

        olhadas.extend(ids)  # junta os ids desta volta com os das voltas anteriores

        # das 100 válidas mais novas do banco, quantas a riot listou nesta busca?
        # se faltar alguma, pode haver partidas não baixadas entre as novas e as antigas
        encontradas = 0
        for partida in banco.validas(conexao, 100):
            if partida["id"] in olhadas:
                encontradas = encontradas + 1

        if encontradas == 100:
            break  # já temos as 100 que a análise usa


if __name__ == "__main__":
    conexao = banco.abrir("partidas.db")

    puuid = riot.buscar_puuid(os.environ["RIOT_NAME"], os.environ["RIOT_TAG"])
    buscar_novas(conexao, puuid)

    total = len(banco.validas(conexao, 100))
    print(f"Pronto: {total} partidas para analisar")
    conexao.close()

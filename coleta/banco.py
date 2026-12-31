# guarda as partidas no banco SQLite e le de volta.

import sqlite3

def abrir(caminho):
    conexao = sqlite3.connect(caminho)  # se o arquivo ainda não existir, o SQLite cria
    conexao.row_factory = sqlite3.Row  # permite ler cada coluna pelo nome, e não pela posição

    # IF NOT EXISTS: só cria a tabela na primeira vez, sem apagar o que já está salvo
    # PRIMARY KEY: o banco não aceita duas partidas com o mesmo id
    conexao.execute("""
        CREATE TABLE IF NOT EXISTS partidas (
            id TEXT PRIMARY KEY,
            inicio INTEGER,
            duracao INTEGER,
            fila INTEGER,
            remake INTEGER,
            venceu INTEGER,
            campeao TEXT,
            abates INTEGER,
            mortes INTEGER,
            assistencias INTEGER,
            farm INTEGER,
            lado INTEGER
        )
    """)
    return conexao


def salvar(conexao, linha):
    # OR IGNORE: se a partida já estiver no banco, não faz nada em vez de dar erro
    # cada :nome é trocado pelo valor que tem esse nome no dicionário "linha"
    conexao.execute("""
        INSERT OR IGNORE INTO partidas
        VALUES (:id, :inicio, :duracao, :fila, :remake, :venceu,
                :campeao, :abates, :mortes, :assistencias, :farm, :lado)
    """, linha)
    conexao.commit()  # grava no arquivo agora: se o programa parar, esta partida não se perde


def ja_tem(conexao, id):
    # o ? é trocado pelo id. A vírgula em (id,) cria uma tupla de um item só, que o SQLite exige
    resultado = conexao.execute("SELECT id FROM partidas WHERE id = ?", (id,))
    return resultado.fetchone() is not None  # fetchone devolve None quando não acha nada


def validas(conexao, limite=100):
    # 400 normal, 420 solo/duo, 440 flex, 480 e 490 rápidas. o ARAM (450) fica de fora por enquanto
    # duracao >= 600: maior do que 10 minutos (600 segundos), menos de 10 minutos diz pouco sobre como eu jogo
    # DESC: da maior data para a menor, ou seja, da mais nova para a mais antiga
    resultado = conexao.execute("""
        SELECT * FROM partidas
        WHERE fila IN (400, 420, 440, 480, 490) AND remake = 0 AND duracao >= 600
        ORDER BY inicio DESC
        LIMIT ?
    """, (limite,))

    partidas = [] 
    for linha in resultado:
        partidas.append(dict(linha))  # volta a ser um dicionário, como o que o resumir devolve
    return partidas

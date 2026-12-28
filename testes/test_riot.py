"""Testes do coleta/riot.py. Nenhum deles usa a internet nem a chave de verdade."""

import pytest

from coleta import riot


class RespostaFalsa:
    """Imita a resposta do requests, para o teste escolher o que a Riot "respondeu"."""

    def __init__(self, status, corpo=None, headers=None):
        self.status_code = status
        self.corpo = corpo
        self.headers = headers or {}

    def json(self):
        return self.corpo

    def raise_for_status(self):
        pass


def fingir_riot(monkeypatch, respostas):
    """Troca o requests.get por um falso e devolve a lista de endereços pedidos."""
    pedidos = []

    def get_falso(endereco, **resto):
        pedidos.append(endereco)
        return respostas.pop(0)  # entrega uma resposta por pedido, na ordem

    monkeypatch.setattr(riot.requests, "get", get_falso)
    monkeypatch.setattr(riot.time, "sleep", lambda segundos: None)  # não espera de verdade
    return pedidos


# Parte 1: pedir

def test_devolve_o_que_a_riot_respondeu(monkeypatch):
    pedidos = fingir_riot(monkeypatch, [RespostaFalsa(200, {"ok": True})])

    assert riot.pedir("/teste") == {"ok": True}
    assert pedidos == ["https://americas.api.riotgames.com/teste"]


@pytest.mark.parametrize("status", [401, 403])
def test_chave_vencida_explica_o_que_fazer(monkeypatch, status):
    fingir_riot(monkeypatch, [RespostaFalsa(status)])

    with pytest.raises(SystemExit, match="A chave da Riot venceu ou está errada"):
        riot.pedir("/teste")


def test_espera_e_tenta_de_novo_quando_passa_do_limite(monkeypatch):
    pedidos = fingir_riot(monkeypatch, [
        RespostaFalsa(429, headers={"Retry-After": "5"}),
        RespostaFalsa(200, {"ok": True}),
    ])

    assert riot.pedir("/teste") == {"ok": True}
    assert len(pedidos) == 2


# Parte 2: buscar_puuid

def test_nome_com_espaco_e_acento(monkeypatch):
    pedidos = fingir_riot(monkeypatch, [RespostaFalsa(200, {"puuid": "abc"})])

    assert riot.buscar_puuid("João Silva", "BR1") == "abc"
    # Endereço da internet não aceita espaço nem acento: eles viram códigos com %
    assert pedidos[0].endswith("/by-riot-id/Jo%C3%A3o%20Silva/BR1")


# Parte 3: resumir

def test_resumir_guarda_so_os_meus_numeros():
    eu = {
        "puuid": "eu", "win": True, "championName": "Ahri",
        "kills": 7, "deaths": 2, "assists": 9,
        "totalMinionsKilled": 180, "neutralMinionsKilled": 18,
        "gameEndedInEarlySurrender": False,
    }
    outro = {**eu, "puuid": "outro", "championName": "Zed", "win": False}
    partida = {
        "metadata": {"matchId": "BR1_1"},
        "info": {
            "gameStartTimestamp": 1000, "gameDuration": 1860, "queueId": 420,
            "participants": [outro, eu],  # eu não sou o primeiro da lista, de propósito
        },
    }

    assert riot.resumir(partida, "eu") == {
        "id": "BR1_1", "inicio": 1000, "duracao": 1860, "fila": 420,
        "remake": 0, "venceu": 1, "campeao": "Ahri",
        "abates": 7, "mortes": 2, "assistencias": 9,
        "farm": 198,  # 180 tropas + 18 monstros da selva
    }

import os
import time

import requests
from dotenv import load_dotenv
from urllib.parse import quote # codifica espaços e caracteres especiais para usar na url

load_dotenv()

ENDERECO = "https://americas.api.riotgames.com"
PAUSA = 1.3  # a riot aceita 100 pedidos a cada 2 minutos


def pedir(caminho, parametros=None):
    for tentativa in range(3):

        time.sleep(PAUSA) # espera para não passar do limite de requests

        resposta = requests.get( # faz o request para a riot
            ENDERECO + caminho,
            headers={"X-Riot-Token": os.environ["RIOT_KEY"]}, # insere a chave da riot
            params=parametros, 
            timeout=10 # espera 10 segundos para a riot enviar a resposta
        )

        # se a resposta for 401 ou 403, significa que você não tem permissão, ou seja, a api key está errada ou vencida.
        if resposta.status_code in (401, 403):
            raise SystemExit("A chave da Riot venceu ou está errada")

        # se a resposta for 429, significa que passou do limite de requests, então espera o tempo que a riot pediu e tenta de novo.
        if resposta.status_code == 429:
            tempo = int(resposta.headers.get("Retry-After", 1)) # tempo que a riot pediu para esperar
            time.sleep(tempo) 
            continue

        # se a resposta for 400 ou maior, significa que houve algum erro.
        if resposta.status_code >= 400:
            resposta.raise_for_status() # mostra o erro que aconteceu
        return resposta.json()
    
    raise SystemExit("Não foi possível obter os dados após 3 tentativas")

def buscar_puuid(nome, tag): 
    
    nome = quote(nome, safe="")
    tag = quote(tag, safe="")
    
    path = f"/riot/account/v1/accounts/by-riot-id/{nome}/{tag}" # url com o nome e tag já codificados

    dados = pedir(path) # dados da conta
    return dados["puuid"]

def buscar_ids(puuid, comeco, quantidade):

    path = f"/lol/match/v5/matches/by-puuid/{puuid}/ids" # url com o puuid da conta no .env

    params = {
        "start": comeco,
        "count": quantidade
    }

    return pedir(path, params)

def buscar_partida(id):
    path = f"/lol/match/v5/matches/{id}" # url com o id da partida
    return pedir(path)

def resumir(partida, puuid):
    info = partida["info"]
    for participante in info["participants"]:
        if participante["puuid"] == puuid:
            return {
                "id": partida["metadata"]["matchId"],
                "inicio": info["gameStartTimestamp"],
                "campeao": participante["championName"],
                "duracao": info["gameDuration"],
                "fila": info["queueId"],
                "remake": participante["gameEndedInEarlySurrender"],
                "venceu": participante["win"],
                "abates": participante["kills"],
                "mortes": participante["deaths"],
                "assistencias": participante["assists"],
                "farm": participante["totalMinionsKilled"] + participante["neutralMinionsKilled"],
                "lado": participante["teamId"] # 100 é blue side e 200 é red side
            }


if __name__ == "__main__":
    puuid = buscar_puuid(os.environ["RIOT_NAME"], os.environ["RIOT_TAG"])
    ids = buscar_ids(puuid, 0, 1)
    partida = buscar_partida(ids[0])

    print(resumir(partida, puuid))
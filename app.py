from flask import Flask, request, jsonify
import os
import traceback

app = Flask(__name__)


def servidor_para_json(server):
    dados = {}

    campos = [
        "name",
        "address",
        "domain",
        "subdomain",
        "status",
        "software",
        "version",
        "motd",
        "players",
        "slots",
        "port",
        "id",
        "server_id"
    ]

    for campo in campos:
        try:
            valor = getattr(server, campo, None)
            if valor is not None:
                dados[campo] = str(valor)
        except Exception:
            pass

    return dados


def pegar_client():
    from python_aternos import Client

    session = os.getenv("ATERNOS_SESSION", "").strip()
    user = os.getenv("ATERNOS_USER", "").strip()
    senha = os.getenv("ATERNOS_PASS", "").strip()

    client = Client()

    if session:
        client.login_with_session(session)
    elif user and senha:
        client.login(user, senha)
    else:
        raise Exception("Configure ATERNOS_SESSION ou ATERNOS_USER/ATERNOS_PASS no Render.")

    return client


def pegar_servidor(servers):
    if not servers:
        raise Exception("Nenhum servidor encontrado na conta Aternos.")

    index = int(os.getenv("ATERNOS_SERVER_INDEX", "0"))

    if index < 0 or index >= len(servers):
        raise Exception(f"ATERNOS_SERVER_INDEX inválido. Total de servidores: {len(servers)}")

    return servers[index]


@app.route("/")
def home():
    return jsonify({
        "status": True,
        "msg": "API Aternos online",
        "uso": "/aternos?action=list&key=SUA_KEY"
    })


@app.route("/aternos")
def aternos():
    try:
        key_env = os.getenv("API_KEY", "").strip()
        key_req = request.args.get("key", "").strip()

        if not key_env:
            return jsonify({
                "status": False,
                "erro": "Configure API_KEY no Render."
            }), 500

        if key_req != key_env:
            return jsonify({
                "status": False,
                "erro": "API key inválida."
            }), 401

        action = request.args.get("action", "status").strip().lower()

        acoes_validas = [
            "list",
            "status",
            "start",
            "stop",
            "restart",
            "confirm",
            "cancel"
        ]

        if action not in acoes_validas:
            return jsonify({
                "status": False,
                "erro": "Ação inválida.",
                "acoes": acoes_validas
            }), 400

        client = pegar_client()
        account = client.account
        servers = account.list_servers()

        if action == "list":
            return jsonify({
                "status": True,
                "action": "list",
                "total": len(servers),
                "servers": [servidor_para_json(s) for s in servers]
            })

        server = pegar_servidor(servers)

        if action != "status":
            metodo = getattr(server, action, None)

            if not callable(metodo):
                return jsonify({
                    "status": False,
                    "erro": f"A ação '{action}' não existe nessa versão do python-aternos."
                }), 400

            metodo()

        return jsonify({
            "status": True,
            "action": action,
            "server": servidor_para_json(server)
        })

    except Exception as e:
        return jsonify({
            "status": False,
            "erro": str(e),
            "trace": traceback.format_exc()
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime
import os

# Garante que a pasta templates seja encontrada corretamente
template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'templates'))
app = Flask(__name__, template_folder=template_dir)

DB_NAME = "jogo_da_velha.db"

def conectar():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def criar_tabelas():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jogadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL,
            vitorias INTEGER DEFAULT 0,
            derrotas INTEGER DEFAULT 0,
            empates INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS partidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jogador_x TEXT NOT NULL,
            jogador_o TEXT NOT NULL,
            vencedor TEXT,
            data TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

def cadastrar_jogador(nome):
    conn = conectar()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO jogadores (nome) VALUES (?)", (nome,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/salvar_partida", methods=["POST"])
def salvar_partida():
    data = request.json
    jogador_x = data.get("jogador_x", "").strip()
    jogador_o = data.get("jogador_o", "").strip()
    vencedor = data.get("vencedor", "").strip()

    if not jogador_x or not jogador_o:
        return jsonify({"erro": "Nomes inválidos"}), 400

    cadastrar_jogador(jogador_x)
    cadastrar_jogador(jogador_o)

    conn = conectar()
    cursor = conn.cursor()

    data_hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    cursor.execute(
        "INSERT INTO partidas (jogador_x, jogador_o, vencedor, data) VALUES (?, ?, ?, ?)",
        (jogador_x, jogador_o, vencedor, data_hora)
    )

    if vencedor == "Empate":
        cursor.execute("UPDATE jogadores SET empates = empates + 1 WHERE nome = ?", (jogador_x,))
        cursor.execute("UPDATE jogadores SET empates = empates + 1 WHERE nome = ?", (jogador_o,))
    else:
        perdedor = jogador_o if vencedor == jogador_x else jogador_x
        cursor.execute("UPDATE jogadores SET vitorias = vitorias + 1 WHERE nome = ?", (vencedor,))
        cursor.execute("UPDATE jogadores SET derrotas = derrotas + 1 WHERE nome = ?", (perdedor,))

    conn.commit()
    conn.close()

    return jsonify({"sucesso": True})

@app.route("/api/placar")
def placar():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT nome, vitorias, derrotas, empates 
        FROM jogadores 
        ORDER BY vitorias DESC, empates DESC
    """)
    resultados = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(resultados)

@app.route("/api/historico")
def historico():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT jogador_x, jogador_o, vencedor, data 
        FROM partidas 
        ORDER BY id DESC 
        LIMIT 15
    """)
    resultados = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(resultados)

if __name__ == "__main__":
    criar_tabelas()
    #app.run(debug=True, port=5000)
# Libera para a rede e pode definir a porta (ex: 5000) 
app.run(host='0.0.0.0', port=5000)
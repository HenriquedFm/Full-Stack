from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import sqlite3

DB_NAME = "endereco.db"

app = FastAPI(title="API de Endereços com ViaCEP")

# MODELOS (para POST e PUT)
class EnderecoCreate(BaseModel):
    cep: str
    complemento: str

class EnderecoUpdate(BaseModel):
    cep: str
    complemento: str

# BANCO DE DADOS
def criar_tabela():
    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enderecos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cep TEXT,
            endereco TEXT,
            bairro TEXT,
            cidade TEXT,
            estado TEXT,
            complemento TEXT
        );
    """)

    conexao.commit()
    conexao.close()

criar_tabela()

def salvar_no_banco(cep, endereco, bairro, cidade, estado, complemento):
    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("""
        INSERT INTO enderecos (cep, endereco, bairro, cidade, estado, complemento)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (cep, endereco, bairro, cidade, estado, complemento))

    conexao.commit()
    conexao.close()

def buscar_por_id(id):
    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM enderecos WHERE id = ?", (id,))
    resultado = cursor.fetchone()

    conexao.close()
    return resultado

# VIA CEP
def consultar_cep(cep):
    url = f"https://viacep.com.br/ws/{cep}/json/"
    resposta = requests.get(url)

    if resposta.status_code != 200:
        return None

    dados = resposta.json()
    if "erro" in dados:
        return None

    return dados

# CONSULTAR CEP E SALVAR VIACEP
@app.get("/buscar/{cep}")
def buscar_cep_api(cep: str, complemento: str = ""):
    dados = consultar_cep(cep)

    if not dados:
        return {"erro": "CEP inválido ou não encontrado"}

    endereco = dados.get("logradouro")
    bairro = dados.get("bairro")
    cidade = dados.get("localidade")
    estado = dados.get("uf")
    cep_formatado = dados.get("cep")

    salvar_no_banco(cep_formatado, endereco, bairro, cidade, estado, complemento)

    return {
        "mensagem": "Endereço salvo com sucesso!",
        "dados": {
            "cep": cep_formatado,
            "endereco": endereco,
            "bairro": bairro,
            "cidade": cidade,
            "estado": estado,
            "complemento": complemento
        }
    }

# LISTAR TODOS OS ENDEREÇOS
@app.get("/enderecos")
def listar_enderecos_api():
    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM enderecos")
    resultado = cursor.fetchall()
    conexao.close()

    lista = []
    for r in resultado:
        lista.append({
            "id": r[0],
            "cep": r[1],
            "endereco": r[2],
            "bairro": r[3],
            "cidade": r[4],
            "estado": r[5],
            "complemento": r[6]
        })

    return lista

# BUSCAR POR ID
@app.get("/enderecos/{id}")
def buscar_endereco_id(id: int):
    r = buscar_por_id(id)

    if not r:
        raise HTTPException(status_code=404, detail="Endereço não encontrado")

    return {
        "id": r[0],
        "cep": r[1],
        "endereco": r[2],
        "bairro": r[3],
        "cidade": r[4],
        "estado": r[5],
        "complemento": r[6]
    }

# CRIAR ENDEREÇO (via ViaCEP)
@app.post("/enderecos")
def criar_endereco(dados: EnderecoCreate):
    via = consultar_cep(dados.cep)

    if not via:
        raise HTTPException(status_code=400, detail="CEP inválido")

    salvar_no_banco(
        via["cep"],
        via["logradouro"],
        via["bairro"],
        via["localidade"],
        via["uf"],
        dados.complemento
    )

    return {"mensagem": "Endereço criado com sucesso"}

# PUT - ATUALIZAR ENDEREÇO
@app.put("/enderecos/{id}")
def atualizar_endereco(id: int, dados: EnderecoUpdate):
    existente = buscar_por_id(id)

    if not existente:
        raise HTTPException(status_code=404, detail="Endereço não encontrado")

    via = consultar_cep(dados.cep)
    if not via:
        raise HTTPException(status_code=400, detail="CEP inválido")

    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("""
        UPDATE enderecos
        SET cep=?, endereco=?, bairro=?, cidade=?, estado=?, complemento=?
        WHERE id=?
    """, (
        via["cep"],
        via["logradouro"],
        via["bairro"],
        via["localidade"],
        via["uf"],
        dados.complemento,
        id
    ))

    conexao.commit()
    conexao.close()

    return {"mensagem": "Endereço atualizado com sucesso"}

# DELETE - REMOVER ENDEREÇO
@app.delete("/enderecos/{id}")
def remover_endereco(id: int):
    existente = buscar_por_id(id)

    if not existente:
        raise HTTPException(status_code=404, detail="Endereço não encontrado")

    conexao = sqlite3.connect(DB_NAME)
    cursor = conexao.cursor()

    cursor.execute("DELETE FROM enderecos WHERE id = ?", (id,))
    conexao.commit()
    conexao.close()

    return {"mensagem": "Endereço removido com sucesso"}

# ============================
# MENU TERMINAL (ATUALIZADO)
# ============================
def menu_terminal():
    while True:
        print("\n=== MENU CEP ===")
        print("1 - Consultar CEP e salvar")
        print("2 - Listar endereços salvos")
        print("3 - Atualizar endereço por ID")
        print("4 - Sair")
        opcao = input("Escolha: ")

        # CONSULTAR E SALVAR
        if opcao == "1":
            cep = input("Digite o CEP: ")
            complemento = input("Digite o Complemento: ")

            dados = consultar_cep(cep)

            if not dados:
                print("CEP inválido!")
                continue

            endereco = dados["logradouro"]
            bairro = dados["bairro"]
            cidade = dados["localidade"]
            estado = dados["uf"]
            cep_formatado = dados["cep"]

            salvar_no_banco(cep_formatado, endereco, bairro, cidade, estado, complemento)

            print("\n--- Dados Salvos ---")
            print("CEP:", cep_formatado)
            print("Endereço:", endereco)
            print("Bairro:", bairro)
            print("Cidade:", cidade)
            print("Estado:", estado)
            print("Complemento:", complemento)

        # LISTAR
        elif opcao == "2":
            conexao = sqlite3.connect(DB_NAME)
            cursor = conexao.cursor()
            cursor.execute("SELECT * FROM enderecos")
            linhas = cursor.fetchall()
            conexao.close()

            print("\n=== Endereços Salvos ===")
            for linha in linhas:
                print(f"ID: {linha[0]} | {linha[1]} | {linha[2]} | {linha[3]} | {linha[4]} | {linha[5]} | Complemento: {linha[6]}")

        # ATUALIZAR
        elif opcao == "3":
            try:
                id_alvo = int(input("Digite o ID do endereço: "))
            except:
                print("ID inválido!")
                continue

            existente = buscar_por_id(id_alvo)
            if not existente:
                print("Endereço não encontrado!")
                continue

            novo_cep = input("Novo CEP: ")
            complemento = input("Novo complemento: ")

            dados = consultar_cep(novo_cep)
            if not dados:
                print("CEP inválido!")
                continue

            conexao = sqlite3.connect(DB_NAME)
            cursor = conexao.cursor()

            cursor.execute("""
                UPDATE enderecos
                SET cep=?, endereco=?, bairro=?, cidade=?, estado=?, complemento=?
                WHERE id=?
            """, (
                dados["cep"],
                dados["logradouro"],
                dados["bairro"],
                dados["localidade"],
                dados["uf"],
                complemento,
                id_alvo
            ))

            conexao.commit()
            conexao.close()
            print("Endereço atualizado com sucesso!")

        # SAIR
        elif opcao == "4":
            print("Saindo...")
            break

        else:
            print("Opção inválida!")

# EXECUÇÃO DIRETA (MENU)
if __name__ == "__main__":
    menu_terminal()

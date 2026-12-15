from getpass import getpass
from werkzeug.security import generate_password_hash
from database import conectar


def criar_usuario() -> None:
    nome = "Bruno".strip()
    email = "bdcs1516@gmail.com".strip().lower()

    senha = getpass("Digite a senha do StockFlow: ")
    confirmar = getpass("Confirme a senha: ")

    if not senha or senha != confirmar:
        print("Senhas vazias ou diferentes!")
        return

    senha_hash = generate_password_hash(senha)

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            INSERT INTO usuarios (nome, email, senha_hash)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                nome = %s,
                senha_hash = %s,
                ativo = 1
            """,
            (nome, email, senha_hash, nome, senha_hash),
        )

        conexao.commit()
        print("Usuário criado/atualizado com sucesso!")

    except Exception as erro:
        if conexao:
            conexao.rollback()
        print(f"Erro ao criar usuário: {erro}")

    finally:
        if cursor:
            cursor.close()
        if conexao and conexao.is_connected():
            conexao.close()


if __name__ == "__main__":
    criar_usuario()
import os
from database import conectar


# ==========================================================
# FUNÇÕES AUXILIARES
# ==========================================================

def limpar_tela():
    os.system("cls" if os.name == "nt" else "clear")


def pausar():
    input("\nPressione ENTER para continuar...")


def titulo(texto):
    print("=" * 75)
    print(texto.center(75))
    print("=" * 75)


# ==========================================================
# DASHBOARD
# ==========================================================

def dashboard():
    limpar_tela()
    titulo("STOCKFLOW - DASHBOARD")

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        sql = """
        SELECT
            COUNT(*) AS produtos_ativos,

            COALESCE(
                SUM(quantidade),
                0
            ) AS unidades_estoque,

            COALESCE(
                SUM(quantidade * preco),
                0
            ) AS valor_estoque,

            COALESCE(
                SUM(
                    CASE
                        WHEN quantidade <= estoque_minimo
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS produtos_alerta,

            COALESCE(
                SUM(
                    CASE
                        WHEN quantidade = 0
                        THEN 1
                        ELSE 0
                    END
                ),
                0
            ) AS produtos_sem_estoque

        FROM produtos
        WHERE ativo = 1
        """

        cursor.execute(sql)

        dados = cursor.fetchone()

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM produtos
            WHERE ativo = 0
            """
        )

        inativos = cursor.fetchone()["total"]

        print()
        print(f"📦 Produtos ativos:       {dados['produtos_ativos']}")
        print(f"📊 Unidades em estoque:   {dados['unidades_estoque']}")
        print(f"⚠️ Produtos em alerta:    {dados['produtos_alerta']}")
        print(f"🔴 Produtos zerados:      {dados['produtos_sem_estoque']}")
        print(f"🚫 Produtos desativados:  {inativos}")

        valor = float(dados["valor_estoque"])

        print(
            f"💰 Valor total do estoque: "
            f"R$ {valor:,.2f}"
        )

    except Exception as erro:
        print("\n❌ Erro ao carregar dashboard:")
        print(erro)

    finally:
        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# CADASTRAR PRODUTO
# ==========================================================

def cadastrar_produto():
    limpar_tela()
    titulo("CADASTRAR PRODUTO")

    nome = input("\nNome do produto: ").strip()
    categoria = input("Categoria: ").strip()

    if not nome:
        print("\n❌ O nome do produto é obrigatório.")
        pausar()
        return

    try:
        quantidade = int(
            input("Quantidade inicial: ")
        )

        estoque_minimo = int(
            input("Estoque mínimo: ")
        )

        preco = float(
            input("Preço unitário: R$ ")
            .replace(",", ".")
        )

        if quantidade < 0:
            raise ValueError

        if estoque_minimo < 0:
            raise ValueError

        if preco < 0:
            raise ValueError

    except ValueError:
        print("\n❌ Digite valores numéricos válidos.")
        pausar()
        return

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        sql = """
        INSERT INTO produtos
        (
            nome,
            categoria,
            quantidade,
            estoque_minimo,
            preco
        )
        VALUES (%s, %s, %s, %s, %s)
        """

        cursor.execute(
            sql,
            (
                nome,
                categoria,
                quantidade,
                estoque_minimo,
                preco
            )
        )

        produto_id = cursor.lastrowid

        # Registra o estoque inicial
        if quantidade > 0:

            cursor.execute(
                """
                INSERT INTO movimentacoes
                (
                    produto_id,
                    tipo,
                    quantidade,
                    observacao
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    produto_id,
                    "ENTRADA",
                    quantidade,
                    "Estoque inicial"
                )
            )

        conexao.commit()

        print("\n✅ Produto cadastrado com sucesso!")
        print(f"ID criado: {produto_id}")

    except Exception as erro:

        if conexao:
            conexao.rollback()

        print("\n❌ Erro ao cadastrar produto:")
        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# LISTAR PRODUTOS
# ==========================================================

def listar_produtos(
    pausar_depois=True,
    incluir_inativos=False
):

    limpar_tela()

    if incluir_inativos:
        titulo("TODOS OS PRODUTOS")
    else:
        titulo("PRODUTOS ATIVOS")

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        if incluir_inativos:

            sql = """
            SELECT
                id,
                nome,
                categoria,
                quantidade,
                estoque_minimo,
                preco,
                ativo
            FROM produtos
            ORDER BY nome
            """

        else:

            sql = """
            SELECT
                id,
                nome,
                categoria,
                quantidade,
                estoque_minimo,
                preco,
                ativo
            FROM produtos
            WHERE ativo = 1
            ORDER BY nome
            """

        cursor.execute(sql)

        produtos = cursor.fetchall()

        if not produtos:

            print("\nNenhum produto encontrado.")

        else:

            print()

            print(
                f"{'ID':<5}"
                f"{'PRODUTO':<24}"
                f"{'CATEGORIA':<17}"
                f"{'QTD':<7}"
                f"{'MÍN':<7}"
                f"{'PREÇO':<14}"
                f"{'STATUS'}"
            )

            print("-" * 88)

            for produto in produtos:

                quantidade = produto["quantidade"]
                minimo = produto["estoque_minimo"]
                ativo = produto["ativo"]

                if not ativo:
                    status = "🚫 INATIVO"

                elif quantidade == 0:
                    status = "🔴 SEM ESTOQUE"

                elif quantidade <= minimo:
                    status = "⚠️ BAIXO"

                else:
                    status = "✅ OK"

                preco = float(produto["preco"])

                print(
                    f"{produto['id']:<5}"
                    f"{produto['nome'][:22]:<24}"
                    f"{(produto['categoria'] or '-')[:15]:<17}"
                    f"{quantidade:<7}"
                    f"{minimo:<7}"
                    f"R$ {preco:<10.2f}"
                    f"{status}"
                )

    except Exception as erro:

        print("\n❌ Erro ao listar produtos:")
        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    if pausar_depois:
        pausar()


# ==========================================================
# PESQUISAR PRODUTO
# ==========================================================

def pesquisar_produto():
    limpar_tela()
    titulo("PESQUISAR PRODUTO")

    termo = input(
        "\nDigite o nome, categoria ou ID: "
    ).strip()

    if not termo:
        print("\n❌ Informe algo para pesquisar.")
        pausar()
        return

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        pesquisa = f"%{termo}%"

        id_pesquisa = (
            int(termo)
            if termo.isdigit()
            else -1
        )

        sql = """
        SELECT
            id,
            nome,
            categoria,
            quantidade,
            estoque_minimo,
            preco
        FROM produtos

        WHERE ativo = 1

        AND
        (
            nome LIKE %s
            OR categoria LIKE %s
            OR id = %s
        )

        ORDER BY nome
        """

        cursor.execute(
            sql,
            (
                pesquisa,
                pesquisa,
                id_pesquisa
            )
        )

        produtos = cursor.fetchall()

        if not produtos:

            print("\n❌ Nenhum produto encontrado.")

        else:

            print(
                f"\nEncontrados: {len(produtos)}"
            )

            print("-" * 60)

            for produto in produtos:

                print(
                    f"\nID: {produto['id']}"
                )

                print(
                    f"Produto: {produto['nome']}"
                )

                print(
                    f"Categoria: "
                    f"{produto['categoria'] or '-'}"
                )

                print(
                    f"Quantidade: "
                    f"{produto['quantidade']}"
                )

                print(
                    f"Estoque mínimo: "
                    f"{produto['estoque_minimo']}"
                )

                print(
                    f"Preço: R$ "
                    f"{float(produto['preco']):.2f}"
                )

                print("-" * 60)

    except Exception as erro:

        print("\n❌ Erro ao pesquisar:")
        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# EDITAR PRODUTO
# ==========================================================

def editar_produto():

    listar_produtos(
        pausar_depois=False
    )

    try:
        produto_id = int(
            input(
                "\nDigite o ID do produto "
                "que deseja editar: "
            )
        )

    except ValueError:
        print("\n❌ ID inválido.")
        pausar()
        return

    conexao = None
    cursor = None

    try:
        conexao = conectar()

        cursor = conexao.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM produtos
            WHERE id = %s
            AND ativo = 1
            """,
            (produto_id,)
        )

        produto = cursor.fetchone()

        if not produto:

            print(
                "\n❌ Produto não encontrado."
            )

            pausar()
            return

        print(
            "\nDeixe vazio para manter "
            "o valor atual.\n"
        )

        nome = input(
            f"Nome [{produto['nome']}]: "
        ).strip()

        categoria = input(
            f"Categoria "
            f"[{produto['categoria'] or '-'}]: "
        ).strip()

        minimo = input(
            f"Estoque mínimo "
            f"[{produto['estoque_minimo']}]: "
        ).strip()

        preco = input(
            f"Preço "
            f"[R$ {produto['preco']}]: "
        ).strip()

        novo_nome = (
            nome or produto["nome"]
        )

        nova_categoria = (
            categoria
            or produto["categoria"]
        )

        try:

            novo_minimo = (
                int(minimo)
                if minimo
                else produto["estoque_minimo"]
            )

            novo_preco = (
                float(
                    preco.replace(",", ".")
                )
                if preco
                else produto["preco"]
            )

            if novo_minimo < 0:
                raise ValueError

            if novo_preco < 0:
                raise ValueError

        except ValueError:

            print("\n❌ Valor inválido.")
            pausar()
            return

        cursor.execute(
            """
            UPDATE produtos
            SET
                nome = %s,
                categoria = %s,
                estoque_minimo = %s,
                preco = %s

            WHERE id = %s
            """,
            (
                novo_nome,
                nova_categoria,
                novo_minimo,
                novo_preco,
                produto_id
            )
        )

        conexao.commit()

        print(
            "\n✅ Produto atualizado "
            "com sucesso!"
        )

    except Exception as erro:

        if conexao:
            conexao.rollback()

        print("\n❌ Erro ao editar produto:")
        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# MOVIMENTAÇÃO DE ESTOQUE
# ==========================================================

def movimentar_estoque(tipo):

    listar_produtos(
        pausar_depois=False
    )

    try:
        produto_id = int(
            input("\nID do produto: ")
        )

        quantidade = int(
            input("Quantidade: ")
        )

        if quantidade <= 0:
            raise ValueError

    except ValueError:

        print(
            "\n❌ ID ou quantidade inválida."
        )

        pausar()
        return

    observacao = input(
        "Observação: "
    ).strip()

    conexao = None
    cursor = None

    try:
        conexao = conectar()

        cursor = conexao.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM produtos
            WHERE id = %s
            AND ativo = 1
            FOR UPDATE
            """,
            (produto_id,)
        )

        produto = cursor.fetchone()

        if not produto:

            print(
                "\n❌ Produto inexistente "
                "ou desativado."
            )

            conexao.rollback()
            pausar()
            return

        estoque_atual = (
            produto["quantidade"]
        )

        if tipo == "ENTRADA":

            novo_estoque = (
                estoque_atual
                + quantidade
            )

        else:

            if quantidade > estoque_atual:

                print(
                    "\n❌ Estoque insuficiente."
                )

                print(
                    f"Disponível: "
                    f"{estoque_atual}"
                )

                conexao.rollback()
                pausar()
                return

            novo_estoque = (
                estoque_atual
                - quantidade
            )

        cursor.execute(
            """
            UPDATE produtos
            SET quantidade = %s
            WHERE id = %s
            """,
            (
                novo_estoque,
                produto_id
            )
        )

        cursor.execute(
            """
            INSERT INTO movimentacoes
            (
                produto_id,
                tipo,
                quantidade,
                observacao
            )

            VALUES (%s, %s, %s, %s)
            """,
            (
                produto_id,
                tipo,
                quantidade,
                observacao or None
            )
        )

        conexao.commit()

        print(
            "\n✅ Movimentação realizada!"
        )

        print(
            f"\nProduto: "
            f"{produto['nome']}"
        )

        print(
            f"Estoque anterior: "
            f"{estoque_atual}"
        )

        print(
            f"Movimentação: "
            f"{tipo}"
        )

        print(
            f"Quantidade: "
            f"{quantidade}"
        )

        print(
            f"Novo estoque: "
            f"{novo_estoque}"
        )

        if novo_estoque == 0:

            print(
                "\n🔴 PRODUTO SEM ESTOQUE!"
            )

        elif (
            novo_estoque
            <= produto["estoque_minimo"]
        ):

            print(
                "\n⚠️ PRODUTO COM "
                "ESTOQUE BAIXO!"
            )

    except Exception as erro:

        if conexao:
            conexao.rollback()

        print(
            "\n❌ Erro na movimentação:"
        )

        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


def entrada_estoque():
    movimentar_estoque("ENTRADA")


def saida_estoque():
    movimentar_estoque("SAIDA")


# ==========================================================
# ESTOQUE BAIXO
# ==========================================================

def estoque_baixo():
    limpar_tela()

    titulo(
        "ALERTA DE ESTOQUE"
    )

    conexao = None
    cursor = None

    try:
        conexao = conectar()

        cursor = conexao.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                id,
                nome,
                categoria,
                quantidade,
                estoque_minimo

            FROM produtos

            WHERE
                ativo = 1
                AND quantidade <= estoque_minimo

            ORDER BY quantidade
            """
        )

        produtos = cursor.fetchall()

        if not produtos:

            print(
                "\n✅ Nenhum produto "
                "em situação de alerta."
            )

        else:

            print(
                "\n⚠️ Produtos que precisam "
                "de atenção:\n"
            )

            for produto in produtos:

                if produto["quantidade"] == 0:
                    status = "🔴 SEM ESTOQUE"
                else:
                    status = "🟡 ESTOQUE BAIXO"

                print(
                    f"ID: {produto['id']}"
                )

                print(
                    f"Produto: "
                    f"{produto['nome']}"
                )

                print(
                    f"Categoria: "
                    f"{produto['categoria'] or '-'}"
                )

                print(
                    f"Estoque atual: "
                    f"{produto['quantidade']}"
                )

                print(
                    f"Estoque mínimo: "
                    f"{produto['estoque_minimo']}"
                )

                print(
                    f"Status: {status}"
                )

                print("-" * 50)

    except Exception as erro:

        print(
            "\n❌ Erro ao consultar estoque:"
        )

        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# HISTÓRICO
# ==========================================================

def historico():
    limpar_tela()

    titulo(
        "HISTÓRICO DE MOVIMENTAÇÕES"
    )

    conexao = None
    cursor = None

    try:
        conexao = conectar()

        cursor = conexao.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                m.id,
                p.nome AS produto,
                m.tipo,
                m.quantidade,
                m.observacao,
                m.data_movimentacao

            FROM movimentacoes AS m

            INNER JOIN produtos AS p
                ON p.id = m.produto_id

            ORDER BY
                m.data_movimentacao DESC
            """
        )

        movimentacoes = (
            cursor.fetchall()
        )

        if not movimentacoes:

            print(
                "\nNenhuma movimentação."
            )

        else:

            for movimento in movimentacoes:

                simbolo = (
                    "➕"
                    if movimento["tipo"]
                    == "ENTRADA"
                    else "➖"
                )

                data = movimento[
                    "data_movimentacao"
                ].strftime(
                    "%d/%m/%Y %H:%M:%S"
                )

                print()

                print(
                    f"{simbolo} "
                    f"{movimento['tipo']}"
                )

                print(
                    f"Produto: "
                    f"{movimento['produto']}"
                )

                print(
                    f"Quantidade: "
                    f"{movimento['quantidade']}"
                )

                print(
                    f"Data: {data}"
                )

                print(
                    f"Observação: "
                    f"{movimento['observacao'] or '-'}"
                )

                print("-" * 55)

    except Exception as erro:

        print(
            "\n❌ Erro ao consultar histórico:"
        )

        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# ATIVAR / DESATIVAR
# ==========================================================

def alterar_status_produto():

    listar_produtos(
        pausar_depois=False,
        incluir_inativos=True
    )

    try:
        produto_id = int(
            input(
                "\nDigite o ID do produto: "
            )
        )

    except ValueError:

        print("\n❌ ID inválido.")
        pausar()
        return

    conexao = None
    cursor = None

    try:
        conexao = conectar()

        cursor = conexao.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT
                id,
                nome,
                ativo
            FROM produtos
            WHERE id = %s
            """,
            (produto_id,)
        )

        produto = cursor.fetchone()

        if not produto:

            print(
                "\n❌ Produto não encontrado."
            )

            pausar()
            return

        novo_status = (
            0
            if produto["ativo"] == 1
            else 1
        )

        if novo_status == 0:

            confirmacao = input(
                f"\nDesativar "
                f"'{produto['nome']}'? "
                f"(s/n): "
            ).lower()

        else:

            confirmacao = input(
                f"\nReativar "
                f"'{produto['nome']}'? "
                f"(s/n): "
            ).lower()

        if confirmacao != "s":

            print(
                "\nOperação cancelada."
            )

            pausar()
            return

        cursor.execute(
            """
            UPDATE produtos
            SET ativo = %s
            WHERE id = %s
            """,
            (
                novo_status,
                produto_id
            )
        )

        conexao.commit()

        if novo_status == 1:

            print(
                "\n✅ Produto reativado!"
            )

        else:

            print(
                "\n✅ Produto desativado!"
            )

            print(
                "O histórico foi preservado."
            )

    except Exception as erro:

        if conexao:
            conexao.rollback()

        print(
            "\n❌ Erro ao alterar status:"
        )

        print(erro)

    finally:

        if cursor:
            cursor.close()

        if conexao and conexao.is_connected():
            conexao.close()

    pausar()


# ==========================================================
# MENU
# ==========================================================

def menu():

    while True:

        limpar_tela()

        titulo(
            "STOCKFLOW - SISTEMA DE GESTÃO DE ESTOQUE"
        )

        print("\n1  - Dashboard")
        print("2  - Cadastrar produto")
        print("3  - Listar produtos")
        print("4  - Pesquisar produto")
        print("5  - Editar produto")
        print("6  - Entrada de estoque")
        print("7  - Saída de estoque")
        print("8  - Produtos com estoque baixo")
        print("9  - Histórico de movimentações")
        print("10 - Ativar / Desativar produto")
        print("0  - Sair")

        opcao = input(
            "\nEscolha uma opção: "
        ).strip()

        if opcao == "1":
            dashboard()

        elif opcao == "2":
            cadastrar_produto()

        elif opcao == "3":
            listar_produtos()

        elif opcao == "4":
            pesquisar_produto()

        elif opcao == "5":
            editar_produto()

        elif opcao == "6":
            entrada_estoque()

        elif opcao == "7":
            saida_estoque()

        elif opcao == "8":
            estoque_baixo()

        elif opcao == "9":
            historico()

        elif opcao == "10":
            alterar_status_produto()

        elif opcao == "0":

            print(
                "\n✅ StockFlow encerrado."
            )

            break

        else:

            print(
                "\n❌ Opção inválida."
            )

            pausar()


# ==========================================================
# INÍCIO
# ==========================================================

if __name__ == "__main__":
    menu()
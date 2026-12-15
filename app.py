import csv
from functools import wraps
import io
import os
from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from database import conectar

app = Flask(__name__)

# Usa variável de ambiente quando disponível, com fallback local para desenvolvimento
app.secret_key = os.getenv("SECRET_KEY", "stockflow-chave-dev")


def formatar_brl(valor) -> str:
    """
    Converte números para o formato monetário brasileiro.

    Exemplo:
    3510.50 -> R$ 3.510,50
    """
    numero = float(valor or 0)
    formatado = f"{numero:,.2f}"
    formatado = formatado.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatado}"


app.jinja_env.filters["brl"] = formatar_brl


def login_required(funcao):
    @wraps(funcao)
    def wrapper(*args, **kwargs):
        if not session.get("usuario_id"):
            flash("Faça login para acessar o sistema.", "warning")
            return redirect(url_for("login"))
        return funcao(*args, **kwargs)

    return wrapper


def _fechar_recursos(conexao, cursor) -> None:
    if cursor:
        cursor.close()
    if conexao and conexao.is_connected():
        conexao.close()


def _buscar_historico(cursor, tipo="", produto_id=None, data_inicio="", data_fim=""):
    filtros = []
    parametros = []

    tipo_limpo = (tipo or "").strip().upper()
    if tipo_limpo in ("ENTRADA", "SAIDA"):
        filtros.append("m.tipo = %s")
        parametros.append(tipo_limpo)

    if produto_id:
        filtros.append("m.produto_id = %s")
        parametros.append(produto_id)

    if data_inicio:
        filtros.append("DATE(m.data_movimentacao) >= %s")
        parametros.append(data_inicio)

    if data_fim:
        filtros.append("DATE(m.data_movimentacao) <= %s")
        parametros.append(data_fim)

    where_sql = f"WHERE {' AND '.join(filtros)}" if filtros else ""

    cursor.execute(
        f"""
        SELECT
            m.id,
            p.nome AS produto,
            m.tipo,
            m.quantidade,
            m.observacao,
            m.data_movimentacao,
            COALESCE(u.nome, 'Sistema') AS usuario
        FROM movimentacoes AS m
        INNER JOIN produtos AS p
            ON p.id = m.produto_id
        LEFT JOIN usuarios AS u
            ON u.id = m.usuario_id
        {where_sql}
        ORDER BY m.data_movimentacao DESC
        """,
        tuple(parametros),
    )
    return cursor.fetchall()


# ==========================================================
# AUTENTICAÇÃO
# ==========================================================


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("usuario_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        if not email or not senha:
            flash("Informe e-mail e senha.", "danger")
            return redirect(url_for("login"))

        conexao = None
        cursor = None

        try:
            conexao = conectar()
            cursor = conexao.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    id,
                    nome,
                    email,
                    senha_hash,
                    ativo
                FROM usuarios
                WHERE email = %s
                """,
                (email,),
            )
            usuario = cursor.fetchone()

            if (
                usuario
                and usuario["ativo"]
                and check_password_hash(usuario["senha_hash"], senha)
            ):
                session["usuario_id"] = usuario["id"]
                session["usuario_nome"] = usuario["nome"]
                flash(f"Bem-vindo, {usuario['nome']}!", "success")
                return redirect(url_for("dashboard"))

            flash("E-mail ou senha inválidos.", "danger")
            return redirect(url_for("login"))

        except Exception as erro:
            flash(f"Erro ao autenticar: {erro}", "danger")
            return redirect(url_for("login"))

        finally:
            _fechar_recursos(conexao, cursor)

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sessão encerrada.", "warning")
    return redirect(url_for("login"))


# ==========================================================
# DASHBOARD
# ==========================================================


@app.route("/")
@login_required
def dashboard():
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        # Indicadores principais
        cursor.execute(
            """
            SELECT
                COUNT(*) AS produtos_ativos,
                COALESCE(SUM(quantidade), 0) AS unidades_estoque,
                COALESCE(SUM(quantidade * preco), 0) AS valor_estoque,
                COALESCE(
                    SUM(
                        CASE
                            WHEN quantidade <= estoque_minimo THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS produtos_alerta,
                COALESCE(
                    SUM(
                        CASE
                            WHEN quantidade = 0 THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS produtos_zerados
            FROM produtos
            WHERE ativo = 1
            """
        )
        dados = cursor.fetchone()

        # Produtos com estoque baixo
        cursor.execute(
            """
            SELECT
                id,
                nome,
                quantidade,
                estoque_minimo
            FROM produtos
            WHERE
                ativo = 1
                AND quantidade <= estoque_minimo
            ORDER BY quantidade ASC
            LIMIT 5
            """
        )
        alertas = cursor.fetchall()

        # Últimas movimentações
        cursor.execute(
            """
            SELECT
                m.tipo,
                m.quantidade,
                p.nome AS produto,
                m.data_movimentacao,
                COALESCE(u.nome, 'Sistema') AS usuario
            FROM movimentacoes AS m
            INNER JOIN produtos AS p
                ON p.id = m.produto_id
            LEFT JOIN usuarios AS u
                ON u.id = m.usuario_id
            ORDER BY m.data_movimentacao DESC
            LIMIT 5
            """
        )
        ultimas_movimentacoes = cursor.fetchall()

        # Gráfico entradas x saídas (últimos 7 dias)
        cursor.execute(
            """
            SELECT
                DATE(data_movimentacao) AS dia,
                SUM(
                    CASE
                        WHEN tipo = 'ENTRADA' THEN quantidade
                        ELSE 0
                    END
                ) AS entradas,
                SUM(
                    CASE
                        WHEN tipo = 'SAIDA' THEN quantidade
                        ELSE 0
                    END
                ) AS saidas
            FROM movimentacoes
            WHERE data_movimentacao >= CURDATE() - INTERVAL 6 DAY
            GROUP BY DATE(data_movimentacao)
            ORDER BY dia
            """
        )
        movimentacoes_grafico = cursor.fetchall()

        grafico_datas = []
        grafico_entradas = []
        grafico_saidas = []

        for movimento in movimentacoes_grafico:
            grafico_datas.append(movimento["dia"].strftime("%d/%m"))
            grafico_entradas.append(int(movimento["entradas"] or 0))
            grafico_saidas.append(int(movimento["saidas"] or 0))

        # Gráfico estoque por produto
        cursor.execute(
            """
            SELECT
                nome,
                quantidade
            FROM produtos
            WHERE ativo = 1
            ORDER BY quantidade DESC
            LIMIT 8
            """
        )
        produtos_grafico = cursor.fetchall()

        grafico_produtos = [produto["nome"] for produto in produtos_grafico]
        grafico_quantidades = [produto["quantidade"] for produto in produtos_grafico]

        return render_template(
            "dashboard.html",
            dados=dados,
            alertas=alertas,
            movimentacoes=ultimas_movimentacoes,
            grafico_datas=grafico_datas,
            grafico_entradas=grafico_entradas,
            grafico_saidas=grafico_saidas,
            grafico_produtos=grafico_produtos,
            grafico_quantidades=grafico_quantidades,
        )

    except Exception as erro:
        return f"Erro ao carregar dashboard: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


# ==========================================================
# LISTAR / PESQUISAR PRODUTOS
# ==========================================================


@app.route("/produtos")
@login_required
def produtos():
    pesquisa = request.args.get("q", "").strip()
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        if pesquisa:
            termo = f"%{pesquisa}%"
            cursor.execute(
                """
                SELECT *
                FROM produtos
                WHERE
                    nome LIKE %s
                    OR categoria LIKE %s
                ORDER BY ativo DESC, nome
                """,
                (termo, termo),
            )
        else:
            cursor.execute(
                """
                SELECT *
                FROM produtos
                ORDER BY ativo DESC, nome
                """
            )

        lista_produtos = cursor.fetchall()
        return render_template(
            "produtos.html",
            produtos=lista_produtos,
            pesquisa=pesquisa,
        )

    except Exception as erro:
        return f"Erro ao carregar produtos: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


# ==========================================================
# CADASTRAR PRODUTO
# ==========================================================


@app.route("/produtos/novo", methods=["GET", "POST"])
@login_required
def novo_produto():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        categoria = request.form.get("categoria", "").strip()

        try:
            quantidade = int(request.form.get("quantidade", 0))
            estoque_minimo = int(request.form.get("estoque_minimo", 0))
            preco = float(request.form.get("preco", 0).replace(",", "."))

            if quantidade < 0 or estoque_minimo < 0 or preco < 0:
                raise ValueError
        except ValueError:
            flash("Informe valores numéricos válidos e não negativos.", "danger")
            return redirect(url_for("novo_produto"))

        if not nome:
            flash("O nome do produto é obrigatório.", "danger")
            return redirect(url_for("novo_produto"))

        conexao = None
        cursor = None

        try:
            conexao = conectar()
            cursor = conexao.cursor()

            cursor.execute(
                """
                INSERT INTO produtos
                    (nome, categoria, quantidade, estoque_minimo, preco)
                VALUES
                    (%s, %s, %s, %s, %s)
                """,
                (nome, categoria, quantidade, estoque_minimo, preco),
            )

            produto_id = cursor.lastrowid
            usuario_id = session.get("usuario_id")

            if quantidade > 0:
                cursor.execute(
                    """
                    INSERT INTO movimentacoes
                        (produto_id, tipo, quantidade, observacao, usuario_id)
                    VALUES
                        (%s, %s, %s, %s, %s)
                    """,
                    (produto_id, "ENTRADA", quantidade, "Estoque inicial", usuario_id),
                )

            conexao.commit()
            flash("Produto cadastrado com sucesso!", "success")
            return redirect(url_for("produtos"))

        except Exception as erro:
            if conexao:
                conexao.rollback()
            flash(f"Erro ao cadastrar produto: {erro}", "danger")

        finally:
            _fechar_recursos(conexao, cursor)

    return render_template("produto_form.html", produto=None)


# ==========================================================
# EDITAR PRODUTO
# ==========================================================


@app.route("/produtos/<int:produto_id>/editar", methods=["GET", "POST"])
@login_required
def editar_produto(produto_id):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        if request.method == "POST":
            nome = request.form.get("nome", "").strip()
            categoria = request.form.get("categoria", "").strip()

            try:
                estoque_minimo = int(request.form.get("estoque_minimo", 0))
                preco = float(request.form.get("preco", 0).replace(",", "."))
                if estoque_minimo < 0 or preco < 0:
                    raise ValueError
            except ValueError:
                flash("Informe valores numéricos válidos e não negativos.", "danger")
                return redirect(url_for("editar_produto", produto_id=produto_id))

            if not nome:
                flash("O nome do produto é obrigatório.", "danger")
                return redirect(url_for("editar_produto", produto_id=produto_id))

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
                (nome, categoria, estoque_minimo, preco, produto_id),
            )

            conexao.commit()
            flash("Produto atualizado!", "success")
            return redirect(url_for("produtos"))

        cursor.execute(
            """
            SELECT *
            FROM produtos
            WHERE id = %s
            """,
            (produto_id,),
        )
        produto = cursor.fetchone()

        if not produto:
            flash("Produto não encontrado.", "danger")
            return redirect(url_for("produtos"))

        return render_template("produto_form.html", produto=produto)

    except Exception as erro:
        if conexao:
            conexao.rollback()
        return f"Erro: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


# ==========================================================
# MOVIMENTAÇÃO
# ==========================================================


@app.route("/movimentacao/<tipo>", methods=["GET", "POST"])
@login_required
def movimentacao(tipo):
    tipo = tipo.upper()

    if tipo not in ["ENTRADA", "SAIDA"]:
        return redirect(url_for("dashboard"))

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        if request.method == "POST":
            produto_id = int(request.form["produto_id"])
            quantidade = int(request.form["quantidade"])
            observacao = request.form.get("observacao", "").strip()
            usuario_id = session.get("usuario_id")

            if quantidade <= 0:
                flash("A quantidade deve ser maior que zero.", "danger")
                return redirect(request.url)

            cursor.execute(
                """
                SELECT *
                FROM produtos
                WHERE
                    id = %s
                    AND ativo = 1
                FOR UPDATE
                """,
                (produto_id,),
            )
            produto = cursor.fetchone()

            if not produto:
                flash("Produto não encontrado.", "danger")
                return redirect(request.url)

            estoque_atual = produto["quantidade"]

            if tipo == "ENTRADA":
                novo_estoque = estoque_atual + quantidade
            else:
                if quantidade > estoque_atual:
                    flash("Estoque insuficiente.", "danger")
                    return redirect(request.url)
                novo_estoque = estoque_atual - quantidade

            cursor.execute(
                """
                UPDATE produtos
                SET quantidade = %s
                WHERE id = %s
                """,
                (novo_estoque, produto_id),
            )

            cursor.execute(
                """
                INSERT INTO movimentacoes
                    (produto_id, tipo, quantidade, observacao, usuario_id)
                VALUES
                    (%s, %s, %s, %s, %s)
                """,
                (produto_id, tipo, quantidade, observacao or None, usuario_id),
            )

            conexao.commit()
            flash(f"{tipo.title()} registrada com sucesso!", "success")
            return redirect(url_for("dashboard"))

        cursor.execute(
            """
            SELECT
                id,
                nome,
                quantidade
            FROM produtos
            WHERE ativo = 1
            ORDER BY nome
            """
        )
        lista_produtos = cursor.fetchall()
        produto_selecionado = request.args.get("produto_id", type=int)

        return render_template(
            "movimentacao.html",
            produtos=lista_produtos,
            tipo=tipo,
            produto_selecionado=produto_selecionado,
        )

    except Exception as erro:
        if conexao:
            conexao.rollback()
        return f"Erro: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


# ==========================================================
# ATIVAR / DESATIVAR
# ==========================================================


@app.route("/produtos/<int:produto_id>/status", methods=["POST"])
@login_required
def alterar_status(produto_id):
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT ativo
            FROM produtos
            WHERE id = %s
            """,
            (produto_id,),
        )
        produto = cursor.fetchone()

        if not produto:
            flash("Produto não encontrado.", "danger")
            return redirect(url_for("produtos"))

        novo_status = 0 if produto["ativo"] else 1

        cursor.execute(
            """
            UPDATE produtos
            SET ativo = %s
            WHERE id = %s
            """,
            (novo_status, produto_id),
        )

        conexao.commit()

        if novo_status:
            flash("Produto reativado.", "success")
        else:
            flash("Produto desativado.", "warning")

    except Exception as erro:
        if conexao:
            conexao.rollback()
        flash(f"Erro: {erro}", "danger")

    finally:
        _fechar_recursos(conexao, cursor)

    return redirect(url_for("produtos"))


# ==========================================================
# HISTÓRICO E EXPORTAÇÃO CSV
# ==========================================================


@app.route("/historico")
@login_required
def historico():
    tipo = request.args.get("tipo", "").strip().upper()
    produto_id = request.args.get("produto_id", type=int)
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("SELECT id, nome FROM produtos ORDER BY nome")
        produtos_filtro = cursor.fetchall()

        movimentacoes = _buscar_historico(
            cursor=cursor,
            tipo=tipo,
            produto_id=produto_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )

        return render_template(
            "historico.html",
            movimentacoes=movimentacoes,
            produtos_filtro=produtos_filtro,
            filtro_tipo=tipo,
            filtro_produto_id=produto_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )

    except Exception as erro:
        return f"Erro: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


@app.route("/historico/exportar.csv")
@login_required
def exportar_historico_csv():
    tipo = request.args.get("tipo", "").strip().upper()
    produto_id = request.args.get("produto_id", type=int)
    data_inicio = request.args.get("data_inicio", "").strip()
    data_fim = request.args.get("data_fim", "").strip()

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        movimentacoes = _buscar_historico(
            cursor=cursor,
            tipo=tipo,
            produto_id=produto_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )

        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";")
        writer.writerow(
            ["ID", "Produto", "Tipo", "Quantidade", "Responsavel", "Observacao", "Data"]
        )

        for item in movimentacoes:
            data_fmt = (
                item["data_movimentacao"].strftime("%d/%m/%Y %H:%M")
                if item.get("data_movimentacao")
                else ""
            )
            writer.writerow([
                item["id"],
                item["produto"],
                item["tipo"],
                item["quantidade"],
                item.get("usuario") or "Sistema",
                item.get("observacao") or "",
                data_fmt,
            ])

        csv_bytes = ("\ufeff" + buffer.getvalue()).encode("utf-8")
        return Response(
            csv_bytes,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=historico_movimentacoes.csv"
            },
        )

    except Exception as erro:
        return f"Erro ao exportar CSV: {erro}"

    finally:
        _fechar_recursos(conexao, cursor)


# ==========================================================
# EXECUTAR
# ==========================================================

if __name__ == "__main__":
    modo_debug = os.getenv("FLASK_DEBUG", "1").lower() in ("1", "true", "yes")
    app.run(debug=modo_debug)
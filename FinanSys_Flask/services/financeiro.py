"""Regras financeiras: validação, consultas e operações no SQLite."""
import csv
import io
from datetime import date
from banco import conectar


def para_centavos(valor_texto):
    """Converte valores brasileiros como 1.234,56 para centavos inteiros."""
    texto = str(valor_texto).strip().replace("R$", "").replace(" ", "")
    if not texto:
        raise ValueError("Informe um valor.")
    texto = texto.replace(".", "").replace(",", ".")
    try:
        valor = round(float(texto) * 100)
    except ValueError:
        raise ValueError("Valor inválido. Exemplo: 125,90.")
    if valor <= 0:
        raise ValueError("O valor precisa ser maior que zero.")
    return valor


def moeda(centavos):
    """Formata centavos no padrão monetário brasileiro."""
    valor = int(centavos or 0)
    inteiro, decimal = divmod(abs(valor), 100)
    formatado = f"{inteiro:,}".replace(",", ".")
    sinal = "-" if valor < 0 else ""
    return f"{sinal}R$ {formatado},{decimal:02d}"


def listar_categorias(tipo=None):
    with conectar() as con:
        if tipo:
            return con.execute(
                "SELECT * FROM categorias WHERE tipo = ? ORDER BY nome", (tipo,)
            ).fetchall()
        return con.execute("SELECT * FROM categorias ORDER BY tipo, nome").fetchall()


def criar_categoria(nome, tipo):
    nome = nome.strip()
    if not nome or tipo not in ("receita", "despesa"):
        raise ValueError("Informe um nome e um tipo válido.")
    try:
        with conectar() as con:
            con.execute("INSERT INTO categorias (nome, tipo) VALUES (?, ?)", (nome, tipo))
    except Exception as erro:
        if "UNIQUE" in str(erro):
            raise ValueError("Já existe uma categoria com esse nome.")
        raise


def excluir_categoria(categoria_id):
    with conectar() as con:
        usada = con.execute(
            "SELECT COUNT(*) FROM lancamentos WHERE categoria_id = ?", (categoria_id,)
        ).fetchone()[0]
        if usada:
            raise ValueError("Não é possível excluir uma categoria que possui lançamentos.")
        con.execute("DELETE FROM categorias WHERE id = ?", (categoria_id,))


def salvar_lancamento(dados, lancamento_id=None):
    descricao = dados.get("descricao", "").strip()
    tipo = dados.get("tipo", "")
    data = dados.get("data", "")
    observacao = dados.get("observacao", "").strip()
    categoria_id = dados.get("categoria_id", "")
    valor = para_centavos(dados.get("valor", ""))
    if not descricao or tipo not in ("receita", "despesa"):
        raise ValueError("Preencha a descrição e selecione o tipo.")
    try:
        date.fromisoformat(data)
        categoria_id = int(categoria_id)
    except (ValueError, TypeError):
        raise ValueError("Data ou categoria inválida.")
    with conectar() as con:
        categoria = con.execute(
            "SELECT tipo FROM categorias WHERE id = ?", (categoria_id,)
        ).fetchone()
        if not categoria or categoria["tipo"] != tipo:
            raise ValueError("A categoria precisa corresponder ao tipo do lançamento.")
        if lancamento_id:
            con.execute(
                """UPDATE lancamentos SET descricao=?, valor_centavos=?, data=?,
                   tipo=?, categoria_id=?, observacao=? WHERE id=?""",
                (descricao, valor, data, tipo, categoria_id, observacao, lancamento_id),
            )
        else:
            con.execute(
                """INSERT INTO lancamentos
                   (descricao, valor_centavos, data, tipo, categoria_id, observacao)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (descricao, valor, data, tipo, categoria_id, observacao),
            )


def obter_lancamento(lancamento_id):
    with conectar() as con:
        return con.execute(
            """SELECT l.*, c.nome AS categoria_nome FROM lancamentos l
               JOIN categorias c ON c.id=l.categoria_id WHERE l.id=?""",
            (lancamento_id,),
        ).fetchone()


def listar_lancamentos(mes=None, tipo=None):
    sql = """SELECT l.*, c.nome AS categoria_nome FROM lancamentos l
             JOIN categorias c ON c.id=l.categoria_id WHERE 1=1"""
    parametros = []
    if mes:
        sql += " AND substr(l.data, 1, 7) = ?"
        parametros.append(mes)
    if tipo in ("receita", "despesa"):
        sql += " AND l.tipo = ?"
        parametros.append(tipo)
    sql += " ORDER BY l.data DESC, l.id DESC"
    with conectar() as con:
        return con.execute(sql, parametros).fetchall()


def excluir_lancamento(lancamento_id):
    with conectar() as con:
        con.execute("DELETE FROM lancamentos WHERE id=?", (lancamento_id,))


def resumo(mes):
    with conectar() as con:
        dados = con.execute(
            """SELECT
               COALESCE(SUM(CASE WHEN tipo='receita' THEN valor_centavos ELSE 0 END),0) receitas,
               COALESCE(SUM(CASE WHEN tipo='despesa' THEN valor_centavos ELSE 0 END),0) despesas
               FROM lancamentos WHERE substr(data,1,7)=?""", (mes,)
        ).fetchone()
    receitas, despesas = dados["receitas"], dados["despesas"]
    return {"receitas": receitas, "despesas": despesas, "saldo": receitas-despesas}


def gastos_categoria(mes):
    with conectar() as con:
        return con.execute(
            """SELECT c.nome, SUM(l.valor_centavos) total FROM lancamentos l
               JOIN categorias c ON c.id=l.categoria_id
               WHERE l.tipo='despesa' AND substr(l.data,1,7)=?
               GROUP BY c.id ORDER BY total DESC""", (mes,)
        ).fetchall()


def analise_inteligente(mes):
    """Gera dicas explicáveis a partir dos lançamentos e orçamentos cadastrados."""
    dicas = []
    dados = resumo(mes)
    if dados["saldo"] < 0:
        dicas.append(("Atenção ao saldo", "As despesas superaram as receitas neste mês. Revise os gastos variáveis.", "alerta"))
    elif dados["receitas"] and dados["saldo"] > 0:
        percentual = round(dados["saldo"] * 100 / dados["receitas"])
        dicas.append(("Saldo positivo", f"Você manteve {percentual}% das receitas depois das despesas.", "ok"))
    gastos = gastos_categoria(mes)
    if gastos:
        maior = gastos[0]
        dicas.append(("Maior categoria de gasto", f"{maior['nome']} concentra {moeda(maior['total'])} em despesas.", "info"))
    with conectar() as con:
        orcamentos = con.execute(
            """SELECT c.nome, o.limite_centavos,
               COALESCE(SUM(l.valor_centavos),0) gasto
               FROM orcamentos o JOIN categorias c ON c.id=o.categoria_id
               LEFT JOIN lancamentos l ON l.categoria_id=c.id
                 AND l.tipo='despesa' AND substr(l.data,1,7)=?
               GROUP BY o.id ORDER BY c.nome""", (mes,)
        ).fetchall()
    for item in orcamentos:
        if item["gasto"] >= item["limite_centavos"]:
            dicas.append(("Orçamento ultrapassado", f"{item['nome']}: gasto de {moeda(item['gasto'])} para limite de {moeda(item['limite_centavos'])}.", "alerta"))
        elif item["gasto"] >= item["limite_centavos"] * 0.8:
            dicas.append(("Orçamento próximo do limite", f"{item['nome']}: você já utilizou pelo menos 80% do orçamento.", "aviso"))
    if not dicas:
        dicas.append(("Tudo pronto para começar", "Cadastre receitas e despesas para receber análises automáticas.", "info"))
    return dicas


def salvar_orcamento(categoria_id, limite_texto):
    limite = para_centavos(limite_texto)
    with conectar() as con:
        categoria = con.execute("SELECT tipo FROM categorias WHERE id=?", (categoria_id,)).fetchone()
        if not categoria or categoria["tipo"] != "despesa":
            raise ValueError("Escolha uma categoria de despesa.")
        con.execute(
            """INSERT INTO orcamentos (categoria_id, limite_centavos) VALUES (?, ?)
               ON CONFLICT(categoria_id) DO UPDATE SET limite_centavos=excluded.limite_centavos""",
            (categoria_id, limite),
        )


def exportar_csv(mes):
    linhas = listar_lancamentos(mes)
    arquivo = io.StringIO()
    escritor = csv.writer(arquivo, delimiter=";")
    escritor.writerow(["Data", "Descrição", "Tipo", "Categoria", "Valor", "Observação"])
    for item in linhas:
        escritor.writerow([item["data"], item["descricao"], item["tipo"], item["categoria_nome"],
                           f"{item['valor_centavos']/100:.2f}".replace(".", ","), item["observacao"]])
    return "\ufeff" + arquivo.getvalue()

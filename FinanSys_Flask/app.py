"""FinanSys 2.0 — aplicação financeira local em Flask."""
from datetime import date
from pathlib import Path
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, Response, send_file
from config import SECRET_KEY, DB_PATH
from banco import inicializar_banco, conectar
from services.financeiro import (
    moeda, listar_categorias, criar_categoria, excluir_categoria,
    salvar_lancamento, obter_lancamento, listar_lancamentos, excluir_lancamento,
    resumo, gastos_categoria, analise_inteligente, salvar_orcamento, exportar_csv,
    para_centavos,
)

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.jinja_env.filters["moeda"] = moeda

@app.context_processor
def contexto_global():
    from flask import session
    return {"ano_atual": date.today().year, "tema": session.get("tema", "escuro")}

@app.route("/")
def dashboard():
    mes = request.args.get("mes", date.today().strftime("%Y-%m"))
    dados, gastos = resumo(mes), gastos_categoria(mes)
    total_gastos = sum(item["total"] for item in gastos)
    with conectar() as con:
        metas = con.execute("SELECT * FROM metas ORDER BY id DESC LIMIT 4").fetchall()
    return render_template("dashboard.html", mes=mes, dados=dados, gastos=gastos,
                           total_gastos=total_gastos, dicas=analise_inteligente(mes), metas=metas)

@app.route("/lancamentos", methods=["GET", "POST"])
def lancamentos():
    mes = request.args.get("mes", date.today().strftime("%Y-%m"))
    if request.method == "POST":
        try:
            salvar_lancamento(request.form)
            flash("Movimentação registrada com sucesso.", "success")
            return redirect(url_for("lancamentos", mes=request.form.get("data", mes)[:7]))
        except ValueError as erro: flash(str(erro), "error")
    return render_template("lancamentos.html", mes=mes, itens=listar_lancamentos(mes),
                           categorias=listar_categorias(), editar=None, hoje=date.today().isoformat())

@app.route("/lancamentos/<int:item_id>/editar", methods=["GET", "POST"])
def editar_lancamento(item_id):
    item = obter_lancamento(item_id)
    if not item:
        flash("Movimentação não encontrada.", "error"); return redirect(url_for("lancamentos"))
    if request.method == "POST":
        try:
            salvar_lancamento(request.form, item_id); flash("Movimentação atualizada.", "success")
            return redirect(url_for("lancamentos", mes=request.form.get("data", item["data"])[:7]))
        except ValueError as erro: flash(str(erro), "error")
    return render_template("lancamentos.html", mes=item["data"][:7], itens=listar_lancamentos(item["data"][:7]),
                           categorias=listar_categorias(), editar=item, hoje=date.today().isoformat())

@app.post("/lancamentos/<int:item_id>/excluir")
def remover_lancamento(item_id):
    excluir_lancamento(item_id); flash("Movimentação removida.", "success")
    return redirect(request.referrer or url_for("lancamentos"))

@app.route("/categorias", methods=["GET", "POST"])
def categorias():
    if request.method == "POST":
        try: criar_categoria(request.form.get("nome", ""), request.form.get("tipo", "")); flash("Categoria criada.", "success")
        except ValueError as erro: flash(str(erro), "error")
        return redirect(url_for("categorias"))
    return render_template("categorias.html", categorias=listar_categorias())

@app.post("/categorias/<int:categoria_id>/excluir")
def remover_categoria(categoria_id):
    try: excluir_categoria(categoria_id); flash("Categoria removida.", "success")
    except ValueError as erro: flash(str(erro), "error")
    return redirect(url_for("categorias"))

@app.route("/orcamentos", methods=["GET", "POST"])
def orcamentos():
    if request.method == "POST":
        try: salvar_orcamento(int(request.form.get("categoria_id")), request.form.get("limite", "")); flash("Orçamento salvo.", "success")
        except (ValueError, TypeError) as erro: flash(str(erro) or "Dados inválidos.", "error")
        return redirect(url_for("orcamentos"))
    mes = request.args.get("mes", date.today().strftime("%Y-%m"))
    with conectar() as con:
        itens = con.execute("""SELECT c.id, c.nome, o.limite_centavos,
          COALESCE(SUM(l.valor_centavos),0) gasto FROM orcamentos o JOIN categorias c ON c.id=o.categoria_id
          LEFT JOIN lancamentos l ON l.categoria_id=c.id AND l.tipo='despesa' AND substr(l.data,1,7)=?
          GROUP BY o.id ORDER BY c.nome""", (mes,)).fetchall()
    return render_template("orcamentos.html", mes=mes, itens=itens, categorias=listar_categorias("despesa"))

@app.route("/metas", methods=["GET", "POST"])
def metas():
    if request.method == "POST":
        try:
            nome = request.form.get("nome", "").strip()
            alvo = para_centavos(request.form.get("alvo", ""))
            if not nome or alvo <= 0: raise ValueError("Informe um nome e um valor de meta válido.")
            with conectar() as con:
                con.execute("INSERT INTO metas (nome, alvo_centavos, guardado_centavos, prazo) VALUES (?, ?, ?, ?)",
                            (nome, alvo, 0, request.form.get("prazo") or None))
            flash("Meta criada. Agora é acompanhar o progresso!", "success")
        except (ValueError, TypeError) as erro: flash(str(erro), "error")
        return redirect(url_for("metas"))
    with conectar() as con: itens = con.execute("SELECT * FROM metas ORDER BY id DESC").fetchall()
    return render_template("metas.html", metas=itens, hoje=date.today().isoformat())

@app.post("/metas/<int:meta_id>/aporte")
def aportar_meta(meta_id):
    try:
        valor = para_centavos(request.form.get("valor", ""))
        if valor <= 0: raise ValueError("O aporte precisa ser maior que zero.")
        with conectar() as con:
            meta = con.execute("SELECT * FROM metas WHERE id=?", (meta_id,)).fetchone()
            if not meta: raise ValueError("Meta não encontrada.")
            con.execute("UPDATE metas SET guardado_centavos=guardado_centavos+? WHERE id=?", (valor, meta_id))
        flash("Aporte registrado.", "success")
    except (ValueError, TypeError) as erro: flash(str(erro), "error")
    return redirect(url_for("metas"))

@app.post("/metas/<int:meta_id>/excluir")
def excluir_meta(meta_id):
    with conectar() as con: con.execute("DELETE FROM metas WHERE id=?", (meta_id,))
    flash("Meta removida.", "success"); return redirect(url_for("metas"))

@app.route("/relatorios")
def relatorios():
    mes = request.args.get("mes", date.today().strftime("%Y-%m"))
    return render_template("relatorios.html", mes=mes, itens=listar_lancamentos(mes), dados=resumo(mes), gastos=gastos_categoria(mes))

@app.route("/exportar/<mes>")
def baixar_csv(mes):
    return Response(exportar_csv(mes), mimetype="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename=finansys-{mes}.csv"})

@app.route("/backup")
def backup():
    inicializar_banco()
    destino = DB_PATH.parent / f"finansys-backup-{date.today().isoformat()}.db"
    origem = sqlite3.connect(DB_PATH); copia = sqlite3.connect(destino)
    try: origem.backup(copia)
    finally: copia.close(); origem.close()
    return send_file(destino, as_attachment=True, download_name=destino.name)

@app.route("/configuracoes", methods=["GET", "POST"])
def configuracoes():
    if request.method == "POST":
        tema = request.form.get("tema", "escuro")
        if tema in ("escuro", "claro"):
            from flask import session
            session["tema"] = tema; flash("Preferência visual atualizada.", "success")
        return redirect(url_for("configuracoes"))
    return render_template("configuracoes.html")

with app.app_context(): inicializar_banco()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)

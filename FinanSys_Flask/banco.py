"""Conexão e inicialização do banco SQLite."""
import sqlite3
from config import DB_PATH, DATA_DIR


def conectar():
    """Abre uma conexão SQLite com acesso às colunas pelo nome."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(DB_PATH)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def inicializar_banco():
    """Cria as tabelas e categorias iniciais, se ainda não existirem."""
    with conectar() as con:
        con.executescript("""
            CREATE TABLE IF NOT EXISTS categorias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL COLLATE NOCASE UNIQUE,
                tipo TEXT NOT NULL CHECK(tipo IN ('receita', 'despesa'))
            );

            CREATE TABLE IF NOT EXISTS lancamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                descricao TEXT NOT NULL,
                valor_centavos INTEGER NOT NULL CHECK(valor_centavos > 0),
                data TEXT NOT NULL,
                tipo TEXT NOT NULL CHECK(tipo IN ('receita', 'despesa')),
                categoria_id INTEGER NOT NULL,
                observacao TEXT DEFAULT '',
                criado_em TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(categoria_id) REFERENCES categorias(id)
            );

            CREATE TABLE IF NOT EXISTS orcamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                categoria_id INTEGER NOT NULL UNIQUE,
                limite_centavos INTEGER NOT NULL CHECK(limite_centavos > 0),
                FOREIGN KEY(categoria_id) REFERENCES categorias(id)
            );

            CREATE TABLE IF NOT EXISTS metas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                alvo_centavos INTEGER NOT NULL CHECK(alvo_centavos > 0),
                guardado_centavos INTEGER NOT NULL DEFAULT 0 CHECK(guardado_centavos >= 0),
                prazo TEXT
            );
        """)
        colunas_metas = [linha[1] for linha in con.execute("PRAGMA table_info(metas)").fetchall()]
        if "prazo" not in colunas_metas:
            con.execute("ALTER TABLE metas ADD COLUMN prazo TEXT")
        quantidade = con.execute("SELECT COUNT(*) FROM categorias").fetchone()[0]
        if quantidade == 0:
            con.executemany(
                "INSERT INTO categorias (nome, tipo) VALUES (?, ?)",
                [
                    ("Salário", "receita"),
                    ("Renda extra", "receita"),
                    ("Alimentação", "despesa"),
                    ("Transporte", "despesa"),
                    ("Moradia", "despesa"),
                    ("Lazer", "despesa"),
                    ("Saúde", "despesa"),
                ],
            )

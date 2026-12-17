# FinanSys 2.0 — Black & Gold

Sistema web local de gestão financeira pessoal, desenvolvido com Python, Flask, SQLite, HTML, CSS e JavaScript.

## Funcionalidades

- Dashboard com receitas, despesas e saldo mensal.
- Gráfico de despesas por categoria e análises financeiras automáticas baseadas nos registros.
- Cadastro, edição e exclusão de movimentações.
- Gerenciamento de categorias.
- Orçamentos por categoria.
- Metas financeiras com prazo, progresso e aportes.
- Relatórios mensais e exportação CSV.
- Backup local do banco SQLite.
- Interface responsiva com identidade visual Black & Gold.

## Requisitos

- Python 3.10 ou superior.
- Conexão com a internet para carregar Manrope e Chart.js por CDN. O servidor e o banco de dados são locais.

## Instalação no Windows

1. Baixe o ZIP pelo GitHub e extraia a pasta.
2. Abra a pasta `FinanSys_Flask` no VS Code.
3. No terminal PowerShell, execute:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

4. Acesse `http://127.0.0.1:5000/` no navegador.

## Banco de dados

O banco é criado automaticamente em `data/finansys.db`. Ele contém os dados financeiros locais do usuário e **não deve ser enviado ao GitHub**. Faça backups antes de atualizar ou mover a instalação.

## Segurança e limites desta versão

Esta edição é destinada à execução local. Ainda não possui autenticação multiusuário, proteção CSRF completa ou configuração de produção. Não exponha o servidor à internet nem publique dados financeiros. A chave Flask padrão é somente para desenvolvimento; defina `FINANSYS_SECRET_KEY` em ambiente seguro antes de qualquer implantação.

As análises automáticas são regras locais, não uma IA generativa. Os relatórios disponíveis nesta versão exportam CSV.

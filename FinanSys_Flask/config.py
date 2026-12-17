"""Configurações centrais do FinanSys."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "finansys.db"
# Em uso local, a chave padrão é suficiente para desenvolvimento.
# Defina FINANSYS_SECRET_KEY no ambiente antes de qualquer implantação real.
SECRET_KEY = os.environ.get("FINANSYS_SECRET_KEY", "finansys-local-dev-key-change-before-deploy")

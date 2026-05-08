"""
config.py — carrega e valida o .env do projeto.

Todos os outros módulos importam daqui, nunca usam os.environ diretamente.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Carrega .env do root do projeto (onde fica este arquivo ou acima)
_ROOT = Path(__file__).resolve().parent
load_dotenv(_ROOT / ".env", override=False)  # não sobrescreve variáveis já exportadas


def _req(var: str) -> str:
    """Lê variável obrigatória ou levanta erro claro."""
    val = os.getenv(var, "").strip()
    if not val:
        raise EnvironmentError(
            f"\n[CPI] Variável '{var}' não definida.\n"
            f"Copie .env.example para .env e preencha os valores:\n"
            f"  cp .env.example .env\n"
        )
    return val


# ─── Provedor ────────────────────────────────────────────────────────
PROVIDER: str = os.getenv("LLM_PROVIDER", "anthropic").strip().lower()

if PROVIDER not in ("anthropic", "gemini"):
    raise EnvironmentError(
        f"LLM_PROVIDER inválido: '{PROVIDER}'. Use 'anthropic' ou 'gemini'."
    )

# ─── Credenciais — carregadas mas NÃO obrigatórias no import
# A validação acontece só quando o agente é instanciado (para não quebrar testes sem API).
if PROVIDER == "anthropic":
    API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "").strip()
    MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5").strip()
else:
    API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()


def exigir_api_key() -> None:
    """Chame isso antes de instanciar o agente. Levanta erro claro se a chave não foi definida."""
    var = "ANTHROPIC_API_KEY" if PROVIDER == "anthropic" else "GEMINI_API_KEY"
    if not API_KEY:
        raise EnvironmentError(
            f"\n[CPI] Variável '{var}' não definida.\n"
            f"Copie .env.example para .env e preencha:\n"
            f"  cp .env.example .env\n"
        )

# ─── Banco de dados ──────────────────────────────────────────────────
DB_PATH: Path = _ROOT / os.getenv("DB_PATH", "data/cpi.db")
VECTORIZER_PATH: Path = _ROOT / "data" / "vectorizer.pkl"

# ─── Agente ──────────────────────────────────────────────────────────
AGENT_MAX_ITER: int = int(os.getenv("AGENT_MAX_ITER", "6"))
AGENT_MAX_TOKENS: int = int(os.getenv("AGENT_MAX_TOKENS", "2048"))

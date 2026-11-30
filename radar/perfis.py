"""Perfis de pesos prontos (spec R10). Proposta inicial da equipe, não referência da literatura."""

DIMENSOES_ORDEM = ["Mercado", "Poder de compra", "Infraestrutura", "Ecossistema", "Risco"]

PERFIS = {
    "Equilibrado": {"Mercado": 20, "Poder de compra": 20, "Infraestrutura": 20, "Ecossistema": 20, "Risco": 20},
    "App de consumo (B2C)": {"Mercado": 35, "Poder de compra": 20, "Infraestrutura": 25, "Ecossistema": 5, "Risco": 15},
    "SaaS B2B": {"Mercado": 15, "Poder de compra": 30, "Infraestrutura": 20, "Ecossistema": 20, "Risco": 15},
}
PERFIL_PADRAO = "Equilibrado"
PERFIL_PERSONALIZADO = "Personalizado"

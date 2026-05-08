"""
Geradores de "documentos" sintéticos para alimentar a base vetorial.
Cada projeto recebe: 1 proposta comercial + 1 post-mortem.
Templates produzem texto realista a partir dos dados estruturados.
"""


def gerar_proposta(p: dict) -> str:
    """Gera texto de proposta comercial sintética."""
    techs = ", ".join(p["tecnologias"])
    equipe_str = ", ".join(f"{q} {papel.replace('_', ' ')}" for papel, q in p["equipe"])
    valor = f"R$ {p['valor_total_brl']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    horas = p.get("horas_estimadas", "a definir")

    return f"""
PROPOSTA COMERCIAL — {p['codigo']}
Cliente: {p['cliente']}
Projeto: {p['nome']}

1. CONTEXTO E OBJETIVO

O CITi apresenta a {p['cliente']} esta proposta para o desenvolvimento do projeto
{p['nome']}, no setor de {p['setor']}.

{p['resumo_escopo']}

2. ESCOPO TÉCNICO

Para a execução deste projeto, propomos o uso da seguinte stack tecnológica:
{techs}.

A escolha dessas tecnologias se baseia em projetos similares já entregues pelo CITi
no mesmo setor, garantindo previsibilidade técnica e tempo de entrega adequado.

3. EQUIPE ALOCADA

A equipe dedicada ao projeto será composta por: {equipe_str}.
Todos os profissionais são membros ativos do CITi com experiência prévia em
projetos do setor de {p['setor']}.

4. CRONOGRAMA E ESTIMATIVA

Início previsto: {p['data_inicio']}
Estimativa de esforço: {horas} horas
Modalidade contratual: {p['tipo_contrato']}

5. INVESTIMENTO

Valor total do projeto: {valor}.

O pagamento será realizado em parcelas vinculadas a entregas (milestones),
conforme cronograma detalhado em contrato.

6. ENTREGÁVEIS

- Código-fonte versionado em repositório do cliente
- Documentação técnica de APIs e fluxos críticos
- Treinamento da equipe do cliente para uso do painel administrativo
- Garantia de 60 dias após entrega para correção de bugs

Atenciosamente,
Diretoria Comercial CITi
""".strip()


def gerar_postmortem(p: dict) -> str:
    """Gera texto de post-mortem com base nas lições aprendidas."""
    horas_real = p.get("horas_reais") or "(em andamento)"
    horas_est = p.get("horas_estimadas") or "(não estimado)"

    if p["status"] == "em_andamento":
        return f"""
ACOMPANHAMENTO DE PROJETO — {p['codigo']}
Projeto: {p['nome']} ({p['cliente']})
Status: em andamento

Este projeto está em fase de execução. Ainda não há post-mortem consolidado.

Resumo do escopo: {p['resumo_escopo']}

Stack: {", ".join(p['tecnologias'])}.
""".strip()

    licoes_text = ""
    if p["licoes"]:
        licoes_text = "\n\nLIÇÕES APRENDIDAS\n\n"
        for cat, desc, impacto in p["licoes"]:
            licoes_text += f"[{cat.upper()} — impacto {impacto}]\n{desc}\n\n"
    else:
        licoes_text = "\n\nNão foram registradas lições aprendidas relevantes neste projeto.\n"

    delta_horas = ""
    if p.get("horas_reais") and p.get("horas_estimadas"):
        delta = p["horas_reais"] - p["horas_estimadas"]
        pct = (delta / p["horas_estimadas"]) * 100
        if delta > 0:
            delta_horas = f"\nO projeto consumiu {delta}h a mais que o estimado ({pct:+.1f}%)."
        elif delta < 0:
            delta_horas = f"\nO projeto consumiu {abs(delta)}h a menos que o estimado ({pct:+.1f}%)."
        else:
            delta_horas = "\nO projeto fechou exatamente dentro do estimado."

    status_label = {
        "concluido": "Concluído",
        "cancelado": "Cancelado durante execução",
        "pausado": "Pausado por acordo",
    }.get(p["status"], p["status"])

    return f"""
POST-MORTEM — {p['codigo']}
Projeto: {p['nome']} ({p['cliente']})
Setor: {p['setor']}
Status final: {status_label}

RESUMO DE EXECUÇÃO

Período: {p['data_inicio']} a {p.get('data_fim') or '—'}
Horas estimadas: {horas_est} | Horas reais: {horas_real}{delta_horas}

ESCOPO ENTREGUE

{p['resumo_escopo']}

STACK UTILIZADA

{", ".join(p['tecnologias'])}.{licoes_text}
RECOMENDAÇÕES PARA PROJETOS FUTUROS

Este post-mortem deve ser consultado antes do início de qualquer projeto similar
no setor de {p['setor']} ou que utilize a mesma stack tecnológica.
""".strip()

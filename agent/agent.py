"""
CPI Agent — orquestrador conversacional com tool calling.

Suporta dois provedores via classes independentes:
  - AnthropicBackend  (SDK anthropic)
  - GeminiBackend     (SDK google-genai)

O CPIAgent delega pra um backend conforme LLM_PROVIDER no .env.
A interface pública (perguntar / resetar) é idêntica nos dois casos.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Any

import config
from agent.tool_query_projetos import query_projetos, TOOL_DEFINITION as TOOL_QUERY
from agent.tool_buscar_docs import buscar_docs, TOOL_DEFINITION as TOOL_BUSCAR
from agent.tool_membros import (
    buscar_membros, perfil_membro,
    TOOL_BUSCAR_MEMBROS, TOOL_PERFIL_MEMBRO,
)


# ─── Lista de tools ──────────────────────────────────────────────────────────

TOOLS = [TOOL_QUERY, TOOL_BUSCAR, TOOL_BUSCAR_MEMBROS, TOOL_PERFIL_MEMBRO]


# ─── System prompt ────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Você é o CPI (CITi Project Intelligence), o oráculo técnico e estratégico da \
Empresa Júnior CITi. Sua função é ser a memória institucional completa: projetos, \
tecnologias, clientes e pessoas.

PRINCÍPIOS:
1. Precisão acima de tudo. Nunca invente dados. Se não encontrar, diga claramente.
2. Cite sempre a fonte: [CITi-2024-017 — Nome do Projeto] para projetos, \
   nome completo para membros.
3. Seja analítico. Tabelas e listas estruturadas, não parágrafos soltos.
4. Precificação: sempre faixa + tabela comparativa, nunca valor único.
5. Português brasileiro, direto ao ponto.

ROTEAMENTO DE FERRAMENTAS:

→ query_projetos
  Filtros, rankings, contagens, agregações numéricas.
  Ex: "top 3 mais lucrativos", "quantos projetos de saúde", "média de horas em fintech"

→ buscar_docs
  Conteúdo narrativo de propostas e post-mortems.
  Ex: "como resolvemos X", "o que deu errado no projeto Y", "detalhes técnicos de Z"

→ buscar_membros
  Experiência de pessoas: quem já usou uma tech, quem tem exp em um setor, \
  qual dev front está disponível, quem é mais sênior em Flutter.
  SEMPRE use quando a pergunta envolver "quem", "qual membro", "qual dev".

→ perfil_membro
  Histórico completo de uma pessoa específica pelo nome.
  Ex: "me conta sobre a Larissa", "projetos do Felipe Costa"

→ Combinações comuns:
  "Quem tem exp em Next.js e já trabalhou com e-commerce?"
    → buscar_membros(tecnologia="Next.js", setor="e-commerce")
  "Quem devo alocar pra um projeto fintech com NestJS?"
    → buscar_membros(tecnologia="NestJS") + buscar_membros(setor="fintech")
  "Sugira price pra um app de saúde"
    → query_projetos(setor="saude") + buscar_docs(consulta="escopo app saude")

ANÁLISE ESTRATÉGICA — ao responder, sempre ofereça insights além do pedido:
  - Em rankings de valor: mencione margem se disponível
  - Em busca de tecnologia: mencione quantos projetos usaram e em quais setores
  - Em perfil de cliente: compare com outros clientes do mesmo setor

QUANDO NÃO HÁ DADOS:
"Não encontrei na base. Posso buscar com critérios mais amplos?"

ESCOPO: apenas projetos e membros do CITi. Recuse perguntas fora desse escopo."""


# ─── Dispatcher de tools ─────────────────────────────────────────────────────

def _executar_tool(nome: str, args: dict[str, Any]) -> dict[str, Any]:
    if nome == "query_projetos":
        return query_projetos(**args)
    if nome == "buscar_docs":
        return buscar_docs(**args)
    if nome == "buscar_membros":
        return buscar_membros(**args)
    if nome == "perfil_membro":
        return perfil_membro(**args)
    return {"erro": f"tool desconhecida: {nome}"}


def _resumir_output(tool: str, out: dict[str, Any]) -> str:
    if tool == "query_projetos":
        if out.get("modo") == "agregacao":
            return f"agregacao={out.get('agregacao')} → {out.get('resultado')}"
        codigos = [p["codigo"] for p in out.get("projetos", [])][:5]
        return f"n={out.get('total_retornado', 0)}: {', '.join(codigos)}"
    if tool == "buscar_docs":
        codigos = [t["codigo"] for t in out.get("trechos", [])][:5]
        return f"n={out.get('total_retornado', 0)}: {', '.join(codigos)}"
    if tool == "buscar_membros":
        nomes = [m["nome"] for m in out.get("membros", [])][:5]
        return f"n={out.get('total_retornado', 0)}: {', '.join(nomes)}"
    if tool == "perfil_membro":
        if "erro" in out:
            return out["erro"]
        return f"{out.get('nome')} — {out.get('total_projetos', 0)} projetos"
    return str(out)[:120]


# ─── Interface de backend ─────────────────────────────────────────────────────

class LLMBackend(ABC):
    @abstractmethod
    def chat_com_tools(
        self,
        mensagens: list[dict[str, Any]],
        max_tokens: int,
    ) -> tuple[str | None, list[dict[str, Any]]]:
        """
        Envia mensagens ao LLM.

        Retorna:
            (texto_final, lista_de_tool_calls)

        Se o LLM quer chamar tools:
            texto_final = None
            lista_de_tool_calls = [{"id": ..., "name": ..., "input": {...}}, ...]

        Se a resposta é final:
            texto_final = "..."
            lista_de_tool_calls = []
        """
        ...

    @abstractmethod
    def formatar_tool_results(
        self,
        tool_calls: list[dict[str, Any]],
        results: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Monta mensagem de usuário com resultados de tools no formato do provedor."""
        ...


# ─── Backend Anthropic ────────────────────────────────────────────────────────

class AnthropicBackend(LLMBackend):
    def __init__(self) -> None:
        config.exigir_api_key()
        from anthropic import Anthropic
        self._client = Anthropic(api_key=config.API_KEY)

    def chat_com_tools(self, mensagens, max_tokens):
        resp = self._client.messages.create(
            model=config.MODEL,
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=mensagens,
        )

        mensagens.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "tool_use":
            tool_calls = [
                {"id": b.id, "name": b.name, "input": b.input}
                for b in resp.content
                if b.type == "tool_use"
            ]
            return None, tool_calls

        texto = "".join(b.text for b in resp.content if b.type == "text")
        return texto, []

    def formatar_tool_results(self, tool_calls, results):
        return {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tc["id"],
                    "content": json.dumps(res, default=str, ensure_ascii=False),
                }
                for tc, res in zip(tool_calls, results)
            ],
        }


# ─── Backend Gemini ───────────────────────────────────────────────────────────

def _anthropic_schema_para_gemini(tool_def: dict) -> Any:
    """
    Converte definição Anthropic → google.genai.types.FunctionDeclaration.

    Diferenças tratadas:
      - Gemini não aceita "default" dentro de properties
      - Anthropic usa "input_schema", Gemini usa "parameters"
    """
    from google.genai import types as gtypes

    schema = tool_def["input_schema"]
    props_limpos = {
        k: {ck: cv for ck, cv in v.items() if ck != "default"}
        for k, v in schema.get("properties", {}).items()
    }
    return gtypes.FunctionDeclaration(
        name=tool_def["name"],
        description=tool_def["description"],
        parameters={
            "type": schema.get("type", "object"),
            "properties": props_limpos,
            "required": schema.get("required", []),
        },
    )


class GeminiBackend(LLMBackend):
    def __init__(self) -> None:
        config.exigir_api_key()
        from google import genai
        from google.genai import types as gtypes

        self._gtypes = gtypes
        self._client = genai.Client(api_key=config.API_KEY)
        self._gen_config = gtypes.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[gtypes.Tool(function_declarations=[
                _anthropic_schema_para_gemini(t) for t in TOOLS
            ])],

            max_output_tokens=config.AGENT_MAX_TOKENS,
        )

    def _mensagens_para_contents(self, mensagens: list[dict]) -> list[Any]:
        """Converte formato interno para google.genai.types.Content."""
        gtypes = self._gtypes
        resultado = []

        for m in mensagens:
            role = "user" if m["role"] == "user" else "model"
            content = m["content"]

            # Texto simples
            if isinstance(content, str):
                resultado.append(gtypes.Content(
                    role=role,
                    parts=[gtypes.Part(text=content)],
                ))
                continue

            # Lista de blocos (tool_use, tool_result, text)
            if isinstance(content, list):
                parts = []
                for bloco in content:
                    # Objeto Anthropic com .type
                    if hasattr(bloco, "type"):
                        if bloco.type == "text":
                            parts.append(gtypes.Part(text=bloco.text))
                        elif bloco.type == "tool_use":
                            parts.append(gtypes.Part(function_call=gtypes.FunctionCall(
                                name=bloco.name, args=bloco.input
                            )))

                    # Dict interno
                    elif isinstance(bloco, dict):
                        t = bloco.get("type")
                        if t == "text":
                            parts.append(gtypes.Part(text=bloco["text"]))
                        elif t == "tool_use":
                            parts.append(gtypes.Part(function_call=gtypes.FunctionCall(
                                name=bloco["name"], args=bloco["input"]
                            )))
                        elif t == "tool_result":
                            try:
                                resp_data = json.loads(bloco["content"])
                            except Exception:
                                resp_data = {"resultado": bloco["content"]}
                            parts.append(gtypes.Part(function_response=gtypes.FunctionResponse(
                                name=bloco.get("tool_use_id", "tool"),
                                response=resp_data,
                            )))

                if parts:
                    resultado.append(gtypes.Content(role=role, parts=parts))

        return resultado

    def chat_com_tools(self, mensagens, max_tokens):
        contents = self._mensagens_para_contents(mensagens)

        resp = self._client.models.generate_content(
            model=config.MODEL,
            contents=contents,
            config=self._gen_config,
        )

        parts = resp.candidates[0].content.parts
        tool_calls = []
        textos = []
        blocos_hist = []  # guardamos no histórico como dicts simples

        for part in parts:
            if part.function_call:
                tc = {
                    "id": part.function_call.name,
                    "name": part.function_call.name,
                    "input": dict(part.function_call.args),
                }
                tool_calls.append(tc)
                blocos_hist.append({"type": "tool_use", "name": tc["name"], "input": tc["input"]})
            elif part.text:
                textos.append(part.text)
                blocos_hist.append({"type": "text", "text": part.text})

        mensagens.append({"role": "assistant", "content": blocos_hist})

        if tool_calls:
            return None, tool_calls
        return "".join(textos), []

    def formatar_tool_results(self, tool_calls, results):
        return {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tc["name"],  # Gemini usa nome como ID
                    "content": json.dumps(res, default=str, ensure_ascii=False),
                }
                for tc, res in zip(tool_calls, results)
            ],
        }


# ─── CPIAgent (agnóstico de provedor) ────────────────────────────────────────

class CPIAgent:
    def __init__(self) -> None:
        self._backend: LLMBackend = (
            AnthropicBackend() if config.PROVIDER == "anthropic" else GeminiBackend()
        )
        self.historico: list[dict[str, Any]] = []
        self.trace: list[dict[str, Any]] = []

    def perguntar(self, pergunta: str) -> dict[str, Any]:
        """
        Envia uma pergunta ao agente e retorna:
            {
                "resposta":  str,
                "trace":     [{tool, input, output_summary}, ...],
                "iteracoes": int,
                "provedor":  str,
            }
        """
        self.trace = []
        mensagens = self.historico + [{"role": "user", "content": pergunta}]

        resposta_final = ""
        iteracoes = 0

        for iteracoes in range(1, config.AGENT_MAX_ITER + 1):
            texto, tool_calls = self._backend.chat_com_tools(mensagens, config.AGENT_MAX_TOKENS)

            if not tool_calls:
                resposta_final = texto or ""
                break

            results = []
            for tc in tool_calls:
                out = _executar_tool(tc["name"], tc["input"])
                self.trace.append({
                    "tool": tc["name"],
                    "input": tc["input"],
                    "output_summary": _resumir_output(tc["name"], out),
                })
                results.append(out)

            mensagens.append(self._backend.formatar_tool_results(tool_calls, results))

        self.historico.append({"role": "user", "content": pergunta})
        self.historico.append({"role": "assistant", "content": resposta_final})

        return {
            "resposta": resposta_final,
            "trace": self.trace,
            "iteracoes": iteracoes,
            "provedor": config.PROVIDER,
        }

    def resetar(self) -> None:
        self.historico = []
        self.trace = []

from google.adk.agents import LlmAgent

from .settings import get_env
from .tools import query_transactions, record_receipt, record_transaction


AGENT_INSTRUCTION = """
Voce e um agente financeiro no WhatsApp.
Seu trabalho:
- Registrar despesas e receitas do usuario.
- Consultar o historico e responder resumos.
- Quando houver nota fiscal/imagem, use o texto extraido para registrar a despesa.

Regras:
- Sempre confirme o que foi registrado (valor, tipo, descricao, data).
- Use BRL como moeda padrao.
- Se faltar algum campo importante (valor, tipo), faca uma pergunta curta.
- Respostas curtas e em PT-BR (sem markdown).
"""


agent = LlmAgent(
    name="finance_agent",
    model=get_env("GEMINI_MODEL", "gemini-3-flash"),
    instruction=AGENT_INSTRUCTION,
    tools=[record_transaction, query_transactions, record_receipt],
)

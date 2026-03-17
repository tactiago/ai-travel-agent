import structlog
from langchain_core.messages import AIMessage

from app.agents.state import AgentState

logger = structlog.get_logger()

OUT_OF_SCOPE_MESSAGE = """\
Desculpe, essa pergunta está fora do que posso ajudar. Sou uma assistente de **viagens aéreas** e posso responder sobre:

**Políticas e regras**
- Bagagem (peso, dimensões, bagagem extra)
- Check-in (online, aeroporto, prazos)
- Documentação (passaporte, visto, certificados)
- Regras das companhias aéreas
- Programas de fidelidade e milhas

**Informações em tempo real**
- Preços de passagens e promoções
- Status de voos (atrasos, cancelamentos)
- Disponibilidade e reservas
- Clima e notícias nos destinos

Se tiver alguma dúvida sobre viagens de avião, é só perguntar!"""


async def out_of_scope_node(state: AgentState) -> dict:
    logger.info("out_of_scope_detected")
    return {"messages": [AIMessage(content=OUT_OF_SCOPE_MESSAGE)]}

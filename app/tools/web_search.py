from langchain_community.tools.tavily_search import TavilySearchResults

from app.config import settings


def get_tavily_tool() -> TavilySearchResults:
    return TavilySearchResults(
        max_results=5,
        tavily_api_key=settings.tavily_api_key,
    )

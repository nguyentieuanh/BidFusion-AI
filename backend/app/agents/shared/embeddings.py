from langchain_openai import OpenAIEmbeddings

from app.config import settings


def get_embeddings() -> OpenAIEmbeddings:
    """Placeholder using OpenAI embeddings API.

    Will be replaced with multilingual-e5-large served locally.
    """
    return OpenAIEmbeddings(
        model="multilingual-e5-large",
        openai_api_key=settings.VNPT_API_KEY,
        openai_api_base=settings.VNPT_API_BASE_URL,
    )

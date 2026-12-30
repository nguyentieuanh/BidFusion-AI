from enum import Enum

from langchain_openai import ChatOpenAI

from app.config import settings


class VNPTModel(str, Enum):
    V_FLASH = "v-flash"
    V_SWIFT = "v-swift"
    V_PRO = "v-pro"


def get_llm(model: VNPTModel = VNPTModel.V_FLASH, temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        model=model.value,
        temperature=temperature,
        openai_api_key=settings.VNPT_API_KEY,
        openai_api_base=settings.VNPT_API_BASE_URL,
    )

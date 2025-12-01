"""LLM Helper - Supports multiple AI providers (OpenAI, Groq, Azure OpenAI)."""
from typing import Optional
from ..config import settings


def get_llm(temperature: float = 0.3):
    """
    Get the appropriate LLM based on configuration.
    Supports: OpenAI, Groq (free!), Azure OpenAI (with Vision)
    """
    provider = settings.AI_PROVIDER.lower()
    
    # Try Azure OpenAI first (supports Vision!)
    if provider == "azure" and settings.AZURE_OPENAI_API_KEY:
        try:
            from langchain_openai import AzureChatOpenAI
            return AzureChatOpenAI(
                azure_deployment=settings.AZURE_OPENAI_DEPLOYMENT,
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                temperature=temperature
            )
        except ImportError:
            print("langchain-openai not installed. Run: pip install langchain-openai")
        except Exception as e:
            print(f"Azure OpenAI initialization error: {e}")
    
    # Try Groq (free!)
    if provider == "groq" and settings.GROQ_API_KEY:
        try:
            from langchain_groq import ChatGroq
            return ChatGroq(
                model=settings.GROQ_MODEL,
                temperature=temperature,
                api_key=settings.GROQ_API_KEY
            )
        except ImportError:
            print("langchain-groq not installed. Run: pip install langchain-groq")
        except Exception as e:
            print(f"Groq initialization error: {e}")
    
    # Try OpenAI
    if provider == "openai" or settings.OPENAI_API_KEY:
        if settings.OPENAI_API_KEY:
            try:
                from langchain_openai import ChatOpenAI
                return ChatOpenAI(
                    model=settings.OPENAI_MODEL,
                    temperature=temperature,
                    api_key=settings.OPENAI_API_KEY
                )
            except Exception as e:
                print(f"OpenAI initialization error: {e}")
    
    # Fallback: Try any available provider
    if settings.AZURE_OPENAI_API_KEY:
        try:
            from langchain_openai import AzureChatOpenAI
            return AzureChatOpenAI(
                azure_deployment=settings.AZURE_OPENAI_DEPLOYMENT,
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                temperature=temperature
            )
        except:
            pass
    
    if settings.GROQ_API_KEY:
        try:
            from langchain_groq import ChatGroq
            return ChatGroq(
                model=settings.GROQ_MODEL,
                temperature=temperature,
                api_key=settings.GROQ_API_KEY
            )
        except:
            pass
    
    # No API key configured
    print("⚠️ No AI provider configured. Set AZURE_OPENAI_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY in .env")
    return None


def get_vision_llm():
    """
    Get LLM with Vision capabilities (Azure OpenAI GPT-4V).
    Falls back to regular LLM if vision not available.
    """
    # Azure OpenAI with Vision
    if settings.AZURE_OPENAI_API_KEY:
        try:
            from langchain_openai import AzureChatOpenAI
            return AzureChatOpenAI(
                azure_deployment=settings.AZURE_OPENAI_DEPLOYMENT,
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                api_version=settings.AZURE_OPENAI_API_VERSION,
                temperature=0
            )
        except Exception as e:
            print(f"Azure Vision LLM error: {e}")
    
    # OpenAI GPT-4 Vision
    if settings.OPENAI_API_KEY:
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model="gpt-4-vision-preview",
                temperature=0,
                api_key=settings.OPENAI_API_KEY
            )
        except Exception as e:
            print(f"OpenAI Vision LLM error: {e}")
    
    # Fallback to regular LLM
    return get_llm(temperature=0)


def is_ai_available() -> bool:
    """Check if any AI provider is configured."""
    return bool(
        settings.AZURE_OPENAI_API_KEY or 
        settings.GROQ_API_KEY or 
        settings.OPENAI_API_KEY
    )


def is_vision_available() -> bool:
    """Check if Vision AI is available."""
    return bool(settings.AZURE_OPENAI_API_KEY or settings.OPENAI_API_KEY)

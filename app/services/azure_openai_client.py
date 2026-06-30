from groq import Groq
from tenacity import retry, stop_after_attempt, wait_exponential
import logging
from app.config import settings

logger = logging.getLogger(__name__)

class GroqClient:
    def __init__(self):
        self.client = Groq(api_key=settings.groq_api_key)
        self.model = settings.groq_model

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def chat_completion(self, messages: list, temperature: float = None, max_tokens: int = None):
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or settings.temperature,
                max_tokens=max_tokens or settings.max_tokens,
            )
            content = response.choices[0].message.content

            if not content:
                logger.warning(f"Empty content returned from {self.model}.")

            return content
        except Exception as e:
            logger.error(f"Groq API error: {str(e)}", exc_info=True)
            raise


# Kept as `azure_client` for backward compatibility with existing imports
azure_client = GroqClient()

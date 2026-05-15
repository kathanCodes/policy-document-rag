"""
llm_handler.py — Groq LLM Integration (FREE & FAST)
=======================================================
WHAT THIS FILE DOES:
  Sends the retrieved context + user question to Groq (Llama 3) and
  returns a grounded, precise answer.
"""

import logging
from typing import Optional
from groq import Groq

from config import (
    GROQ_API_KEY,
    GROQ_MODEL,
    LLM_TEMPERATURE,
    LLM_MAX_OUTPUT_TOKENS,
    RAG_PROMPT_TEMPLATE,
)

logger = logging.getLogger(__name__)

class LLMHandler:
    """
    Wraps Groq to generate answers from retrieved context.
    """

    def __init__(
        self,
        api_key: str = GROQ_API_KEY,
        model_name: str = GROQ_MODEL,
    ):
        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is not set!\n"
                "1. Get a free key at: https://console.groq.com/keys\n"
                "2. Add it to your .env file: GROQ_API_KEY=your_key_here\n"
                "3. Restart the script"
            )

        self.client = Groq(api_key=api_key)
        self.model_name = model_name
        
        logger.info(f"Groq LLM initialized: {model_name}")

    def generate_answer(
        self,
        question: str,
        context: str,
        prompt_template: str = RAG_PROMPT_TEMPLATE,
    ) -> str:
        
        if not context.strip():
            return (
                "I could not find relevant information in the provided document "
                "to answer your question. Please try rephrasing or check that "
                "the document covers this topic."
            )

        prompt = prompt_template.format(context=context, question=question)

        logger.info(
            f"Sending prompt to {self.model_name} "
            f"(context={len(context)} chars, question={len(question)} chars)"
        )

        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model=self.model_name,
                temperature=LLM_TEMPERATURE,
                max_tokens=LLM_MAX_OUTPUT_TOKENS,
            )

            answer = chat_completion.choices[0].message.content.strip()
            logger.info(f"Answer generated ({len(answer)} chars)")
            return answer

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Groq API error: {error_msg}")
            
            if "authentication" in error_msg.lower():
                return "❌ Invalid API key. Please check your GROQ_API_KEY in .env"
            elif "rate limit" in error_msg.lower() or "429" in error_msg:
                return "⚠️ Rate limit reached. Wait a moment and try again."
            else:
                return f"❌ LLM error: {error_msg}"

    def test_connection(self) -> bool:
        try:
            response = self.client.chat.completions.create(
                messages=[{"role": "user", "content": "Say 'OK'"}],
                model=self.model_name,
                max_tokens=10
            )
            return bool(response.choices[0].message.content)
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
"""
llm_handler.py — Google Gemini LLM Integration (FREE)
=======================================================
WHAT THIS FILE DOES:
  Sends the retrieved context + user question to Google Gemini and
  returns a grounded, precise answer.

WHY GEMINI?
  - FREE tier: 15 req/min, 1500 req/day — more than enough
  - No credit card required to start
  - Gemini 1.5 Flash is fast and handles long contexts well
  - Simple REST API, official Python SDK

HOW TO GET YOUR FREE API KEY:
  1. Visit: https://aistudio.google.com/app/apikey
  2. Sign in with Google
  3. Click "Create API Key"
  4. Copy the key → paste in .env as GOOGLE_API_KEY=...

FREE TIER LIMITS (as of 2024):
  - gemini-1.5-flash: 15 RPM, 1500 RPD, 1M tokens/day  ← USE THIS
  - gemini-1.5-pro:   2 RPM, 50 RPD                    ← slower, higher quality

WHAT IS "GROUNDING"?
  Without RAG, the LLM answers from training memory → may hallucinate.
  With RAG, we paste the relevant document text into the prompt so the
  LLM can answer from the actual policy text, not memory.
"""

import logging
from typing import Optional

import google.generativeai as genai

from config import (
    GOOGLE_API_KEY,
    GEMINI_MODEL,
    LLM_TEMPERATURE,
    LLM_MAX_OUTPUT_TOKENS,
    RAG_PROMPT_TEMPLATE,
)

logger = logging.getLogger(__name__)


class LLMHandler:
    """
    Wraps Google Gemini to generate answers from retrieved context.
    """

    def __init__(
        self,
        api_key: str = GOOGLE_API_KEY,
        model_name: str = GEMINI_MODEL,
    ):
        """
        Initialize the Gemini client.

        Args:
            api_key:    Your Google AI Studio API key
            model_name: Which Gemini model to use (default: gemini-1.5-flash)
        """
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY is not set!\n"
                "1. Get a free key at: https://aistudio.google.com/app/apikey\n"
                "2. Add it to your .env file: GOOGLE_API_KEY=your_key_here\n"
                "3. Restart the script"
            )

        genai.configure(api_key=api_key)

        # Generation configuration — controls output style
        self.generation_config = genai.GenerationConfig(
            temperature=LLM_TEMPERATURE,          # Low = more deterministic
            max_output_tokens=LLM_MAX_OUTPUT_TOKENS,
            top_p=0.95,                           # Nucleus sampling: consider top 95% prob mass
        )

        # Safety settings — set to minimal filtering for policy documents
        # (policy text sometimes mentions sensitive topics like fraud, exclusions)
        self.safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
        ]

        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=self.generation_config,
            safety_settings=self.safety_settings,
        )

        self.model_name = model_name
        logger.info(f"Gemini LLM initialized: {model_name}")

    def generate_answer(
        self,
        question: str,
        context: str,
        prompt_template: str = RAG_PROMPT_TEMPLATE,
    ) -> str:
        """
        Generate an answer to `question` grounded in `context`.

        Args:
            question:        The user's natural-language question
            context:         Retrieved document chunks (formatted string)
            prompt_template: Jinja-style template with {context} and {question}

        Returns:
            The LLM's answer as a string
        """
        if not context.strip():
            return (
                "I could not find relevant information in the provided document "
                "to answer your question. Please try rephrasing or check that "
                "the document covers this topic."
            )

        # Build the full prompt by filling in the template
        prompt = prompt_template.format(context=context, question=question)

        logger.info(
            f"Sending prompt to {self.model_name} "
            f"(context={len(context)} chars, question={len(question)} chars)"
        )

        try:
            response = self.model.generate_content(prompt)

            # Extract text from response
            if response.parts:
                answer = response.text.strip()
            else:
                # Safety filter may have blocked the response
                answer = (
                    "The model could not generate a response. "
                    "This may be due to content safety filters. "
                    "Try rephrasing your question."
                )

            logger.info(f"Answer generated ({len(answer)} chars)")
            return answer

        except Exception as e:
            error_msg = str(e)
            logger.error(f"Gemini API error: {error_msg}")

            # Give the user a helpful error message
            if "API_KEY" in error_msg or "api_key" in error_msg:
                return (
                    "❌ Invalid API key. Please check your GOOGLE_API_KEY in .env\n"
                    "Get a free key at: https://aistudio.google.com/app/apikey"
                )
            elif "quota" in error_msg.lower() or "429" in error_msg:
                return (
                    "⚠️ Rate limit reached. The free tier allows 15 requests/minute.\n"
                    "Wait a moment and try again."
                )
            else:
                return f"❌ LLM error: {error_msg}"

    def test_connection(self) -> bool:
        """
        Quick sanity check — send a tiny prompt to verify the API key works.
        Returns True if successful, False otherwise.
        """
        try:
            response = self.model.generate_content("Say 'OK' in one word.")
            return bool(response.text)
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False

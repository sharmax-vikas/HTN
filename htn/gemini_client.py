from __future__ import annotations

import os
from typing import Optional

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential


class GeminiClient:
    def __init__(self, model_name: str = "gemini-1.5-flash", temperature: float = 0.4) -> None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set. Add it to your .env or environment.")
        genai.configure(api_key=api_key)
        self.model_name = model_name
        self.temperature = temperature
        self._model = genai.GenerativeModel(model_name)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def generate(self, prompt: str, stream: bool = False) -> str:
        try:
            if stream:
                chunks = self._model.generate_content(
                    prompt,
                    generation_config={"temperature": self.temperature},
                    stream=True,
                )
                out = []
                for ch in chunks:
                    out.append(getattr(ch, "text", ""))
                return "".join(out)
            else:
                resp = self._model.generate_content(
                    prompt,
                    generation_config={"temperature": self.temperature},
                )
                return resp.text or ""
        except Exception as e:
            # Fallback if model not available or unsupported parameters
            msg = str(e)
            if "InvalidArgument" in msg and self.model_name.startswith("gemini-2.5-flash"):
                # Downgrade to a widely available model
                fallback = "gemini-1.5-flash"
                self.model_name = fallback
                self._model = genai.GenerativeModel(fallback)
                if stream:
                    chunks = self._model.generate_content(
                        prompt,
                        generation_config={"temperature": self.temperature},
                        stream=True,
                    )
                    out = []
                    for ch in chunks:
                        out.append(getattr(ch, "text", ""))
                    return "".join(out)
                else:
                    resp = self._model.generate_content(
                        prompt,
                        generation_config={"temperature": self.temperature},
                    )
                    return resp.text or ""
            raise

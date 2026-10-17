"""Qwen/LM Studio client for AI-powered arbitrage analysis.

Uses LM Studio's OpenAI-compatible API (no separate pip package required).
Set LM_STUDIO_BASE_URL and LM_STUDIO_MODEL in .env to enable.
"""

import json
import logging
import os
from typing import Any, Dict, Optional

import requests

_logger = logging.getLogger(__name__)


class QwenClient:
    """Client for Qwen model via LM Studio's OpenAI-compatible API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 30,
    ):
        self.base_url = (base_url or os.getenv("LM_STUDIO_BASE_URL") or "http://localhost:1234/v1").rstrip("/")
        self.model = model or os.getenv("LM_STUDIO_MODEL", "qwen2.5-14b")
        self.timeout = timeout

    def _is_available(self) -> bool:
        """Check if LM Studio API is reachable."""
        try:
            r = requests.get(f"{self.base_url}/models", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def analyze_arbitrage_opportunity(
        self,
        opportunity: Dict[str, Any],
        market_context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Ask the model to analyze an arbitrage opportunity.

        Returns a dict with: recommendation, confidence, risk_level, reasoning, suggested_position_size_percent.
        Falls back to a rule-based analysis if LM Studio is unavailable.
        """
        if not self._is_available():
            return self._fallback_analysis(opportunity)

        prompt = self._build_prompt(opportunity, market_context)
        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 500,
                    "temperature": 0.3,
                },
                timeout=self.timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            return self._parse_response(content, opportunity)
        except Exception as e:
            _logger.warning("LM Studio request failed: %s", e)
            return self._fallback_analysis(opportunity)

    def _build_prompt(
        self,
        opportunity: Dict[str, Any],
        market_context: Optional[Dict[str, Any]],
    ) -> str:
        opp_str = json.dumps(opportunity, indent=2)
        ctx_str = json.dumps(market_context or {}, indent=2)
        return f"""Analyze this arbitrage opportunity. Respond with a JSON object only, no markdown:
{{
  "recommendation": "EXECUTE" | "MONITOR" | "SKIP",
  "confidence": 0.0 to 1.0,
  "risk_level": "LOW" | "MEDIUM" | "HIGH",
  "reasoning": "brief explanation",
  "suggested_position_size_percent": 10-100
}}

Opportunity:
{opp_str}

Market context:
{ctx_str}
"""

    def _parse_response(self, content: str, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """Parse model response into structured analysis."""
        try:
            # Strip markdown code blocks if present
            text = content.strip()
            if text.startswith("```"):
                lines = text.split("\n")
                text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
            parsed = json.loads(text)
            return {
                "recommendation": parsed.get("recommendation", "MONITOR"),
                "confidence": float(parsed.get("confidence", 0.5)),
                "risk_level": parsed.get("risk_level", "MEDIUM"),
                "reasoning": parsed.get("reasoning", ""),
                "suggested_position_size_percent": int(parsed.get("suggested_position_size_percent", 50)),
            }
        except (json.JSONDecodeError, ValueError):
            return self._fallback_analysis(opportunity)

    def _fallback_analysis(self, opportunity: Dict[str, Any]) -> Dict[str, Any]:
        """Rule-based analysis when AI is unavailable."""
        net = opportunity.get("net_profit_percent", 0)
        if net >= 1.0:
            rec, conf, risk = "EXECUTE", 0.7, "LOW"
        elif net >= 0.5:
            rec, conf, risk = "MONITOR", 0.5, "MEDIUM"
        else:
            rec, conf, risk = "SKIP", 0.3, "HIGH"
        return {
            "recommendation": rec,
            "confidence": conf,
            "risk_level": risk,
            "reasoning": "Rule-based (AI unavailable)",
            "suggested_position_size_percent": 50,
        }

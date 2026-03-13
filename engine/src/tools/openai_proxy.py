"""OpenAI-compatible LLM tool for the Antigravity agent.

This module provides a thin wrapper around any OpenAI-format chat
completion endpoint (including OpenAI, Azure OpenAI, or self-hosted
providers like Ollama/Llama.cpp that expose the same API).
"""

from typing import Optional, List, Dict, Any
import requests
from urllib.parse import urlparse
import ipaddress

from src.config import settings


# Security: Validate URLs to prevent SSRF attacks
def _validate_openai_url(base_url: str) -> Optional[str]:
    """
    Validate OpenAI base URL is safe to connect to.

    Args:
        base_url: The base URL to validate

    Returns:
        Error message if invalid, None if valid
    """
    if not base_url:
        return "Error: OPENAI_BASE_URL is not configured"

    # Enforce HTTPS
    if not base_url.startswith("https://"):
        return "Error: OPENAI_BASE_URL must use HTTPS protocol"

    try:
        parsed = urlparse(base_url)

        # Prevent SSRF to localhost/private addresses
        if parsed.hostname in ('localhost', '127.0.0.1', '0.0.0.0', '[::1]'):
            return "Error: Cannot connect to localhost from this context"

        # Check for private IP addresses
        try:
            ip = ipaddress.ip_address(parsed.hostname or '')
            if ip.is_private or ip.is_loopback:
                return "Error: Cannot connect to private IP addresses"
        except ValueError:
            # Not an IP address, which is fine
            pass

        return None
    except Exception as e:
        return f"Error: Invalid URL format: {str(e)}"


def call_openai_chat(
    prompt: str,
    system: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 512,
) -> str:
    """Call an OpenAI-compatible chat completion API.

    Args:
        prompt: User prompt to send to the LLM.
        system: Optional system prompt to set behavior or constraints.
        model: Optional model override; defaults to settings.OPENAI_MODEL.
        temperature: Sampling temperature.
        max_tokens: Maximum tokens to generate (as supported by the backend).

    Returns:
        The text content returned by the LLM, or an error message on failure.
    """
    base_url = settings.OPENAI_BASE_URL.rstrip("/")
    api_key = settings.OPENAI_API_KEY
    target_model = model or settings.OPENAI_MODEL

    if not target_model:
        return "Error: OPENAI_MODEL is not configured"

    # Security: Validate URL before making request
    url_error = _validate_openai_url(base_url)
    if url_error:
        return url_error

    url = f"{base_url}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    messages: List[Dict[str, Any]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": target_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30, verify=True)
        response.raise_for_status()
        data = response.json()
        choice = data.get("choices", [{}])[0]
        message = choice.get("message", {})
        content = message.get("content")
        if content:
            return content
        return "(no response content)"
    except requests.exceptions.SSLError:
        return "Error: SSL certificate verification failed"
    except requests.exceptions.Timeout:
        return "Error: API request timed out"
    except requests.exceptions.ConnectionError:
        return "Error: Failed to connect to API endpoint"
    except requests.RequestException:
        return "Error: Failed to call OpenAI-compatible API"
    except ValueError:
        # JSON decode failed
        return "Error: Failed to parse API response"

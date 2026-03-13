"""
Rate limiting module for Antigravity Agent.

Provides token bucket rate limiting to prevent:
- API quota exhaustion
- Resource exhaustion
- Service abuse
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from collections import defaultdict


class RateLimiter:
    """Token bucket rate limiter for API calls and operations."""

    def __init__(self, calls_per_minute: int = 60, window_minutes: int = 1):
        """
        Initialize rate limiter.

        Args:
            calls_per_minute: Maximum calls allowed per minute
            window_minutes: Time window in minutes
        """
        self.calls_per_minute = calls_per_minute
        self.window_minutes = window_minutes
        self.calls: Dict[str, List[datetime]] = defaultdict(list)

    def is_allowed(self, key: str) -> bool:
        """
        Check if operation is allowed for the given key.

        Args:
            key: Identifier for rate limiting (e.g., API name, user ID)

        Returns:
            True if operation is allowed, False if rate limited
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=self.window_minutes)

        # Remove old calls outside the window
        self.calls[key] = [
            call_time for call_time in self.calls[key]
            if call_time > cutoff
        ]

        # Check if limit exceeded
        if len(self.calls[key]) >= self.calls_per_minute:
            return False

        # Add current call
        self.calls[key].append(now)
        return True

    def get_reset_time(self, key: str) -> Optional[datetime]:
        """
        Get when the rate limit resets for a key.

        Args:
            key: Identifier for rate limiting

        Returns:
            Datetime when rate limit resets, or None if not limited
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=self.window_minutes)

        # Clean old calls
        self.calls[key] = [
            call_time for call_time in self.calls[key]
            if call_time > cutoff
        ]

        if len(self.calls[key]) < self.calls_per_minute:
            return None

        # Return when oldest call leaves the window
        oldest = min(self.calls[key])
        return oldest + timedelta(minutes=self.window_minutes)

    def get_remaining(self, key: str) -> int:
        """
        Get remaining calls for a key.

        Args:
            key: Identifier for rate limiting

        Returns:
            Number of remaining calls allowed
        """
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=self.window_minutes)

        # Clean old calls
        self.calls[key] = [
            call_time for call_time in self.calls[key]
            if call_time > cutoff
        ]

        remaining = max(0, self.calls_per_minute - len(self.calls[key]))
        return remaining


class APIRateLimiter:
    """Rate limiters for different APIs."""

    def __init__(self):
        """Initialize API rate limiters."""
        # Gemini: 60 requests per minute
        self.gemini = RateLimiter(calls_per_minute=60)

        # OpenAI: 60 requests per minute for free tier
        self.openai = RateLimiter(calls_per_minute=60)

        # MCP: 100 tool calls per minute
        self.mcp = RateLimiter(calls_per_minute=100)

    def is_allowed(self, api_name: str) -> bool:
        """
        Check if API call is allowed.

        Args:
            api_name: Name of the API (gemini, openai, mcp)

        Returns:
            True if call is allowed, False if rate limited
        """
        if api_name.lower() == "gemini":
            return self.gemini.is_allowed("gemini")
        elif api_name.lower() == "openai":
            return self.openai.is_allowed("openai")
        elif api_name.lower() == "mcp":
            return self.mcp.is_allowed("mcp")
        else:
            return True  # Unknown API, allow by default

    def get_remaining(self, api_name: str) -> int:
        """
        Get remaining calls for an API.

        Args:
            api_name: Name of the API

        Returns:
            Number of remaining calls
        """
        if api_name.lower() == "gemini":
            return self.gemini.get_remaining("gemini")
        elif api_name.lower() == "openai":
            return self.openai.get_remaining("openai")
        elif api_name.lower() == "mcp":
            return self.mcp.get_remaining("mcp")
        else:
            return -1  # Unknown API


# Global rate limiter instance
_api_rate_limiter = None


def get_api_rate_limiter() -> APIRateLimiter:
    """Get or create global API rate limiter instance."""
    global _api_rate_limiter
    if _api_rate_limiter is None:
        _api_rate_limiter = APIRateLimiter()
    return _api_rate_limiter

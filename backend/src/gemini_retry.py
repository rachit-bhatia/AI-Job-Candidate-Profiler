import asyncio
import re
from dataclasses import dataclass
from typing import Awaitable, Callable, TypeVar

from google.genai import errors


T = TypeVar("T")
MAX_503_RETRIES = 5
INITIAL_503_DELAY_SECONDS = 2.0


class GeminiRateLimitError(Exception):
    """Raised when Gemini returns a 429 without a retry delay."""


class GeminiServiceUnavailableError(Exception):
    """Raised when Gemini remains unavailable after all retries."""


@dataclass
class GeminiProcessingStatus:
    partial_result: bool = False
    reason: str = ""

    def mark_partial(self, reason: str) -> None:
        self.partial_result = True
        self.reason = reason


def _retry_delay_seconds(error: errors.ClientError) -> float | None:
    if not isinstance(error.details, dict):
        return None
    error_payload = error.details.get("error")
    if not isinstance(error_payload, dict):
        return None
    error_details = error_payload.get("details", [])
    if not isinstance(error_details, list):
        return None

    for detail in error_details:
        if not isinstance(detail, dict):
            continue
        if detail.get("@type", "").endswith("RetryInfo"):
            retry_delay = detail.get("retryDelay")
            if isinstance(retry_delay, str):
                match = re.fullmatch(r"(\d+(?:\.\d+)?)s", retry_delay)
                if match:
                    return float(match.group(1)) + 0.5
    return None


async def generate_content_with_retry(
    generate: Callable[[], Awaitable[T]],
    processing_status: GeminiProcessingStatus | None = None,
) -> T:
    """Call Gemini, retrying rate limits with metadata and transient 503s."""
    service_retries = 0

    while True:
        try:
            return await generate()
        except errors.ClientError as error:
            if error.code != 429:
                raise

            delay = _retry_delay_seconds(error)
            if delay is None:
                message = (
                    "Gemini rate limit exceeded without a retry delay. "
                    "No more requests will be sent."
                )
                if processing_status:
                    processing_status.mark_partial(message)
                raise GeminiRateLimitError(message) from error

            await asyncio.sleep(delay)
        except errors.ServerError as error:
            if error.code != 503:
                raise
            if service_retries >= MAX_503_RETRIES:
                message = "Gemini remained unavailable after 5 retries."
                if processing_status:
                    processing_status.mark_partial(message)
                raise GeminiServiceUnavailableError(message) from error

            delay = INITIAL_503_DELAY_SECONDS * (2**service_retries)
            service_retries += 1
            await asyncio.sleep(delay)
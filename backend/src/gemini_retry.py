import asyncio
import re
from dataclasses import dataclass
from typing import Awaitable, Callable, TypeVar

from google.genai import errors


T = TypeVar("T")
MAX_CONCURRENT_GEMINI_REQUESTS = 2
MAX_429_RETRIES = 2
MAX_ACCEPTABLE_429_DELAY_SECONDS = 60.0
_gemini_semaphore = asyncio.Semaphore(MAX_CONCURRENT_GEMINI_REQUESTS)


class GeminiRateLimitError(Exception):
    """Raised when Gemini returns a 429 without a retry delay."""


class GeminiServiceUnavailableError(Exception):
    """Raised when Gemini is unavailable and retries are disabled."""


class GeminiProcessingAbortedError(Exception):
    """Raised when another Gemini task has already failed."""


@dataclass
class GeminiProcessingStatus:
    partial_result: bool = False
    reason: str = ""
    exception: Exception | None = None

    def mark_partial(
        self,
        reason: str,
        exception: Exception | None = None,
    ) -> None:
        self.partial_result = True
        self.reason = reason
        if exception is not None:
            self.exception = exception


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
    """Retry rate-limited requests using provider guidance; fail fast on 503s."""
    rate_limit_retries = 0

    while True:
        try:
            async with _gemini_semaphore:
                if processing_status and processing_status.partial_result:
                    raise GeminiProcessingAbortedError(
                        processing_status.reason
                    ) from processing_status.exception
                return await generate()
        except errors.ClientError as error:
            if error.code != 429:
                raise

            delay = _retry_delay_seconds(error)
            if delay is None:
                message = "Gemini rate limit returned no retry delay."
                failure = GeminiRateLimitError(message)
                if processing_status:
                    processing_status.mark_partial(message, failure)
                raise failure from error

            if delay > MAX_ACCEPTABLE_429_DELAY_SECONDS:
                message = (
                    "Gemini rate limit retry delay is too long: "
                    f"{delay:.1f} seconds. Aborting this request."
                )
                failure = GeminiRateLimitError(message)
                if processing_status:
                    processing_status.mark_partial(message, failure)
                raise failure from error

            if rate_limit_retries >= MAX_429_RETRIES:
                message = "Gemini rate limit persisted; no further retries."
                failure = GeminiRateLimitError(message)
                if processing_status:
                    processing_status.mark_partial(message, failure)
                raise failure from error

            rate_limit_retries += 1
            print(
                f"Gemini rate limited; backing off and retrying in {delay:.1f} seconds "
                f"(retry {rate_limit_retries}/{MAX_429_RETRIES})."
            )
            await asyncio.sleep(delay)
        except errors.ServerError as error:
            if error.code != 503:
                raise

            message = "Gemini service unavailable; failing fast without retrying."
            failure = GeminiServiceUnavailableError(message)
            if processing_status:
                processing_status.mark_partial(message, failure)
            raise failure from error
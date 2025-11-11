"""Error handling with retry logic and circuit breaker pattern."""

import time
import logging
from typing import Callable, Any, TypeVar, Optional, Type
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps

logger = logging.getLogger(__name__)

T = TypeVar('T')


class ErrorType(Enum):
    """Classification of error types."""

    RETRYABLE = "retryable"  # Can be retried (network, rate limit, etc.)
    NON_RETRYABLE = "non_retryable"  # Should not be retried (invalid input, auth, etc.)
    FATAL = "fatal"  # Critical error, stop immediately


@dataclass
class ErrorClassification:
    """Result of error classification."""

    error_type: ErrorType
    message: str
    should_retry: bool
    original_error: Exception


class ErrorClassifier:
    """Classifies errors to determine retry strategy."""

    # Known retryable error patterns
    RETRYABLE_PATTERNS = [
        "timeout",
        "connection",
        "network",
        "rate limit",
        "429",
        "503",
        "502",
        "504",
        "temporary",
    ]

    # Known non-retryable error patterns
    NON_RETRYABLE_PATTERNS = [
        "invalid",
        "unauthorized",
        "forbidden",
        "401",
        "403",
        "404",
        "not found",
        "bad request",
        "400",
    ]

    @classmethod
    def classify(cls, error: Exception) -> ErrorClassification:
        """
        Classify an error.

        Args:
            error: The exception to classify.

        Returns:
            ErrorClassification with error details.
        """
        error_msg = str(error).lower()

        # Check for retryable patterns
        for pattern in cls.RETRYABLE_PATTERNS:
            if pattern in error_msg:
                return ErrorClassification(
                    error_type=ErrorType.RETRYABLE,
                    message=str(error),
                    should_retry=True,
                    original_error=error
                )

        # Check for non-retryable patterns
        for pattern in cls.NON_RETRYABLE_PATTERNS:
            if pattern in error_msg:
                return ErrorClassification(
                    error_type=ErrorType.NON_RETRYABLE,
                    message=str(error),
                    should_retry=False,
                    original_error=error
                )

        # Default to retryable for unknown errors
        return ErrorClassification(
            error_type=ErrorType.RETRYABLE,
            message=str(error),
            should_retry=True,
            original_error=error
        )


@dataclass
class CircuitBreakerState:
    """State for circuit breaker."""

    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    is_open: bool = False
    success_count: int = 0


class CircuitBreaker:
    """
    Circuit breaker pattern implementation.

    Prevents repeated calls to failing services by "opening" the circuit
    after a threshold of failures.
    """

    def __init__(self, threshold: int = 5, timeout: float = 60.0):
        """
        Initialize circuit breaker.

        Args:
            threshold: Number of failures before opening circuit.
            timeout: Seconds to wait before attempting to close circuit.
        """
        self.threshold = threshold
        self.timeout = timeout
        self.state = CircuitBreakerState()

    def call(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """
        Call a function with circuit breaker protection.

        Args:
            func: Function to call.
            *args: Positional arguments for function.
            **kwargs: Keyword arguments for function.

        Returns:
            Result from function call.

        Raises:
            Exception: If circuit is open or function fails.
        """
        # Check if circuit is open
        if self.state.is_open:
            if self._should_attempt_reset():
                logger.info("Circuit breaker attempting reset")
                self.state.is_open = False
                self.state.failure_count = 0
            else:
                raise Exception("Circuit breaker is open - too many failures")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        if not self.state.last_failure_time:
            return True

        elapsed = datetime.now() - self.state.last_failure_time
        return elapsed.total_seconds() >= self.timeout

    def _on_success(self) -> None:
        """Handle successful call."""
        self.state.success_count += 1
        if self.state.failure_count > 0:
            logger.info(f"Circuit breaker recovering: {self.state.success_count} successes")

        # Reset failure count after successful call
        if self.state.success_count >= 2:
            self.state.failure_count = 0
            self.state.success_count = 0

    def _on_failure(self) -> None:
        """Handle failed call."""
        self.state.failure_count += 1
        self.state.last_failure_time = datetime.now()
        self.state.success_count = 0

        if self.state.failure_count >= self.threshold:
            logger.warning(f"Circuit breaker opened after {self.state.failure_count} failures")
            self.state.is_open = True

    def reset(self) -> None:
        """Reset circuit breaker state."""
        self.state = CircuitBreakerState()


class RetryHandler:
    """Handles retry logic with exponential backoff."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0
    ):
        """
        Initialize retry handler.

        Args:
            max_retries: Maximum number of retry attempts.
            base_delay: Initial delay between retries in seconds.
            max_delay: Maximum delay between retries in seconds.
            exponential_base: Base for exponential backoff calculation.
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.classifier = ErrorClassifier()

    def execute(
        self,
        func: Callable[..., T],
        *args: Any,
        **kwargs: Any
    ) -> T:
        """
        Execute function with retry logic.

        Args:
            func: Function to execute.
            *args: Positional arguments for function.
            **kwargs: Keyword arguments for function.

        Returns:
            Result from successful function call.

        Raises:
            Exception: If all retries are exhausted or error is non-retryable.
        """
        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries + 1):
            try:
                result = func(*args, **kwargs)
                if attempt > 0:
                    logger.info(f"Succeeded after {attempt} retries")
                return result

            except Exception as e:
                last_error = e
                classification = self.classifier.classify(e)

                logger.warning(
                    f"Attempt {attempt + 1}/{self.max_retries + 1} failed: {classification.message}"
                )

                # Don't retry non-retryable errors
                if not classification.should_retry:
                    logger.error(f"Non-retryable error: {classification.message}")
                    raise

                # Don't retry if this was the last attempt
                if attempt >= self.max_retries:
                    break

                # Calculate delay with exponential backoff
                delay = min(
                    self.base_delay * (self.exponential_base ** attempt),
                    self.max_delay
                )

                logger.info(f"Retrying in {delay:.2f} seconds...")
                time.sleep(delay)

        # All retries exhausted
        logger.error(f"All {self.max_retries} retries exhausted")
        raise last_error if last_error else Exception("Unknown error")


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0
):
    """
    Decorator to add retry logic to a function.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay between retries in seconds.
        max_delay: Maximum delay between retries in seconds.

    Returns:
        Decorated function with retry logic.

    Example:
        @with_retry(max_retries=3, base_delay=1.0)
        def my_function():
            # Function that might fail
            pass
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            handler = RetryHandler(
                max_retries=max_retries,
                base_delay=base_delay,
                max_delay=max_delay
            )
            return handler.execute(func, *args, **kwargs)
        return wrapper
    return decorator

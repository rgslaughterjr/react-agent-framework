"""Tests for error handling functionality."""

import pytest
import time
from unittest.mock import Mock

from src.agent.error_handler import (
    ErrorType,
    ErrorClassification,
    ErrorClassifier,
    CircuitBreaker,
    RetryHandler,
    with_retry
)


class TestErrorClassifier:
    """Tests for ErrorClassifier."""

    def test_classify_retryable_error(self):
        """Test classification of retryable errors."""
        error = Exception("Connection timeout occurred")
        classification = ErrorClassifier.classify(error)

        assert classification.error_type == ErrorType.RETRYABLE
        assert classification.should_retry is True

    def test_classify_rate_limit_error(self):
        """Test classification of rate limit errors."""
        error = Exception("429 Rate limit exceeded")
        classification = ErrorClassifier.classify(error)

        assert classification.error_type == ErrorType.RETRYABLE
        assert classification.should_retry is True

    def test_classify_non_retryable_error(self):
        """Test classification of non-retryable errors."""
        error = Exception("401 Unauthorized access")
        classification = ErrorClassifier.classify(error)

        assert classification.error_type == ErrorType.NON_RETRYABLE
        assert classification.should_retry is False

    def test_classify_not_found_error(self):
        """Test classification of 404 errors."""
        error = Exception("404 Not found")
        classification = ErrorClassifier.classify(error)

        assert classification.error_type == ErrorType.NON_RETRYABLE
        assert classification.should_retry is False

    def test_classify_unknown_error(self):
        """Test classification of unknown errors defaults to retryable."""
        error = Exception("Some random error")
        classification = ErrorClassifier.classify(error)

        # Unknown errors default to retryable
        assert classification.error_type == ErrorType.RETRYABLE
        assert classification.should_retry is True

    def test_classification_preserves_original_error(self):
        """Test that classification preserves the original error."""
        original_error = ValueError("Test error")
        classification = ErrorClassifier.classify(original_error)

        assert classification.original_error is original_error


class TestCircuitBreaker:
    """Tests for CircuitBreaker."""

    def test_successful_call(self):
        """Test successful function call."""
        breaker = CircuitBreaker(threshold=3, timeout=1.0)

        def success_func():
            return "success"

        result = breaker.call(success_func)
        assert result == "success"
        assert breaker.state.failure_count == 0
        assert breaker.state.is_open is False

    def test_circuit_opens_after_threshold(self):
        """Test that circuit opens after threshold failures."""
        breaker = CircuitBreaker(threshold=3, timeout=1.0)

        def failing_func():
            raise Exception("Test failure")

        # Cause failures up to threshold
        for i in range(3):
            with pytest.raises(Exception):
                breaker.call(failing_func)

        # Circuit should now be open
        assert breaker.state.is_open is True
        assert breaker.state.failure_count == 3

    def test_circuit_blocks_calls_when_open(self):
        """Test that circuit blocks calls when open."""
        breaker = CircuitBreaker(threshold=2, timeout=10.0)

        def failing_func():
            raise Exception("Test failure")

        # Open the circuit
        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(failing_func)

        # Circuit is open, next call should be blocked
        with pytest.raises(Exception, match="Circuit breaker is open"):
            breaker.call(failing_func)

    def test_circuit_attempts_reset_after_timeout(self):
        """Test that circuit attempts reset after timeout."""
        breaker = CircuitBreaker(threshold=2, timeout=0.1)

        def failing_func():
            raise Exception("Test failure")

        def success_func():
            return "success"

        # Open the circuit
        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(failing_func)

        assert breaker.state.is_open is True

        # Wait for timeout
        time.sleep(0.15)

        # Should attempt reset and succeed
        result = breaker.call(success_func)
        assert result == "success"
        assert breaker.state.is_open is False

    def test_circuit_resets_failure_count_on_success(self):
        """Test that failure count resets after successful calls."""
        breaker = CircuitBreaker(threshold=5, timeout=1.0)

        def failing_func():
            raise Exception("Failure")

        def success_func():
            return "success"

        # Cause some failures
        with pytest.raises(Exception):
            breaker.call(failing_func)

        assert breaker.state.failure_count == 1

        # Successful calls should reset failure count
        breaker.call(success_func)
        breaker.call(success_func)

        assert breaker.state.failure_count == 0

    def test_reset_circuit_breaker(self):
        """Test manually resetting circuit breaker."""
        breaker = CircuitBreaker(threshold=2, timeout=1.0)

        def failing_func():
            raise Exception("Failure")

        # Open the circuit
        for i in range(2):
            with pytest.raises(Exception):
                breaker.call(failing_func)

        assert breaker.state.is_open is True

        # Reset
        breaker.reset()

        assert breaker.state.is_open is False
        assert breaker.state.failure_count == 0


class TestRetryHandler:
    """Tests for RetryHandler."""

    def test_successful_call_no_retry(self):
        """Test that successful calls don't trigger retries."""
        handler = RetryHandler(max_retries=3, base_delay=0.01)
        call_count = 0

        def success_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = handler.execute(success_func)
        assert result == "success"
        assert call_count == 1

    def test_retry_on_retryable_error(self):
        """Test that retryable errors trigger retries."""
        handler = RetryHandler(max_retries=3, base_delay=0.01)
        call_count = 0

        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary network error")
            return "success"

        result = handler.execute(flaky_func)
        assert result == "success"
        assert call_count == 3

    def test_no_retry_on_non_retryable_error(self):
        """Test that non-retryable errors don't trigger retries."""
        handler = RetryHandler(max_retries=3, base_delay=0.01)
        call_count = 0

        def failing_func():
            nonlocal call_count
            call_count += 1
            raise Exception("401 Unauthorized")

        with pytest.raises(Exception, match="401"):
            handler.execute(failing_func)

        # Should only be called once (no retries for non-retryable errors)
        assert call_count == 1

    def test_exhaust_all_retries(self):
        """Test that all retries are exhausted on persistent failure."""
        handler = RetryHandler(max_retries=3, base_delay=0.01)
        call_count = 0

        def always_fails():
            nonlocal call_count
            call_count += 1
            raise Exception("Connection timeout")

        with pytest.raises(Exception, match="timeout"):
            handler.execute(always_fails)

        # Should be called max_retries + 1 times (initial + retries)
        assert call_count == 4

    def test_exponential_backoff_delay(self):
        """Test that delays increase exponentially."""
        handler = RetryHandler(max_retries=3, base_delay=0.01, exponential_base=2.0)
        delays = []
        call_count = 0

        def failing_func():
            nonlocal call_count
            call_count += 1
            raise Exception("timeout")

        start_time = time.time()

        with pytest.raises(Exception):
            handler.execute(failing_func)

        elapsed = time.time() - start_time

        # Total delay should be approximately: 0.01 + 0.02 + 0.04 = 0.07
        # Allow some tolerance for execution time
        assert elapsed >= 0.06

    def test_max_delay_cap(self):
        """Test that delay is capped at max_delay."""
        handler = RetryHandler(
            max_retries=5,
            base_delay=1.0,
            max_delay=2.0,
            exponential_base=2.0
        )

        call_count = 0

        def failing_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("timeout")
            return "success"

        start_time = time.time()
        handler.execute(failing_func)
        elapsed = time.time() - start_time

        # Delays: 1.0, 2.0 (capped) = 3.0 total
        # Should not exceed significantly
        assert elapsed < 4.0


class TestWithRetryDecorator:
    """Tests for with_retry decorator."""

    def test_decorator_successful_call(self):
        """Test decorator on successful function."""
        call_count = 0

        @with_retry(max_retries=3, base_delay=0.01)
        def success_func():
            nonlocal call_count
            call_count += 1
            return "success"

        result = success_func()
        assert result == "success"
        assert call_count == 1

    def test_decorator_with_retries(self):
        """Test decorator with retries."""
        call_count = 0

        @with_retry(max_retries=3, base_delay=0.01)
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise Exception("Connection timeout")
            return "success"

        result = flaky_func()
        assert result == "success"
        assert call_count == 2

    def test_decorator_with_arguments(self):
        """Test decorator on function with arguments."""
        @with_retry(max_retries=2, base_delay=0.01)
        def add_func(a, b):
            return a + b

        result = add_func(2, 3)
        assert result == 5

    def test_decorator_preserves_function_metadata(self):
        """Test that decorator preserves function metadata."""
        @with_retry(max_retries=3)
        def documented_func():
            """This is a documented function."""
            return "test"

        assert documented_func.__name__ == "documented_func"
        assert "documented" in documented_func.__doc__


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

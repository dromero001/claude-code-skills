def with_retries(call, times=3):
    """Repeats a call that timed out. The caller must make the call safe to repeat."""
    for n in range(times):
        try:
            return call()
        except TimeoutError:
            if n == times - 1:
                raise

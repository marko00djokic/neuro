"""Auto-stop timer logic, without a clock of its own."""


class Countdown:
    """Counts up to `duration` seconds; 0 means it never expires."""

    def __init__(self, duration: float) -> None:
        self.duration = duration
        self.elapsed = 0.0

    def tick(self, dt: float) -> None:
        self.elapsed += dt

    @property
    def remaining(self) -> float | None:
        """Seconds left, or None when there is no limit."""
        if self.duration == 0:
            return None
        return max(0.0, self.duration - self.elapsed)

    @property
    def expired(self) -> bool:
        return self.remaining == 0

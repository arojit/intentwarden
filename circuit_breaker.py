from time import monotonic


class CircuitBreaker:

    def __init__(
        self,
        threshold=5,
        cooldown=30,
        clock=monotonic
    ):

        self.threshold = threshold
        self.cooldown = cooldown
        self.clock = clock

        self.state = "CLOSED"
        self.failures = 0
        self.retry_at = 0
        self.generation = 0
    

    def acquire(self):

        # Another recovery probe is running
        if self.state == "HALF_OPEN":
            return None

        # Circuit is currently open
        if self.state == "OPEN":
            if self.clock() < self.retry_at:
                return None

            # Cooldown completed
            self.state = "HALF_OPEN"

        return self.generation

    
    def finish(self, ticket, outcome):

        # Ignore stale execution results
        if ticket != self.generation:
            return

        # Neutral outcome
        if outcome is None:
            if self.state == "HALF_OPEN":
                self.state = "OPEN"
                self.generation += 1

            return

        # Successful execution
        if outcome:
            self.state = "CLOSED"
            self.failures = 0

            return

        # Failed execution
        self.failures += 1

        if (
            self.state == "HALF_OPEN"
            or self.failures >= self.threshold
        ):
            self.state = "OPEN"
            self.retry_at = (
                self.clock() + self.cooldown
            )
            self.generation += 1

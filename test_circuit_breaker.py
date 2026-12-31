from circuit_breaker import CircuitBreaker


current_time = 0


def fake_clock():
    return current_time


breaker = CircuitBreaker(
    threshold=3,
    cooldown=10,
    clock=fake_clock
)


# Simulate three upstream failures
for i in range(3):

    ticket = breaker.acquire()

    assert ticket is not None

    breaker.finish(ticket, False)

    print(
        f"Request {i + 1}:",
        breaker.state,
        breaker.failures
    )


# Circuit should now be open
assert breaker.state == "OPEN"


# Immediately retry
ticket = breaker.acquire()

print("Immediate retry:", ticket)

assert ticket is None


# Simulate 10 seconds passing
current_time = 10


# First recovery request
ticket = breaker.acquire()

print("Recovery state:", breaker.state)

assert ticket is not None
assert breaker.state == "HALF_OPEN"


# Second simultaneous recovery request
second_ticket = breaker.acquire()

assert second_ticket is None


# Successful recovery
breaker.finish(ticket, True)

print("Final state:", breaker.state)
print("Failure count:", breaker.failures)


assert breaker.state == "CLOSED"
assert breaker.failures == 0


print("All tests passed")

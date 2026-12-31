import asyncio

from circuit_breaker import CircuitBreaker


current_time = 0


breaker = CircuitBreaker(
    threshold=3,
    cooldown=10,
    clock=lambda: current_time
)


async def recovery_request(request_id):

    ticket = breaker.acquire()

    if ticket is None:

        print(f"Request {request_id}: BLOCKED")

        return 0

    print(f"Request {request_id}: PROBE ALLOWED")

    # Simulate upstream latency
    await asyncio.sleep(0.1)

    breaker.finish(ticket, True)

    return 1


async def main():

    global current_time

    # Open the circuit
    for _ in range(3):

        ticket = breaker.acquire()

        breaker.finish(ticket, False)

    assert breaker.state == "OPEN"

    # Complete cooldown
    current_time = 10

    # Launch 100 concurrent requests
    results = await asyncio.gather(
        *[
            recovery_request(i)
            for i in range(100)
        ]
    )

    print("\nAllowed probes:", sum(results))

    print("Blocked:", len(results) - sum(results))

    print("Final state:", breaker.state)

    assert sum(results) == 1

    print("Concurrency test passed")


if __name__ == "__main__":
    asyncio.run(main())

"""
Prime Number Calculator API
VCC Assignment 3 - Jafar Sadiq A (M25AI2113)

A FastAPI-based REST API that computes prime numbers up to a given value N
using the Sieve of Eratosthenes algorithm. Designed for cloud deployment
with auto-scaling capabilities.
"""

import time
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Prime Number Calculator API",
    description="Compute prime numbers up to N using the Sieve of Eratosthenes algorithm.",
    version="1.0.0",
)

MINIMUM_INPUT_VALUE = 2
MAXIMUM_INPUT_VALUE = 100_000_000
DISPLAY_CAP_LIMIT = 1000


def sieve_of_eratosthenes(upper_bound_value: int) -> list:
    """
    Compute all prime numbers up to the given upper_bound_value
    using the Sieve of Eratosthenes algorithm.

    Args:
        upper_bound_value: The upper limit (inclusive) to search for primes.

    Returns:
        A list of all prime numbers up to upper_bound_value.
    """
    is_prime_boolean_array = [True] * (upper_bound_value + 1)
    is_prime_boolean_array[0] = False
    is_prime_boolean_array[1] = False

    current_factor_value = 2
    while current_factor_value * current_factor_value <= upper_bound_value:
        if is_prime_boolean_array[current_factor_value]:
            multiple_of_factor = current_factor_value * current_factor_value
            while multiple_of_factor <= upper_bound_value:
                is_prime_boolean_array[multiple_of_factor] = False
                multiple_of_factor += current_factor_value
        current_factor_value += 1

    prime_numbers_list = [
        number for number, is_prime in enumerate(is_prime_boolean_array) if is_prime
    ]
    return prime_numbers_list


@app.get("/", summary="Health Check", tags=["Health"])
def root_health_check_endpoint():
    """
    Root health check endpoint. Returns the service status and basic
    information about the Prime Number Calculator API.
    """
    health_check_response = {
        "status": "healthy",
        "service": "Prime Number Calculator API",
        "version": "1.0.0",
        "student": "Jafar Sadiq A (M25AI2113)",
        "assignment": "VCC Assignment 3",
    }
    return JSONResponse(content=health_check_response)


@app.get("/compute/{n}", summary="Compute Primes up to N", tags=["Computation"])
def compute_primes_endpoint(n: int):
    """
    Compute all prime numbers up to the given value N using the
    Sieve of Eratosthenes algorithm.

    Args:
        n: The upper bound value. Must be between 2 and 100,000,000.

    Returns:
        JSON response containing the list of primes (capped at 1000 for display),
        total count, computation time, and the input value.
    """
    if n < MINIMUM_INPUT_VALUE:
        raise HTTPException(
            status_code=400,
            detail=f"Input value n must be >= {MINIMUM_INPUT_VALUE}. Received: {n}",
        )
    if n > MAXIMUM_INPUT_VALUE:
        raise HTTPException(
            status_code=400,
            detail=f"Input value n must be <= {MAXIMUM_INPUT_VALUE}. Received: {n}",
        )

    computation_start_time = time.time()
    prime_numbers_list = sieve_of_eratosthenes(upper_bound_value=n)
    computation_end_time = time.time()

    computation_duration_seconds = round(computation_end_time - computation_start_time, 6)
    total_prime_count = len(prime_numbers_list)

    # Cap the displayed primes list to avoid extremely large responses
    displayed_primes_list = prime_numbers_list[:DISPLAY_CAP_LIMIT]
    is_result_truncated = total_prime_count > DISPLAY_CAP_LIMIT

    computation_result_response = {
        "input_n": n,
        "total_count": total_prime_count,
        "computation_time_seconds": computation_duration_seconds,
        "display_cap": DISPLAY_CAP_LIMIT,
        "is_truncated": is_result_truncated,
        "primes": displayed_primes_list,
    }

    print(
        f"[COMPUTE] Primes up to {n}: found {total_prime_count} primes "
        f"in {computation_duration_seconds}s"
    )

    return JSONResponse(content=computation_result_response)


if __name__ == "__main__":
    import uvicorn

    print("[SERVER] Starting Prime Number Calculator API on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)

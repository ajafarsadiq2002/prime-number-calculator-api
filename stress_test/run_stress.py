"""
Stress Test Script for Prime Number Calculator API
VCC Assignment 3 - Jafar Sadiq A (M25AI2113)

Sends concurrent requests to the /compute/{n} endpoint with large N values
to simulate heavy load. This is used to trigger the auto-scaling mechanism
by driving CPU and memory usage above the configured thresholds.
"""

import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed

import httpx

# Stress test configuration constants
API_BASE_URL = "http://localhost:8000"
TEST_INPUT_VALUES_LIST = [1_000_000, 5_000_000, 10_000_000, 50_000_000]
DEFAULT_CONCURRENT_WORKERS_COUNT = 10
REQUEST_TIMEOUT_SECONDS = 120


def send_single_compute_request(input_value_n: int, worker_id_number: int) -> dict:
    """
    Send a single GET request to the /compute/{n} endpoint and measure
    the response time.

    Args:
        input_value_n: The value of N to compute primes for.
        worker_id_number: The ID of the worker thread sending this request.

    Returns:
        A dictionary with the request results including response time,
        prime count, and status.
    """
    request_url_string = f"{API_BASE_URL}/compute/{input_value_n}"
    request_start_time = time.time()

    try:
        with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as http_client_session:
            response_object = http_client_session.get(request_url_string)

        request_end_time = time.time()
        request_duration_seconds = round(request_end_time - request_start_time, 4)

        if response_object.status_code == 200:
            response_json_data = response_object.json()
            total_prime_count = response_json_data.get("total_count", 0)
            server_computation_time = response_json_data.get(
                "computation_time_seconds", 0
            )

            request_result_dictionary = {
                "worker_id": worker_id_number,
                "input_n": input_value_n,
                "status": "success",
                "http_status_code": 200,
                "total_prime_count": total_prime_count,
                "server_computation_time_seconds": server_computation_time,
                "total_request_time_seconds": request_duration_seconds,
            }
        else:
            request_result_dictionary = {
                "worker_id": worker_id_number,
                "input_n": input_value_n,
                "status": "http_error",
                "http_status_code": response_object.status_code,
                "total_prime_count": 0,
                "server_computation_time_seconds": 0,
                "total_request_time_seconds": request_duration_seconds,
            }

    except httpx.TimeoutException:
        request_end_time = time.time()
        request_duration_seconds = round(request_end_time - request_start_time, 4)
        request_result_dictionary = {
            "worker_id": worker_id_number,
            "input_n": input_value_n,
            "status": "timeout",
            "http_status_code": 0,
            "total_prime_count": 0,
            "server_computation_time_seconds": 0,
            "total_request_time_seconds": request_duration_seconds,
        }

    except Exception as connection_error:
        request_end_time = time.time()
        request_duration_seconds = round(request_end_time - request_start_time, 4)
        request_result_dictionary = {
            "worker_id": worker_id_number,
            "input_n": input_value_n,
            "status": f"error: {str(connection_error)}",
            "http_status_code": 0,
            "total_prime_count": 0,
            "server_computation_time_seconds": 0,
            "total_request_time_seconds": request_duration_seconds,
        }

    return request_result_dictionary


def run_concurrent_stress_test(
    input_value_n: int,
    concurrent_workers_count: int = DEFAULT_CONCURRENT_WORKERS_COUNT,
) -> list:
    """
    Run a concurrent stress test by sending multiple simultaneous requests
    to the compute endpoint for a given N value.

    Args:
        input_value_n: The value of N to compute primes for.
        concurrent_workers_count: Number of concurrent worker threads.

    Returns:
        A list of result dictionaries from all workers.
    """
    print(f"\n[STRESS] {'=' * 60}")
    print(f"[STRESS] Testing N = {input_value_n:,}")
    print(f"[STRESS] Concurrent workers: {concurrent_workers_count}")
    print(f"[STRESS] {'=' * 60}")

    all_results_list = []

    with ThreadPoolExecutor(max_workers=concurrent_workers_count) as thread_pool_executor:
        future_to_worker_mapping = {
            thread_pool_executor.submit(
                send_single_compute_request, input_value_n, worker_index
            ): worker_index
            for worker_index in range(concurrent_workers_count)
        }

        for completed_future in as_completed(future_to_worker_mapping):
            worker_id_number = future_to_worker_mapping[completed_future]
            try:
                single_result_dictionary = completed_future.result()
                all_results_list.append(single_result_dictionary)

                print(
                    f"[STRESS]   Worker {single_result_dictionary['worker_id']:>2d} | "
                    f"Status: {single_result_dictionary['status']:<10s} | "
                    f"Primes: {single_result_dictionary['total_prime_count']:>10,} | "
                    f"Server Time: {single_result_dictionary['server_computation_time_seconds']:>8.4f}s | "
                    f"Total Time: {single_result_dictionary['total_request_time_seconds']:>8.4f}s"
                )
            except Exception as future_exception:
                print(
                    f"[STRESS]   Worker {worker_id_number} generated an exception: "
                    f"{str(future_exception)}"
                )

    return all_results_list


def print_test_summary(
    input_value_n: int, all_results_list: list
):
    """
    Print a summary of the stress test results for a given N value.

    Args:
        input_value_n: The N value that was tested.
        all_results_list: List of result dictionaries from all workers.
    """
    successful_results_list = [
        result for result in all_results_list if result["status"] == "success"
    ]
    failed_results_count = len(all_results_list) - len(successful_results_list)

    print(f"\n[STRESS] --- Summary for N = {input_value_n:,} ---")
    print(f"[STRESS] Total requests: {len(all_results_list)}")
    print(f"[STRESS] Successful: {len(successful_results_list)}")
    print(f"[STRESS] Failed: {failed_results_count}")

    if successful_results_list:
        response_times_list = [
            result["total_request_time_seconds"] for result in successful_results_list
        ]
        server_times_list = [
            result["server_computation_time_seconds"]
            for result in successful_results_list
        ]

        average_response_time = statistics.mean(response_times_list)
        min_response_time = min(response_times_list)
        max_response_time = max(response_times_list)
        average_server_time = statistics.mean(server_times_list)

        print(f"[STRESS] Avg response time: {average_response_time:.4f}s")
        print(f"[STRESS] Min response time: {min_response_time:.4f}s")
        print(f"[STRESS] Max response time: {max_response_time:.4f}s")
        print(f"[STRESS] Avg server computation time: {average_server_time:.4f}s")

        if successful_results_list:
            prime_count_value = successful_results_list[0]["total_prime_count"]
            print(f"[STRESS] Primes found up to {input_value_n:,}: {prime_count_value:,}")


def run_full_stress_test_suite():
    """
    Run the complete stress test suite across all configured test input values.
    """
    print("[STRESS] ================================================")
    print("[STRESS] Prime Number Calculator API - Stress Test Suite")
    print("[STRESS] VCC Assignment 3 - Jafar Sadiq A (M25AI2113)")
    print("[STRESS] ================================================")
    print(f"[STRESS] API Base URL: {API_BASE_URL}")
    print(f"[STRESS] Test values: {[f'{v:,}' for v in TEST_INPUT_VALUES_LIST]}")
    print(f"[STRESS] Workers per test: {DEFAULT_CONCURRENT_WORKERS_COUNT}")
    print(f"[STRESS] Request timeout: {REQUEST_TIMEOUT_SECONDS}s")

    # Verify API is reachable before starting
    print("\n[STRESS] Verifying API connectivity...")
    try:
        with httpx.Client(timeout=10) as connectivity_check_client:
            health_check_response = connectivity_check_client.get(f"{API_BASE_URL}/")
        if health_check_response.status_code == 200:
            print("[STRESS] API is reachable. Starting stress tests...\n")
        else:
            print(
                f"[STRESS] WARNING: API returned status {health_check_response.status_code}. "
                f"Proceeding anyway..."
            )
    except Exception as connectivity_error:
        print(f"[STRESS] ERROR: Cannot reach API at {API_BASE_URL}")
        print(f"[STRESS] Error details: {str(connectivity_error)}")
        print("[STRESS] Please ensure the FastAPI server is running.")
        return

    overall_test_start_time = time.time()
    all_test_summaries_list = []

    for test_input_value in TEST_INPUT_VALUES_LIST:
        test_results_list = run_concurrent_stress_test(
            input_value_n=test_input_value,
            concurrent_workers_count=DEFAULT_CONCURRENT_WORKERS_COUNT,
        )
        print_test_summary(
            input_value_n=test_input_value,
            all_results_list=test_results_list,
        )
        all_test_summaries_list.append(
            {"input_n": test_input_value, "results": test_results_list}
        )

    overall_test_end_time = time.time()
    total_test_duration_seconds = round(
        overall_test_end_time - overall_test_start_time, 2
    )

    print(f"\n[STRESS] ================================================")
    print(f"[STRESS] Full stress test suite completed.")
    print(f"[STRESS] Total duration: {total_test_duration_seconds}s")
    print(f"[STRESS] ================================================")


if __name__ == "__main__":
    run_full_stress_test_suite()

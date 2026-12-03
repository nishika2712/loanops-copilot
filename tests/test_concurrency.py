
import time
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

URL = "http://127.0.0.1:8000/ask"

QUESTIONS = [
    "What is the minimum credit score for a home loan?",
    "What is the maximum loan tenure for a home loan?",
    "What documents are required for a personal loan?",
    "What is the minimum income required for a personal loan?",
    "Does the bank offer gold loans?",
]


def send_question(question):
    start = time.perf_counter()

    try:
        response = requests.post(
            URL,
            json={"question": question},
            timeout=120
        )

        latency = (time.perf_counter() - start) * 1000

        return {
            "status": response.status_code,
            "latency_ms": latency,
            "question": question
        }

    except requests.RequestException as exc:
        latency = (time.perf_counter() - start) * 1000

        return {
            "status": "ERROR",
            "latency_ms": latency,
            "question": question,
            "error": str(exc)
        }


def percentile(values, p):
    return statistics.quantiles(
        values,
        n=100,
        method="inclusive"
    )[p - 1]


def run_benchmark(concurrency):
    print(f"\n========== CONCURRENCY: {concurrency} ==========")

    start = time.perf_counter()
    results = []

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [
            executor.submit(
                send_question,
                QUESTIONS[i % len(QUESTIONS)]
            )
            for i in range(concurrency)
        ]

        for future in as_completed(futures):
            result = future.result()
            results.append(result)

            print(
                f"Status: {result['status']} | "
                f"Latency: {round(result['latency_ms'])} ms"
            )

            if "error" in result:
                print(f"Error: {result['error']}")

    total_time = time.perf_counter() - start

    successful = [
        r for r in results if r["status"] == 200
    ]

    latencies = [r["latency_ms"] for r in results]

    avg_latency = statistics.mean(latencies)
    p50 = statistics.median(latencies)
    p95 = percentile(latencies, 95)

    throughput = len(successful) / total_time
    error_rate = (
        (len(results) - len(successful)) / len(results)
    ) * 100

    print("\n---------- PERFORMANCE METRICS ----------")
    print(f"Successful requests: {len(successful)}/{concurrency}")
    print(f"Average latency: {avg_latency:.2f} ms")
    print(f"P50 latency: {p50:.2f} ms")
    print(f"P95 latency: {p95:.2f} ms")
    print(f"Total execution time: {total_time:.2f} sec")
    print(f"Throughput: {throughput:.2f} requests/sec")
    print(f"Error rate: {error_rate:.2f}%")


if __name__ == "__main__":
    run_benchmark(10)

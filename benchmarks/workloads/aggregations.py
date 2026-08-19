"""
Aggregations Benchmark Workload.
Measures group-by, degree distribution calculation, and aggregation performance.
"""

import time
from typing import List
from ..adapters.base import BaseGraphAdapter
from ..metrics import AggregationMetrics, LatencyStats

def run_aggregation_workload(
    adapter: BaseGraphAdapter,
    iterations: int = 100,
    warmup: int = 15
) -> AggregationMetrics:
    print(f"\n=======================================================")
    print(f"[*] Running Aggregations Benchmark on: {adapter.name}")
    print(f"    (Warmup: {warmup} runs, Measured: {iterations} runs)")
    print(f"=======================================================")

    # 1. Degree Distribution Top 10
    print("[*] Benchmarking Top-10 Degree Distribution Aggregation...")
    t0_cold = time.perf_counter()
    adapter.aggregation_degree()
    cold_deg = (time.perf_counter() - t0_cold) * 1000.0

    for _ in range(warmup):
        adapter.aggregation_degree()

    latencies_deg = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        res = adapter.aggregation_degree()
        t1 = time.perf_counter()
        latencies_deg.append((t1 - t0) * 1000.0)

    stats_deg = LatencyStats.from_latencies(latencies_deg, cold_start_ms=cold_deg)
    print(f"[+] Degree Aggregation: p50={stats_deg.p50_ms:.3f}ms | p95={stats_deg.p95_ms:.3f}ms | Cold={cold_deg:.3f}ms")

    # 2. Country Group-By & Average Age
    print("[*] Benchmarking Country Group-By & Avg Age Aggregation...")
    t0_cold = time.perf_counter()
    adapter.aggregation_country()
    cold_country = (time.perf_counter() - t0_cold) * 1000.0

    for _ in range(warmup):
        adapter.aggregation_country()

    latencies_country = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        res = adapter.aggregation_country()
        t1 = time.perf_counter()
        latencies_country.append((t1 - t0) * 1000.0)

    stats_country = LatencyStats.from_latencies(latencies_country, cold_start_ms=cold_country)
    print(f"[+] Country Aggregation: p50={stats_country.p50_ms:.3f}ms | p95={stats_country.p95_ms:.3f}ms | Cold={cold_country:.3f}ms")

    return AggregationMetrics(
        degree_distribution=stats_deg,
        grouped_country_stats=stats_country
    )

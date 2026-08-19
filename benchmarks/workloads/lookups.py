"""
Lookups Benchmark Workload.
Measures primary key point lookups and indexed/filtered multi-property queries.
"""

import time
import random
from typing import List
from ..adapters.base import BaseGraphAdapter
from ..metrics import LookupMetrics, LatencyStats

def run_lookup_workload(
    adapter: BaseGraphAdapter,
    total_nodes: int = 25000,
    iterations: int = 100,
    warmup: int = 15,
    seed: int = 42
) -> LookupMetrics:
    print(f"\n=======================================================")
    print(f"[*] Running Lookup Workload on: {adapter.name}")
    print(f"    (Warmup: {warmup} runs, Measured: {iterations} runs)")
    print(f"=======================================================")

    random.seed(seed)
    test_node_ids = [random.randint(1, total_nodes) for _ in range(iterations + warmup)]
    countries = ["US", "DE", "IN", "UK", "CA"]

    # 1. Point Lookup (Primary Key)
    print("[*] Executing Point Lookups (MATCH (u:User {id: $id}))...")
    
    # Cold start measurement
    start_cold = time.perf_counter()
    adapter.point_lookup(test_node_ids[0])
    cold_start_point_ms = (time.perf_counter() - start_cold) * 1000.0

    # Warmup
    for i in range(1, warmup):
        adapter.point_lookup(test_node_ids[i])

    # Measured
    point_latencies = []
    for i in range(warmup, warmup + iterations):
        nid = test_node_ids[i]
        t0 = time.perf_counter()
        res = adapter.point_lookup(nid)
        t1 = time.perf_counter()
        point_latencies.append((t1 - t0) * 1000.0)

    point_stats = LatencyStats.from_latencies(point_latencies, cold_start_ms=cold_start_point_ms)
    print(f"[+] Point Lookup: p50={point_stats.p50_ms:.3f}ms | p95={point_stats.p95_ms:.3f}ms | Cold={cold_start_point_ms:.3f}ms")

    # 2. Filtered & Indexed Property Lookup
    print("[*] Executing Filtered Lookups (WHERE country = $c AND age BETWEEN $min AND $max)...")
    
    # Cold start
    start_cold = time.perf_counter()
    adapter.filtered_lookup(25, 35, countries[0])
    cold_start_filter_ms = (time.perf_counter() - start_cold) * 1000.0

    # Warmup
    for _ in range(warmup):
        c = random.choice(countries)
        min_a = random.randint(20, 40)
        adapter.filtered_lookup(min_a, min_a + 10, c)

    # Measured
    filter_latencies = []
    for _ in range(iterations):
        c = random.choice(countries)
        min_a = random.randint(20, 40)
        t0 = time.perf_counter()
        res = adapter.filtered_lookup(min_a, min_a + 10, c)
        t1 = time.perf_counter()
        filter_latencies.append((t1 - t0) * 1000.0)

    filter_stats = LatencyStats.from_latencies(filter_latencies, cold_start_ms=cold_start_filter_ms)
    print(f"[+] Filtered Lookup: p50={filter_stats.p50_ms:.3f}ms | p95={filter_stats.p95_ms:.3f}ms | Cold={cold_start_filter_ms:.3f}ms")

    return LookupMetrics(
        point_lookup_pk=point_stats,
        indexed_filter_lookup=filter_stats,
        indexed_properties=["id (Primary Constraint/Unique B-Tree)", "country (Secondary Index)", "age (Range Index)"]
    )

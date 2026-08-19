"""
Traversals Benchmark Workload.
Measures 1-hop, 2-hop, and 3-hop graph traversal latencies (p50, p90, p95, p99, mean, cold-start).
"""

import time
import random
from typing import List
from ..adapters.base import BaseGraphAdapter
from ..metrics import TraversalMetrics, LatencyStats

def run_traversal_workload(
    adapter: BaseGraphAdapter,
    total_nodes: int = 25000,
    iterations: int = 100,
    warmup: int = 15,
    seed: int = 42
) -> TraversalMetrics:
    print(f"\n=======================================================")
    print(f"[*] Running Traversal Benchmark on: {adapter.name}")
    print(f"    (Hop Depths: 1, 2, 3 | Warmup: {warmup} runs | Measured: {iterations} runs)")
    print(f"=======================================================")

    random.seed(seed)
    # Sample nodes across different degree ranges
    seed_nodes = [random.randint(1, total_nodes) for _ in range(iterations + warmup)]

    # ---------------- 1-HOP TRAVERSAL ----------------
    print("[*] Benchmarking 1-Hop Traversals...")
    t0_cold = time.perf_counter()
    adapter.traversal_1hop(seed_nodes[0])
    cold_1hop = (time.perf_counter() - t0_cold) * 1000.0

    for i in range(1, warmup):
        adapter.traversal_1hop(seed_nodes[i])

    latencies_1hop = []
    for i in range(warmup, warmup + iterations):
        nid = seed_nodes[i]
        t0 = time.perf_counter()
        count = adapter.traversal_1hop(nid)
        t1 = time.perf_counter()
        latencies_1hop.append((t1 - t0) * 1000.0)

    stats_1hop = LatencyStats.from_latencies(latencies_1hop, cold_start_ms=cold_1hop)
    print(f"[+] 1-Hop: p50={stats_1hop.p50_ms:.3f}ms | p95={stats_1hop.p95_ms:.3f}ms | Cold={cold_1hop:.3f}ms")

    # ---------------- 2-HOP TRAVERSAL ----------------
    print("[*] Benchmarking 2-Hop Traversals...")
    t0_cold = time.perf_counter()
    adapter.traversal_2hop(seed_nodes[0])
    cold_2hop = (time.perf_counter() - t0_cold) * 1000.0

    for i in range(1, warmup):
        adapter.traversal_2hop(seed_nodes[i])

    latencies_2hop = []
    for i in range(warmup, warmup + iterations):
        nid = seed_nodes[i]
        t0 = time.perf_counter()
        count = adapter.traversal_2hop(nid)
        t1 = time.perf_counter()
        latencies_2hop.append((t1 - t0) * 1000.0)

    stats_2hop = LatencyStats.from_latencies(latencies_2hop, cold_start_ms=cold_2hop)
    print(f"[+] 2-Hop: p50={stats_2hop.p50_ms:.3f}ms | p95={stats_2hop.p95_ms:.3f}ms | Cold={cold_2hop:.3f}ms")

    # ---------------- 3-HOP TRAVERSAL ----------------
    print("[*] Benchmarking 3-Hop Traversals...")
    t0_cold = time.perf_counter()
    adapter.traversal_3hop(seed_nodes[0])
    cold_3hop = (time.perf_counter() - t0_cold) * 1000.0

    for i in range(1, warmup):
        adapter.traversal_3hop(seed_nodes[i])

    latencies_3hop = []
    for i in range(warmup, warmup + iterations):
        nid = seed_nodes[i]
        t0 = time.perf_counter()
        count = adapter.traversal_3hop(nid)
        t1 = time.perf_counter()
        latencies_3hop.append((t1 - t0) * 1000.0)

    stats_3hop = LatencyStats.from_latencies(latencies_3hop, cold_start_ms=cold_3hop)
    print(f"[+] 3-Hop: p50={stats_3hop.p50_ms:.3f}ms | p95={stats_3hop.p95_ms:.3f}ms | Cold={cold_3hop:.3f}ms")

    return TraversalMetrics(
        hop_1=stats_1hop,
        hop_2=stats_2hop,
        hop_3=stats_3hop
    )

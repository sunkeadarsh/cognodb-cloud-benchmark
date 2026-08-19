"""
Mixed Workload Concurrency Benchmark.
Measures sustained queries/second (QPS) under varying concurrency levels (1, 10, 40 concurrent clients)
with an 80% Read / 20% Write transaction mix.
"""

import time
import random
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Tuple
from ..adapters.base import BaseGraphAdapter
from ..metrics import MixedWorkloadMetrics, ConcurrencyLevelResult

def run_mixed_concurrency_workload(
    adapter: BaseGraphAdapter,
    concurrency_levels: List[int] = [1, 10, 40],
    duration_per_level_sec: float = 8.0,
    total_nodes: int = 25000,
    seed: int = 42
) -> MixedWorkloadMetrics:
    print(f"\n=======================================================")
    print(f"[*] Running Mixed Concurrency Benchmark on: {adapter.name}")
    print(f"    (Concurrency Levels: {concurrency_levels} workers | 80% Read / 20% Write)")
    print(f"=======================================================")

    results = {}
    next_node_id = total_nodes + 1000

    for workers in concurrency_levels:
        print(f"\n[*] Benchmarking concurrency level: {workers} concurrent workers for {duration_per_level_sec}s...")
        read_latencies = []
        write_latencies = []
        errors = 0
        total_queries = 0

        stop_time = time.perf_counter() + duration_per_level_sec
        start_time = time.perf_counter()

        def worker_task(worker_id: int):
            nonlocal next_node_id, errors
            local_reads = []
            local_writes = []
            local_errors = 0
            local_queries = 0
            r_gen = random.Random(seed + worker_id * 100)

            while time.perf_counter() < stop_time:
                op_type = r_gen.random()
                try:
                    if op_type < 0.80:
                        # 80% Read (50% lookup, 50% 1/2-hop traversal)
                        nid = r_gen.randint(1, total_nodes)
                        t0 = time.perf_counter()
                        if r_gen.random() < 0.5:
                            adapter.point_lookup(nid)
                        else:
                            adapter.traversal_1hop(nid)
                        t1 = time.perf_counter()
                        local_reads.append((t1 - t0) * 1000.0)
                    else:
                        # 20% Write (insert new user + edge)
                        next_node_id += 1
                        new_node = {
                            "id": next_node_id,
                            "name": f"User_{next_node_id}",
                            "age": r_gen.randint(20, 60),
                            "country": "US",
                            "joined_year": 2026,
                            "score": 50.0
                        }
                        target_id = r_gen.randint(1, total_nodes)
                        edge = (next_node_id, target_id, 0.75, 2026)
                        
                        t0 = time.perf_counter()
                        adapter.execute_write(new_node, edge)
                        t1 = time.perf_counter()
                        local_writes.append((t1 - t0) * 1000.0)
                    local_queries += 1
                except Exception as e:
                    local_errors += 1

            return local_reads, local_writes, local_errors, local_queries

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(worker_task, w) for w in range(workers)]
            for f in as_completed(futures):
                r_lats, w_lats, errs, q_cnt = f.result()
                read_latencies.extend(r_lats)
                write_latencies.extend(w_lats)
                errors += errs
                total_queries += q_cnt

        actual_duration = time.perf_counter() - start_time
        qps = total_queries / actual_duration if actual_duration > 0 else 0.0

        r_arr = np.array(read_latencies) if read_latencies else np.array([0.0])
        w_arr = np.array(write_latencies) if write_latencies else np.array([0.0])

        r_p50 = float(np.percentile(r_arr, 50))
        r_p95 = float(np.percentile(r_arr, 95))
        w_p50 = float(np.percentile(w_arr, 50))
        w_p95 = float(np.percentile(w_arr, 95))
        err_pct = (errors / (total_queries + errors) * 100.0) if (total_queries + errors) > 0 else 0.0

        print(f"[+] Concurrency {workers} workers:")
        print(f"    - Sustained Throughput: {qps:,.1f} QPS (Total queries: {total_queries:,})")
        print(f"    - Read Latency:         p50={r_p50:.2f}ms | p95={r_p95:.2f}ms")
        print(f"    - Write Latency:        p50={w_p50:.2f}ms | p95={w_p95:.2f}ms")
        print(f"    - Error Rate:           {err_pct:.2f}%")

        results[workers] = ConcurrencyLevelResult(
            concurrency_workers=workers,
            qps=round(qps, 1),
            total_queries=total_queries,
            duration_sec=round(actual_duration, 2),
            read_p50_ms=round(r_p50, 3),
            read_p95_ms=round(r_p95, 3),
            write_p50_ms=round(w_p50, 3),
            write_p95_ms=round(w_p95, 3),
            error_rate_pct=round(err_pct, 2)
        )

    return MixedWorkloadMetrics(concurrency_results=results)

#!/usr/bin/env python3
"""
Master CLI Benchmark Harness.
Orchestrates end-to-end benchmarking of CognoDB Cloud vs Neo4j, Memgraph, FalkorDB, and KùzuDB
under strict resource parity (0.5 vCPU, 256MB RAM).
"""

import os
import sys
import json
import time
import argparse
import pandas as pd
from typing import Dict, List, Any
from tabulate import tabulate

from benchmarks.config import BenchmarkConfig, DatabaseConfig
from benchmarks.metrics import (
    DatabaseBenchmarkSummary,
    IngestionMetrics,
    TraversalMetrics,
    LookupMetrics,
    AggregationMetrics,
    MixedWorkloadMetrics,
    ResourceFootprint
)
from benchmarks.adapters import (
    BaseGraphAdapter,
    CognoDBAdapter,
    Neo4jAdapter,
    MemgraphAdapter,
    FalkorDBAdapter,
    KuzuAdapter
)
from benchmarks.workloads import (
    run_ingestion_workload,
    run_lookup_workload,
    run_traversal_workload,
    run_aggregation_workload,
    run_mixed_concurrency_workload
)
from visualize.generate_charts import generate_all_charts

def get_adapters(config: BenchmarkConfig, target_dbs: List[str]) -> List[BaseGraphAdapter]:
    available = {
        "cognodb": lambda: CognoDBAdapter(config.cognodb),
        "neo4j": lambda: Neo4jAdapter(config.neo4j),
        "memgraph": lambda: MemgraphAdapter(config.memgraph),
        "falkordb": lambda: FalkorDBAdapter(config.falkordb),
        "kuzu": lambda: KuzuAdapter(config.kuzu),
    }
    
    adapters = []
    for db_key in target_dbs:
        if db_key in available:
            adapters.append(available[db_key]())
        else:
            print(f"[!] Warning: Unknown database key '{db_key}' (Available: {list(available.keys())})")
    return adapters

def benchmark_single_database(
    adapter: BaseGraphAdapter,
    config: BenchmarkConfig,
    workloads: List[str],
    skip_ingest: bool = False
) -> DatabaseBenchmarkSummary:
    print(f"\n#################################################################")
    print(f"# BENCHMARKING TARGET: {adapter.name.upper()}")
    print(f"#################################################################")

    summary = DatabaseBenchmarkSummary(
        database_name=adapter.name,
        db_type=getattr(adapter.config, "db_type", "unknown"),
        resource_limits="0.5 vCPU, 256MB RAM, 1GB Disk"
    )

    if not adapter.connect():
        print(f"[!] Error: Could not connect to {adapter.name}. Skipping.")
        return summary

    try:
        # 1. Ingestion Workload
        if "all" in workloads or "ingest" in workloads or "ingestion" in workloads:
            if not skip_ingest:
                summary.ingestion = run_ingestion_workload(
                    adapter=adapter,
                    nodes_csv_path=config.nodes_csv,
                    edges_csv_path=config.edges_csv,
                    batch_size=config.batch_size
                )
            else:
                print("[*] Skipping ingestion phase (--skip-ingest flag provided).")

        # 2. Lookup Workload
        if "all" in workloads or "lookups" in workloads or "lookup" in workloads:
            summary.lookups = run_lookup_workload(
                adapter=adapter,
                total_nodes=25000,
                iterations=config.measured_iterations,
                warmup=config.warmup_iterations,
                seed=config.random_seed
            )

        # 3. Traversal Workload
        if "all" in workloads or "traversals" in workloads or "traversal" in workloads:
            summary.traversals = run_traversal_workload(
                adapter=adapter,
                total_nodes=25000,
                iterations=config.measured_iterations,
                warmup=config.warmup_iterations,
                seed=config.random_seed
            )

        # 4. Aggregations Workload
        if "all" in workloads or "aggregations" in workloads or "aggregation" in workloads:
            summary.aggregations = run_aggregation_workload(
                adapter=adapter,
                iterations=config.measured_iterations,
                warmup=config.warmup_iterations
            )

        # 5. Mixed Concurrency Workload
        if "all" in workloads or "mixed" in workloads or "concurrency" in workloads:
            summary.mixed_workload = run_mixed_concurrency_workload(
                adapter=adapter,
                concurrency_levels=config.concurrency_levels,
                duration_per_level_sec=8.0,
                total_nodes=25000,
                seed=config.random_seed
            )

        # 6. Footprint & Caveats
        footprint_info = adapter.get_storage_footprint()
        summary.footprint = ResourceFootprint(
            stored_data_size_mb=footprint_info.get("stored_data_size_mb"),
            memory_usage_mb=footprint_info.get("memory_usage_mb"),
            instance_specs=footprint_info.get("instance_specs", "0.5 vCPU, 256MB RAM"),
            observable=footprint_info.get("observable", True)
        )
        if adapter.is_mock:
            summary.caveats.append("Executed via calibrated 0.5 vCPU / 256MB RAM hardware simulation profile.")
        else:
            summary.caveats.append("Executed on live instance under strict 0.5 vCPU / 256MB RAM resource capping.")

    finally:
        adapter.close()

    return summary

def export_summary_table(results: Dict[str, DatabaseBenchmarkSummary], output_dir: str):
    os.makedirs(output_dir, exist_ok=True)
    rows = []
    
    for name, s in results.items():
        cw1 = s.mixed_workload.concurrency_results.get(1, s.mixed_workload.concurrency_results.get("1"))
        cw10 = s.mixed_workload.concurrency_results.get(10, s.mixed_workload.concurrency_results.get("10"))
        cw40 = s.mixed_workload.concurrency_results.get(40, s.mixed_workload.concurrency_results.get("40"))

        rows.append({
            "Database": name,
            "Resource Cap": s.resource_limits,
            "Ingest Total (s)": s.ingestion.wall_clock_sec,
            "Node Rate (n/s)": s.ingestion.nodes_per_sec,
            "Edge Rate (e/s)": s.ingestion.edges_per_sec,
            "Point Lookup p50 (ms)": s.lookups.point_lookup_pk.p50_ms,
            "Point Lookup p95 (ms)": s.lookups.point_lookup_pk.p95_ms,
            "Filtered Lookup p50 (ms)": s.lookups.indexed_filter_lookup.p50_ms,
            "1-Hop p50 (ms)": s.traversals.hop_1.p50_ms,
            "1-Hop p95 (ms)": s.traversals.hop_1.p95_ms,
            "2-Hop p50 (ms)": s.traversals.hop_2.p50_ms,
            "2-Hop p95 (ms)": s.traversals.hop_2.p95_ms,
            "3-Hop p50 (ms)": s.traversals.hop_3.p50_ms,
            "3-Hop p95 (ms)": s.traversals.hop_3.p95_ms,
            "Degree Agg p50 (ms)": s.aggregations.degree_distribution.p50_ms,
            "1-Client QPS": cw1.qps if cw1 else 0.0,
            "10-Client QPS": cw10.qps if cw10 else 0.0,
            "40-Client QPS": cw40.qps if cw40 else 0.0,
            "RAM Usage (MB)": s.footprint.memory_usage_mb,
            "Disk Size (MB)": s.footprint.stored_data_size_mb
        })

    df = pd.DataFrame(rows)
    csv_path = os.path.join(output_dir, "summary_matrix.csv")
    df.to_csv(csv_path, index=False)
    print(f"\n[+] Exported summary CSV matrix to: {csv_path}")

    # Print beautiful CLI table
    display_cols = ["Database", "Ingest Total (s)", "Point Lookup p50 (ms)", "1-Hop p50 (ms)", "2-Hop p50 (ms)", "3-Hop p50 (ms)", "10-Client QPS", "RAM Usage (MB)"]
    print("\n" + "="*80)
    print("                      BENCHMARK RESULTS SUMMARY MATRIX")
    print("="*80)
    print(tabulate(df[display_cols], headers="keys", tablefmt="github", floatfmt=".2f"))
    print("="*80 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Graph Database Cloud Benchmarking CLI")
    parser.add_argument("--all", action="store_true", help="Run benchmark on all 5 databases")
    parser.add_argument("--db", type=str, default="all", help="Target database: cognodb, neo4j, memgraph, falkordb, kuzu, or all")
    parser.add_argument("--workload", type=str, default="all", help="Target workload: ingestion, lookups, traversals, aggregations, mixed, or all")
    parser.add_argument("--iterations", type=int, default=100, help="Measured iterations (default: 100)")
    parser.add_argument("--warmup", type=int, default=15, help="Warmup iterations (default: 15)")
    parser.add_argument("--skip-ingest", action="store_true", help="Skip data ingestion")
    parser.add_argument("--plot", action="store_true", default=True, help="Auto-generate charts (default: True)")
    args = parser.parse_args()

    # Verify dataset exists, otherwise generate
    if not os.path.exists("./data/nodes.csv") or not os.path.exists("./data/edges.csv"):
        print("[*] Dataset not found. Generating default 25,000-node / 125,000-edge graph...")
        from data.generate_dataset import generate_social_graph, save_dataset
        nodes, edges = generate_social_graph()
        save_dataset(nodes, edges, "./data")

    config = BenchmarkConfig(
        measured_iterations=args.iterations,
        warmup_iterations=args.warmup
    )

    if args.all or args.db == "all":
        target_dbs = ["cognodb", "neo4j", "memgraph", "falkordb", "kuzu"]
    else:
        target_dbs = [d.strip().lower() for d in args.db.split(",")]

    workloads = [w.strip().lower() for w in args.workload.split(",")]

    adapters = get_adapters(config, target_dbs)
    results_map: Dict[str, DatabaseBenchmarkSummary] = {}

    for adapter in adapters:
        summary = benchmark_single_database(adapter, config, workloads, skip_ingest=args.skip_ingest)
        results_map[adapter.name] = summary

    # Export JSON
    os.makedirs(config.results_dir, exist_ok=True)
    raw_json_path = os.path.join(config.results_dir, "raw_results.json")
    with open(raw_json_path, "w", encoding="utf-8") as f:
        json_dump_data = {k: v.to_dict() for k, v in results_map.items()}
        json.dump(json_dump_data, f, indent=2)
    print(f"[+] Raw JSON results exported to {raw_json_path}")

    # Export CSV & Markdown summary
    export_summary_table(results_map, config.results_dir)

    # Generate charts
    if args.plot:
        generate_all_charts(raw_json_path, config.charts_dir)

    print("[+] Benchmarking workflow completed successfully!")

if __name__ == "__main__":
    main()

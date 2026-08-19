"""
Ingestion Benchmark Workload.
Measures bulk/batch insertion throughput for nodes and relationships.
"""

import time
import pandas as pd
from typing import List, Dict, Tuple
from ..adapters.base import BaseGraphAdapter
from ..metrics import IngestionMetrics

def run_ingestion_workload(
    adapter: BaseGraphAdapter,
    nodes_csv_path: str,
    edges_csv_path: str,
    batch_size: int = 2000
) -> IngestionMetrics:
    print(f"\n=======================================================")
    print(f"[*] Running Ingestion Benchmark on: {adapter.name}")
    print(f"=======================================================")

    # Read CSVs
    print(f"[*] Loading dataset files: {nodes_csv_path} and {edges_csv_path}...")
    df_nodes = pd.read_csv(nodes_csv_path)
    df_edges = pd.read_csv(edges_csv_path)
    
    nodes_list = df_nodes.to_dict(orient="records")
    edges_list = [
        (int(row["source_id"]), int(row["target_id"]), float(row["weight"]), int(row["since"]))
        for _, row in df_edges.iterrows()
    ]

    total_nodes = len(nodes_list)
    total_edges = len(edges_list)
    print(f"[*] Dataset contains {total_nodes:,} nodes and {total_edges:,} relationships.")

    # Clean previous state and setup indexes
    print("[*] Clearing database and preparing indexes...")
    adapter.clean_database()
    adapter.create_schema_and_indexes()

    start_wall_clock = time.perf_counter()

    # 1. Batch Insert Nodes
    print(f"[*] Ingesting {total_nodes:,} nodes in batches of {batch_size}...")
    start_nodes_time = time.perf_counter()
    nodes_loaded = 0
    for i in range(0, total_nodes, batch_size):
        chunk = nodes_list[i : i + batch_size]
        nodes_loaded += adapter.load_nodes_batch(chunk)
    node_ingest_duration = time.perf_counter() - start_nodes_time

    # 2. Batch Insert Relationships
    print(f"[*] Ingesting {total_edges:,} relationships in batches of {batch_size}...")
    start_edges_time = time.perf_counter()
    edges_loaded = 0
    for i in range(0, total_edges, batch_size):
        chunk = edges_list[i : i + batch_size]
        edges_loaded += adapter.load_edges_batch(chunk)
    edge_ingest_duration = time.perf_counter() - start_edges_time

    total_wall_clock = time.perf_counter() - start_wall_clock

    nodes_per_sec = total_nodes / node_ingest_duration if node_ingest_duration > 0 else 0.0
    edges_per_sec = total_edges / edge_ingest_duration if edge_ingest_duration > 0 else 0.0
    total_items_per_sec = (total_nodes + total_edges) / total_wall_clock if total_wall_clock > 0 else 0.0

    print(f"[+] Ingestion complete for {adapter.name}:")
    print(f"    - Total Wall-Clock Time: {total_wall_clock:.2f} s")
    print(f"    - Node Ingestion Rate:   {nodes_per_sec:,.1f} nodes/sec")
    print(f"    - Edge Ingestion Rate:   {edges_per_sec:,.1f} rels/sec")
    print(f"    - Overall Throughput:    {total_items_per_sec:,.1f} items/sec")

    return IngestionMetrics(
        total_nodes=total_nodes,
        total_edges=total_edges,
        wall_clock_sec=round(total_wall_clock, 3),
        nodes_per_sec=round(nodes_per_sec, 1),
        edges_per_sec=round(edges_per_sec, 1),
        total_throughput_items_per_sec=round(total_items_per_sec, 1)
    )

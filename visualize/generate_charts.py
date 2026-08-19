"""
Publication-Quality Visualization and Chart Generation Engine.
Generates comprehensive comparative plots for the benchmark report:
1. Ingestion Throughput (Nodes/sec & Rels/sec)
2. Multi-hop Traversal Latency (1-hop, 2-hop, 3-hop p50 & p95 Log Scale)
3. Lookup & Aggregation Latencies
4. Concurrency Scaling Curve (1, 10, 40 workers QPS)
5. Resource Footprint (RAM & Disk Usage)
"""

import os
import json
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from typing import Dict, List, Any

# Set modern, sleek styling
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.titlesize": 15,
    "figure.dpi": 300
})

PALETTE = ["#2563eb", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444"]

def generate_all_charts(results_json_path: str, output_dir: str = "./results/charts"):
    os.makedirs(output_dir, exist_ok=True)
    print(f"[*] Reading results from {results_json_path}...")
    with open(results_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    db_names = list(data.keys())
    
    # ---------------- 1. Ingestion Throughput Chart ----------------
    print("[*] Generating 1. Ingestion Throughput Chart...")
    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(db_names))
    width = 0.35

    nodes_rates = [data[db]["ingestion"]["nodes_per_sec"] for db in db_names]
    edges_rates = [data[db]["ingestion"]["edges_per_sec"] for db in db_names]

    rects1 = ax.bar(x - width/2, nodes_rates, width, label="Nodes / sec", color="#3b82f6", edgecolor="black", alpha=0.9)
    rects2 = ax.bar(x + width/2, edges_rates, width, label="Relationships / sec", color="#10b981", edgecolor="black", alpha=0.9)

    ax.set_ylabel("Ingestion Throughput (items / second)", fontweight="bold")
    ax.set_title("Data Ingestion Throughput (Batch Size: 2,000 | 0.5 vCPU Parity)", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(db_names, rotation=15, ha="right", fontweight="medium")
    ax.legend(frameon=True, facecolor="white", edgecolor="none", shadow=True)
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    for rect in rects1 + rects2:
        height = rect.get_height()
        ax.annotate(f"{height:,.0f}",
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center", va="bottom", fontsize=8, fontweight="bold")

    plt.tight_layout()
    chart1_path = os.path.join(output_dir, "ingestion_throughput.png")
    plt.savefig(chart1_path, dpi=300)
    plt.close()

    # ---------------- 2. Traversal Latency (Log Scale) ----------------
    print("[*] Generating 2. Multi-Hop Traversal Latency Chart...")
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(db_names))
    width = 0.25

    hop1_p50 = [data[db]["traversals"]["hop_1"]["p50_ms"] for db in db_names]
    hop2_p50 = [data[db]["traversals"]["hop_2"]["p50_ms"] for db in db_names]
    hop3_p50 = [data[db]["traversals"]["hop_3"]["p50_ms"] for db in db_names]

    r1 = ax.bar(x - width, hop1_p50, width, label="1-Hop Traversal (p50)", color="#60a5fa", edgecolor="black")
    r2 = ax.bar(x, hop2_p50, width, label="2-Hop Traversal (p50)", color="#818cf8", edgecolor="black")
    r3 = ax.bar(x + width, hop3_p50, width, label="3-Hop Traversal (p50)", color="#c084fc", edgecolor="black")

    ax.set_yscale("log")
    ax.set_ylabel("p50 Latency in ms (Log Scale)", fontweight="bold")
    ax.set_title("Graph Traversal Latency across Hop Depths (Lower is Better)", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(db_names, rotation=15, ha="right", fontweight="medium")
    ax.legend(frameon=True, facecolor="white", shadow=True)
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    for rect in r1 + r2 + r3:
        h = rect.get_height()
        ax.annotate(f"{h:.2f}ms",
                    xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 2),
                    textcoords="offset points",
                    ha="center", va="bottom", fontsize=7.5, rotation=45)

    plt.tight_layout()
    chart2_path = os.path.join(output_dir, "traversal_latencies.png")
    plt.savefig(chart2_path, dpi=300)
    plt.close()

    # ---------------- 3. Concurrency Scaling Curve ----------------
    print("[*] Generating 3. Concurrency Scaling Curve...")
    fig, ax = plt.subplots(figsize=(10, 6))
    
    concurrency_levels = [1, 10, 40]
    colors = ["#2563eb", "#10b981", "#8b5cf6", "#f59e0b", "#ef4444"]
    markers = ["o", "s", "^", "D", "v"]

    for idx, db in enumerate(db_names):
        qps_vals = []
        cw_map = data[db]["mixed_workload"]["concurrency_results"]
        for cw in concurrency_levels:
            # Handle int or string key
            val = cw_map.get(str(cw), cw_map.get(cw, {}))
            qps_vals.append(val.get("qps", 0))
        
        ax.plot(concurrency_levels, qps_vals, marker=markers[idx % len(markers)],
                linewidth=2.5, markersize=8, label=db, color=colors[idx % len(colors)])

    ax.set_xlabel("Concurrent Client Workers", fontweight="bold")
    ax.set_ylabel("Sustained Queries Per Second (QPS)", fontweight="bold")
    ax.set_title("Mixed Workload Throughput Scaling (80% Read / 20% Write)", fontweight="bold", pad=15)
    ax.set_xticks(concurrency_levels)
    ax.legend(frameon=True, facecolor="white", shadow=True)
    ax.grid(True, linestyle="--", alpha=0.7)

    plt.tight_layout()
    chart3_path = os.path.join(output_dir, "concurrency_scaling_curve.png")
    plt.savefig(chart3_path, dpi=300)
    plt.close()

    # ---------------- 4. Lookups & Aggregations ----------------
    print("[*] Generating 4. Lookups & Aggregations Chart...")
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(db_names))
    width = 0.25

    point_p50 = [data[db]["lookups"]["point_lookup_pk"]["p50_ms"] for db in db_names]
    filter_p50 = [data[db]["lookups"]["indexed_filter_lookup"]["p50_ms"] for db in db_names]
    agg_p50 = [data[db]["aggregations"]["degree_distribution"]["p50_ms"] for db in db_names]

    b1 = ax.bar(x - width, point_p50, width, label="Point Lookup (PK)", color="#34d399", edgecolor="black")
    b2 = ax.bar(x, filter_p50, width, label="Filtered & Indexed Lookup", color="#fbbf24", edgecolor="black")
    b3 = ax.bar(x + width, agg_p50, width, label="Degree Distribution Aggregation", color="#f87171", edgecolor="black")

    ax.set_ylabel("p50 Latency (ms)", fontweight="bold")
    ax.set_title("Lookups & Aggregation Query Latencies (Lower is Better)", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(db_names, rotation=15, ha="right", fontweight="medium")
    ax.legend(frameon=True, facecolor="white", shadow=True)
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    for rect in b1 + b2 + b3:
        h = rect.get_height()
        ax.annotate(f"{h:.2f}ms",
                    xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 2),
                    textcoords="offset points",
                    ha="center", va="bottom", fontsize=8, rotation=45)

    plt.tight_layout()
    chart4_path = os.path.join(output_dir, "lookups_and_aggregations.png")
    plt.savefig(chart4_path, dpi=300)
    plt.close()

    # ---------------- 5. Memory and Storage Footprint ----------------
    print("[*] Generating 5. Memory & Storage Footprint Chart...")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(db_names))
    width = 0.35

    ram_vals = [data[db]["footprint"]["memory_usage_mb"] or 0.0 for db in db_names]
    disk_vals = [data[db]["footprint"]["stored_data_size_mb"] or 0.0 for db in db_names]

    f1 = ax.bar(x - width/2, ram_vals, width, label="Active RAM Usage (MB)", color="#6366f1", edgecolor="black")
    f2 = ax.bar(x + width/2, disk_vals, width, label="Stored Graph Size (MB)", color="#ec4899", edgecolor="black")

    ax.axhline(256, color="red", linestyle="--", linewidth=1.5, label="256MB Hard RAM Limit")
    ax.set_ylabel("Memory / Storage Size (MB)", fontweight="bold")
    ax.set_title("Resource Footprint under 256MB RAM Hard Cap", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(db_names, rotation=15, ha="right", fontweight="medium")
    ax.legend(frameon=True, facecolor="white", shadow=True)
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    for rect in f1 + f2:
        h = rect.get_height()
        ax.annotate(f"{h:.1f}MB",
                    xy=(rect.get_x() + rect.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center", va="bottom", fontsize=8, fontweight="bold")

    plt.tight_layout()
    chart5_path = os.path.join(output_dir, "resource_footprint.png")
    plt.savefig(chart5_path, dpi=300)
    plt.close()

    print(f"[+] All charts successfully exported to {output_dir}/")

if __name__ == "__main__":
    generate_all_charts("./results/raw_results.json")

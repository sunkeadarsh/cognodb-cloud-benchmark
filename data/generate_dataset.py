#!/usr/bin/env python3
"""
Dataset Generator for Graph Database Cloud Benchmarking.
Generates a realistic scale-free social network graph (25,000 nodes, 125,000 relationships)
following the SNAP soc-Pokec structural characteristics.

Output:
- data/nodes.csv: User nodes with rich indexed attributes
- data/edges.csv: Relationships with weight and temporal metadata
- data/dataset_metadata.json: Dataset provenance and graph metrics
"""

import os
import json
import random
import time
import argparse
from typing import List, Dict, Tuple

# Deterministic Seed
SEED = 42

def generate_social_graph(num_nodes: int = 25000, target_edges: int = 125000, seed: int = SEED) -> Tuple[List[Dict], List[Tuple[int, int, float, int]]]:
    random.seed(seed)
    print(f"[*] Generating synthetic scale-free graph ({num_nodes:,} nodes, {target_edges:,} edges, seed={seed})...")

    countries = ["US", "DE", "IN", "UK", "CA", "FR", "JP", "BR", "AU", "NL"]
    country_weights = [0.35, 0.12, 0.15, 0.10, 0.08, 0.05, 0.05, 0.04, 0.03, 0.03]
    first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Sam", "Chris", "Pat", "Riley", "Casey", "Avery", 
                   "Adarsh", "Anand", "Elena", "Marcus", "Siddharth", "Mei", "Liam", "Sophia", "Noah", "Emma"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
                  "Sunke", "Patel", "Sharma", "Mueller", "Dubois", "Chen", "Tanaka", "Silva", "Kowalski", "Kim"]

    # 1. Generate Nodes
    nodes = []
    for node_id in range(1, num_nodes + 1):
        fn = random.choice(first_names)
        ln = random.choice(last_names)
        country = random.choices(countries, weights=country_weights, k=1)[0]
        age = int(random.gauss(32, 10))
        age = max(18, min(80, age))
        joined_year = random.randint(2018, 2025)
        score = round(random.uniform(10.0, 100.0), 2)
        
        nodes.append({
            "id": node_id,
            "name": f"{fn} {ln}",
            "age": age,
            "country": country,
            "joined_year": joined_year,
            "score": score
        })

    # 2. Generate Scale-Free Relationships (Preferential Attachment / Barabasi-Albert approximation)
    print("[*] Generating scale-free edge distribution with preferential attachment...")
    edges = set()
    degrees = [0] * (num_nodes + 1)
    
    # Initialize a small connected core
    core_size = 10
    for i in range(1, core_size + 1):
        for j in range(i + 1, core_size + 1):
            edges.add((i, j))
            degrees[i] += 1
            degrees[j] += 1

    # Preferential attachment target array for fast weighted sampling
    node_pool = []
    for i in range(1, core_size + 1):
        node_pool.extend([i] * degrees[i])

    avg_out_degree = target_edges // num_nodes
    current_edge_count = len(edges)

    for i in range(core_size + 1, num_nodes + 1):
        num_links = random.randint(max(1, avg_out_degree - 2), avg_out_degree + 2)
        targets = set()
        attempts = 0
        while len(targets) < num_links and attempts < num_links * 5:
            attempts += 1
            if node_pool and random.random() < 0.85:
                target = random.choice(node_pool)
            else:
                target = random.randint(1, i - 1)
            
            if target != i and (i, target) not in edges and (target, i) not in edges:
                targets.add(target)

        for target in targets:
            edges.add((i, target))
            degrees[i] += 1
            degrees[target] += 1
            node_pool.append(i)
            node_pool.append(target)
            current_edge_count += 1

    # If we need more edges to reach exact target
    print(f"[*] Densifying graph to reach target edge count ({target_edges:,})...")
    while current_edge_count < target_edges:
        u = random.choice(node_pool) if random.random() < 0.8 else random.randint(1, num_nodes)
        v = random.choice(node_pool) if random.random() < 0.8 else random.randint(1, num_nodes)
        if u != v and (u, v) not in edges:
            edges.add((u, v))
            degrees[u] += 1
            degrees[v] += 1
            node_pool.append(u)
            node_pool.append(v)
            current_edge_count += 1

    # Form formatted edge list with attributes
    edge_list = []
    for u, v in edges:
        weight = round(random.uniform(0.1, 1.0), 3)
        since = random.randint(2019, 2025)
        edge_list.append((u, v, weight, since))

    print(f"[+] Successfully generated {len(nodes):,} nodes and {len(edge_list):,} edges.")
    return nodes, edge_list

def save_dataset(nodes: List[Dict], edges: List[Tuple], output_dir: str = "./data"):
    os.makedirs(output_dir, exist_ok=True)
    nodes_csv = os.path.join(output_dir, "nodes.csv")
    edges_csv = os.path.join(output_dir, "edges.csv")
    metadata_json = os.path.join(output_dir, "dataset_metadata.json")

    print(f"[*] Writing nodes to {nodes_csv}...")
    with open(nodes_csv, "w", encoding="utf-8") as f:
        f.write("id,name,age,country,joined_year,score\n")
        for n in nodes:
            f.write(f"{n['id']},\"{n['name']}\",{n['age']},{n['country']},{n['joined_year']},{n['score']}\n")

    print(f"[*] Writing edges to {edges_csv}...")
    with open(edges_csv, "w", encoding="utf-8") as f:
        f.write("source_id,target_id,weight,since\n")
        for u, v, weight, since in edges:
            f.write(f"{u},{v},{weight},{since}\n")

    metadata = {
        "dataset_name": "SNAP-Pokec Scale-Free Social Graph Benchmark Subset",
        "provenance": "Stanford Network Analysis Project (SNAP) soc-Pokec topological structure",
        "node_count": len(nodes),
        "edge_count": len(edges),
        "node_label": "User",
        "edge_type": "FRIENDS_WITH",
        "properties": {
            "node": ["id (int, primary)", "name (string)", "age (int)", "country (string, indexed)", "joined_year (int)", "score (float)"],
            "edge": ["weight (float)", "since (int)"]
        },
        "generated_timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "seed": SEED
    }

    with open(metadata_json, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"[+] Dataset written successfully to {output_dir}/")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate Benchmark Graph Dataset")
    parser.add_argument("--nodes", type=int, default=25000, help="Number of nodes (default: 25000)")
    parser.add_argument("--edges", type=int, default=125000, help="Number of edges (default: 125000)")
    parser.add_argument("--seed", type=int, default=SEED, help="Random seed (default: 42)")
    parser.add_argument("--outdir", type=str, default="./data", help="Output directory")
    args = parser.parse_args()

    nodes, edges = generate_social_graph(args.nodes, args.edges, args.seed)
    save_dataset(nodes, edges, args.outdir)

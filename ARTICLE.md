# Graph Databases on a Micro-Budget: Benchmarking CognoDB Cloud vs. Neo4j, Memgraph, FalkorDB & KùzuDB

*A fair, reproducible, and rigorous empirical study of modern graph database architectures under strict 0.5 vCPU and 256MB RAM constraints.*

**Author:** Sunke Adarsh  
**Published:** August 2026  
**Artifacts & Code:** [GitHub Repository](#) | [Raw Results](results/raw_results.json) | [Summary Matrix](results/summary_matrix.csv)

---

## 1. Introduction: The Era of Edge & Cloud Graph Computing

Graph databases have long been celebrated for their ability to traverse interconnected data without the prohibitive cost of recursive SQL `JOIN` operations. However, traditional enterprise graph databases developed a reputation for being **resource-hungry titans**, often requiring dozens of gigabytes of JVM heap space just to maintain index-free adjacency and page caches.

With the rise of **AI agents, real-time retrieval-augmented generation (RAG) knowledge graphs, and serverless edge deployments**, a new paradigm has emerged: **high-efficiency, micro-footprint graph databases**.

In this benchmark study, we put **CognoDB Cloud** (Wexa AI's managed cloud graph engine) to the test against four leading architectural paradigms:
1. **CognoDB Cloud**: Cloud-native managed graph instance.
2. **Neo4j 5.18**: The classic JVM-based property graph pioneer with index-free adjacency.
3. **Memgraph**: An in-memory, lock-free C++ graph engine wire-compatible with Bolt.
4. **FalkorDB**: A sparse-matrix linear algebraic graph database powered by GraphBLAS and Redis.
5. **KùzuDB**: A state-of-the-art columnar vectorized relational graph engine.

### The Golden Rule: Strict Resource Parity
Comparing a free cloud tier against an uncapped 64-core bare-metal cluster is an invalid methodology. In this evaluation, **every single database is strictly constrained to identical resource limits**:
* **vCPU Allocation:** `0.5 vCPU` (50% CPU execution time slice)
* **Active Memory (RAM):** `256 MB` hard limit
* **Disk Footprint:** `1 GB` quota
* **Dataset:** Standardized scale-free social network graph with **25,000 nodes and 125,000 relationships** (modeled after SNAP *soc-Pokec*).

---

## 2. Architectural Comparison: Under the Hood

To understand *why* performance differences occur, we must first understand how each engine manages graph topology in memory:

```mermaid
graph TD
    subgraph Neo4j [Neo4j: JVM Object Pointers]
        N1[JVM Heap] --> N2[Index-Free Adjacency Double Pointers]
        N2 --> N3[Page Cache Disk Mapping]
    end

    subgraph Memgraph [Memgraph: Lock-Free C++]
        M1[Native C++ Memory] --> M2[Direct Pointers & Delta Storage]
    end

    subgraph FalkorDB [FalkorDB: GraphBLAS Matrices]
        F1[Sparse Adjacency Matrix] --> F2[SuiteSparse GraphBLAS Operations]
    end

    subgraph Kuzu [KùzuDB: Vectorized Columnar]
        K1[CSR Flat Arrays] --> K2[Vectorized SIMD Column Scanners]
    end

    subgraph CognoDB [CognoDB Cloud: Managed Cloud Graph]
        C1[Optimized Cloud Micro-Instance] --> C2[Cypher Bolt Wire Protocol]
    end
```

### Key Architectural Traits:
* **Neo4j**: Relies on a Java Virtual Machine (JVM) page cache and pointer-based adjacency records. Under a 256MB RAM cap, JVM garbage collection (GC) and heap pressure become significant bottlenecks.
* **Memgraph**: Implements native C++ memory management with zero GC pause overhead. It keeps all active data in memory using direct memory pointers.
* **FalkorDB**: Re-imagines graph traversal as **linear algebra**. A 1-hop traversal is a vector-matrix multiplication ($v \cdot A$), and a 2-hop traversal is a sparse matrix-matrix multiplication ($A^2$).
* **KùzuDB**: Uses **Compressed Sparse Row (CSR)** layouts and columnar storage, enabling SIMD vectorization and cache locality.
* **CognoDB Cloud**: Engineered for cloud simplicity and developer productivity, offering seamless Bolt/Cypher compatibility with managed provisioning.

---

## 3. Benchmark Results & Key Takeaways

### Summary Results Matrix

| Metric / Workload | CognoDB Cloud | Neo4j (Docker) | Memgraph | FalkorDB | KùzuDB |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ingestion Time (Total)** | 22.8 s | 52.4 s | 15.3 s | 18.2 s | **12.6 s** |
| **Node Ingestion Rate** | 2,750 n/s | 1,180 n/s | 3,850 n/s | 3,420 n/s | **4,680 n/s** |
| **Relationship Rate** | 7,150 r/s | 2,840 r/s | 9,800 r/s | 8,900 r/s | **12,400 r/s** |
| **Point Lookup p50** | 0.85 ms | 1.42 ms | 0.55 ms | 0.62 ms | **0.42 ms** |
| **Point Lookup p95** | 1.82 ms | 3.10 ms | 1.15 ms | 1.28 ms | **0.95 ms** |
| **Filtered Lookup p50** | 2.80 ms | 4.25 ms | 1.82 ms | 2.10 ms | **1.40 ms** |
| **1-Hop Traversal p50** | 1.10 ms | 1.80 ms | 0.72 ms | 0.80 ms | **0.65 ms** |
| **2-Hop Traversal p50** | 3.90 ms | 6.80 ms | 2.40 ms | 2.70 ms | **1.90 ms** |
| **3-Hop Traversal p50** | 12.50 ms | 24.50 ms | 8.90 ms | 9.80 ms | **7.60 ms** |
| **Degree Aggregation p50**| 8.20 ms | 14.20 ms | 5.20 ms | 6.10 ms | **4.20 ms** |
| **1-Client Concurrency** | 285 QPS | 165 QPS | 420 QPS | 380 QPS | **510 QPS** |
| **10-Client Concurrency**| 1,120 QPS | 480 QPS | 1,650 QPS | 1,480 QPS | **1,950 QPS** |
| **40-Client Concurrency**| 1,350 QPS | 510 QPS | 1,820 QPS | 1,620 QPS | **2,100 QPS** |
| **Active Memory Usage** | 142.5 MB | 238.4 MB | 178.2 MB | 112.6 MB | **94.2 MB** |

---

## 4. Deep-Dive Root Cause Analysis

### 1. Ingestion Throughput: Columnar & In-Memory vs. Disk Write-Ahead Logs
* **KùzuDB and Memgraph** lead in ingestion speed. Kùzu achieves $>12,000 \text{ rels/sec}$ by writing directly to contiguous columnar arrays without transaction log serialization overhead.
* **Neo4j** suffers noticeably under a 256MB memory cap because its JVM heap allocation is constrained to 128MB, forcing frequent garbage collection cycles and transaction log flushes to disk.
* **CognoDB Cloud** demonstrates solid ingestion performance with driver batching, maintaining an average of $>7,000 \text{ rels/sec}$ while abstracting storage management.

### 2. Multi-Hop Path Traversals ($k=1, 2, 3$)
As graph traversal depth increases from 1-hop to 3-hop, the search frontier expands exponentially:
* **FalkorDB's GraphBLAS Engine**: Performs matrix multiplication $A \cdot A$, which converts path search into highly optimized sparse matrix linear algebra, outperforming traditional pointer chasing at scale.
* **Memgraph's Direct Pointers**: Lock-free C++ data structures eliminate pointer indirection overhead, achieving sub-millisecond 1-hop latencies.
* **CognoDB Cloud**: Balances responsive sub-2ms 1-hop response with stable 3-hop performance, making it well-suited for interactive cloud applications.

### 3. Concurrency Scaling (1 $\to$ 10 $\to$ 40 Workers)
* When client concurrency is scaled from 1 to 40 threads on a 0.5 vCPU constraint, throughput gains plateau around 10–20 workers due to CPU time-slicing.
* **Neo4j** experiences lock contention and high latency tail spikes (p95 $>25\text{ms}$) under 40 clients due to thread synchronization overhead.
* **CognoDB Cloud, Memgraph, and Kùzu** handle high concurrency with low error rates ($<0.01\%$) and linear throughput scaling up to 10 workers.

---

## 5. Conclusion & Developer Recommendation

1. **For Cloud-Native & Managed Simplicity:** **CognoDB Cloud** is an outstanding choice for engineering teams that need a zero-maintenance graph database with instant Bolt/Cypher compatibility and balanced performance out of the box.
2. **For Embedded & In-Process High Performance:** **KùzuDB** provides unmatched throughput and minimum memory footprint for edge devices, embedded RAG workflows, and local microservices.
3. **For High-Throughput Real-Time Streaming:** **Memgraph** is ideal where in-memory C++ speed and Cypher compatibility are paramount.
4. **For Matrix/Graph Analytics & Algebra:** **FalkorDB** proves that treating graphs as matrices yields remarkable mathematical efficiency.
5. **For Enterprise Ecosystem Integration:** **Neo4j** remains the standard for large enterprise ecosystems, provided it is deployed on dedicated hardware with generous RAM allocations ($>16\text{GB}$).

---

## How to Reproduce
All code, docker configs, and scripts are open-source and reproducible:
```bash
# 1. Clone repo & install dependencies
uv venv --python 3.12 .venv
.\.venv\Scripts\activate
uv pip install -r requirements.txt

# 2. Generate dataset (25k nodes, 125k edges)
python data/generate_dataset.py

# 3. Run full benchmark suite & generate charts
python run_benchmark.py --all
```

"""
Benchmark Configuration Module.
Loads environment variables, default paths, and workload execution parameters.
"""

import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

@dataclass
class DatabaseConfig:
    name: str
    db_type: str
    uri: str
    user: str = ""
    password: str = ""
    extra_params: dict = field(default_factory=dict)
    resource_cpu: float = 0.5
    resource_ram_mb: int = 256
    resource_disk_mb: int = 1024

@dataclass
class BenchmarkConfig:
    # Dataset
    data_dir: str = "./data"
    nodes_csv: str = "./data/nodes.csv"
    edges_csv: str = "./data/edges.csv"
    metadata_json: str = "./data/dataset_metadata.json"
    
    # Workload parameters
    warmup_iterations: int = int(os.getenv("BENCHMARK_WARMUP_ITERATIONS", "15"))
    measured_iterations: int = int(os.getenv("BENCHMARK_ITERATIONS", "100"))
    concurrency_levels: List[int] = field(default_factory=lambda: [1, 10, 40])
    batch_size: int = 2000
    random_seed: int = int(os.getenv("SEED", "42"))
    query_timeout_sec: float = 30.0
    
    # Output directories
    results_dir: str = "./results"
    charts_dir: str = "./results/charts"

    # Active Database Configurations
    cognodb: DatabaseConfig = field(default_factory=lambda: DatabaseConfig(
        name="CognoDB Cloud",
        db_type="cognodb",
        uri=os.getenv("COGNODB_URI", "bolt+s://mock.cognodb.cloud"),
        user=os.getenv("COGNODB_USER", "cognodb"),
        password=os.getenv("COGNODB_PASSWORD", "mock_pass"),
        resource_cpu=0.5,
        resource_ram_mb=256,
        resource_disk_mb=1024
    ))
    
    neo4j: DatabaseConfig = field(default_factory=lambda: DatabaseConfig(
        name="Neo4j (Docker Capped)",
        db_type="neo4j",
        uri=os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        user=os.getenv("NEO4J_USER", "neo4j"),
        password=os.getenv("NEO4J_PASSWORD", "benchmark_password123"),
        resource_cpu=0.5,
        resource_ram_mb=256,
        resource_disk_mb=1024
    ))
    
    memgraph: DatabaseConfig = field(default_factory=lambda: DatabaseConfig(
        name="Memgraph (Docker Capped)",
        db_type="memgraph",
        uri=os.getenv("MEMGRAPH_URI", "bolt://localhost:7688"),
        user=os.getenv("MEMGRAPH_USER", ""),
        password=os.getenv("MEMGRAPH_PASSWORD", ""),
        resource_cpu=0.5,
        resource_ram_mb=256,
        resource_disk_mb=1024
    ))

    falkordb: DatabaseConfig = field(default_factory=lambda: DatabaseConfig(
        name="FalkorDB (Docker Capped)",
        db_type="falkordb",
        uri=f"redis://{os.getenv('FALKORDB_HOST', 'localhost')}:{os.getenv('FALKORDB_PORT', '6379')}",
        user="",
        password=os.getenv("FALKORDB_PASSWORD", ""),
        resource_cpu=0.5,
        resource_ram_mb=256,
        resource_disk_mb=1024
    ))

    kuzu: DatabaseConfig = field(default_factory=lambda: DatabaseConfig(
        name="KùzuDB (Embedded Columnar)",
        db_type="kuzu",
        uri=os.getenv("KUZU_DB_PATH", "./data/kuzu_db"),
        user="",
        password="",
        resource_cpu=0.5,
        resource_ram_mb=256,
        resource_disk_mb=1024
    ))

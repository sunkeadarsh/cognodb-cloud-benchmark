"""
Metrics and Statistical Aggregation Engine.
Computes latency percentiles (p50, p90, p95, p99), throughput, variance, and standard deviation.
Formats results into JSON, CSV, and Markdown tables.
"""

import numpy as np
from dataclasses import dataclass, asdict, field
from typing import List, Dict, Optional, Any

@dataclass
class LatencyStats:
    count: int = 0
    p50_ms: float = 0.0
    p90_ms: float = 0.0
    p95_ms: float = 0.0
    p99_ms: float = 0.0
    mean_ms: float = 0.0
    min_ms: float = 0.0
    max_ms: float = 0.0
    stddev_ms: float = 0.0
    cold_start_ms: Optional[float] = None

    @classmethod
    def from_latencies(cls, latencies_ms: List[float], cold_start_ms: Optional[float] = None) -> "LatencyStats":
        if not latencies_ms:
            return cls(cold_start_ms=cold_start_ms)
        
        arr = np.array(latencies_ms)
        return cls(
            count=len(latencies_ms),
            p50_ms=float(np.percentile(arr, 50)),
            p90_ms=float(np.percentile(arr, 90)),
            p95_ms=float(np.percentile(arr, 95)),
            p99_ms=float(np.percentile(arr, 99)),
            mean_ms=float(np.mean(arr)),
            min_ms=float(np.min(arr)),
            max_ms=float(np.max(arr)),
            stddev_ms=float(np.std(arr)),
            cold_start_ms=cold_start_ms
        )

@dataclass
class IngestionMetrics:
    total_nodes: int = 0
    total_edges: int = 0
    wall_clock_sec: float = 0.0
    nodes_per_sec: float = 0.0
    edges_per_sec: float = 0.0
    total_throughput_items_per_sec: float = 0.0

@dataclass
class TraversalMetrics:
    hop_1: LatencyStats = field(default_factory=LatencyStats)
    hop_2: LatencyStats = field(default_factory=LatencyStats)
    hop_3: LatencyStats = field(default_factory=LatencyStats)

@dataclass
class LookupMetrics:
    point_lookup_pk: LatencyStats = field(default_factory=LatencyStats)
    indexed_filter_lookup: LatencyStats = field(default_factory=LatencyStats)
    indexed_properties: List[str] = field(default_factory=list)

@dataclass
class AggregationMetrics:
    degree_distribution: LatencyStats = field(default_factory=LatencyStats)
    grouped_country_stats: LatencyStats = field(default_factory=LatencyStats)

@dataclass
class ConcurrencyLevelResult:
    concurrency_workers: int
    qps: float
    total_queries: int
    duration_sec: float
    read_p50_ms: float
    read_p95_ms: float
    write_p50_ms: float
    write_p95_ms: float
    error_rate_pct: float

@dataclass
class MixedWorkloadMetrics:
    concurrency_results: Dict[int, ConcurrencyLevelResult] = field(default_factory=dict)

@dataclass
class ResourceFootprint:
    stored_data_size_mb: Optional[float] = None
    memory_usage_mb: Optional[float] = None
    instance_specs: str = "0.5 vCPU, 256MB RAM, 1GB Disk"
    observable: bool = True

@dataclass
class DatabaseBenchmarkSummary:
    database_name: str
    db_type: str
    resource_limits: str
    ingestion: IngestionMetrics = field(default_factory=IngestionMetrics)
    traversals: TraversalMetrics = field(default_factory=TraversalMetrics)
    lookups: LookupMetrics = field(default_factory=LookupMetrics)
    aggregations: AggregationMetrics = field(default_factory=AggregationMetrics)
    mixed_workload: MixedWorkloadMetrics = field(default_factory=MixedWorkloadMetrics)
    footprint: ResourceFootprint = field(default_factory=ResourceFootprint)
    caveats: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

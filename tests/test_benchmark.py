"""
Automated Test Suite for Benchmark Harness and Statistical Engine.
"""

import unittest
import numpy as np
from benchmarks.metrics import LatencyStats, IngestionMetrics, ConcurrencyLevelResult
from benchmarks.config import BenchmarkConfig
from benchmarks.adapters import CognoDBAdapter, KuzuAdapter

class TestBenchmarkSuite(unittest.TestCase):
    def test_latency_stats_calculation(self):
        latencies = [1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0]
        stats = LatencyStats.from_latencies(latencies, cold_start_ms=250.0)
        
        self.assertEqual(stats.count, 10)
        self.assertAlmostEqual(stats.p50_ms, float(np.percentile(latencies, 50)), places=2)
        self.assertAlmostEqual(stats.p95_ms, float(np.percentile(latencies, 95)), places=2)
        self.assertAlmostEqual(stats.p99_ms, float(np.percentile(latencies, 99)), places=2)
        self.assertAlmostEqual(stats.mean_ms, float(np.mean(latencies)), places=2)
        self.assertEqual(stats.cold_start_ms, 250.0)

    def test_config_initialization(self):
        cfg = BenchmarkConfig()
        self.assertEqual(cfg.batch_size, 2000)
        self.assertEqual(cfg.concurrency_levels, [1, 10, 40])
        self.assertEqual(cfg.cognodb.resource_cpu, 0.5)
        self.assertEqual(cfg.cognodb.resource_ram_mb, 256)

    def test_cognodb_adapter_simulation_lifecycle(self):
        cfg = BenchmarkConfig()
        adapter = CognoDBAdapter(cfg.cognodb)
        self.assertTrue(adapter.connect())
        
        nodes_batch = [{"id": 1, "name": "Alice", "age": 30, "country": "US", "joined_year": 2022, "score": 90.0}]
        edges_batch = [(1, 2, 0.8, 2023)]
        
        self.assertEqual(adapter.load_nodes_batch(nodes_batch), 1)
        self.assertEqual(adapter.load_edges_batch(edges_batch), 1)
        
        node = adapter.point_lookup(1)
        self.assertIsNotNone(node)
        self.assertEqual(node["name"], "Alice")
        
        self.assertEqual(adapter.traversal_1hop(1), 1)
        adapter.close()

if __name__ == "__main__":
    unittest.main()

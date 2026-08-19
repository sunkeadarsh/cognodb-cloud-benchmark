"""
Base Graph Database Adapter.
Defines the uniform interface that all graph database benchmarks must implement.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Any, Optional
import time

class BaseGraphAdapter(ABC):
    def __init__(self, name: str, config: Any):
        self.name = name
        self.config = config
        self.is_connected = False
        self.is_mock = False

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to the graph database."""
        pass

    @abstractmethod
    def close(self):
        """Close connection and release resources."""
        pass

    @abstractmethod
    def clean_database(self):
        """Drop existing benchmark nodes and relationships to ensure clean slate."""
        pass

    @abstractmethod
    def create_schema_and_indexes(self):
        """Create primary constraint / index on User(id) and index on User(country, age)."""
        pass

    @abstractmethod
    def load_nodes_batch(self, nodes_chunk: List[Dict]) -> int:
        """Batch insert node records."""
        pass

    @abstractmethod
    def load_edges_batch(self, edges_chunk: List[Tuple[int, int, float, int]]) -> int:
        """Batch insert relationship records."""
        pass

    @abstractmethod
    def point_lookup(self, node_id: int) -> Optional[Dict]:
        """Lookup a single node by its primary ID."""
        pass

    @abstractmethod
    def filtered_lookup(self, min_age: int, max_age: int, country: str) -> List[Dict]:
        """Lookup nodes matching filter: age BETWEEN min_age AND max_age AND country = country."""
        pass

    @abstractmethod
    def traversal_1hop(self, node_id: int) -> int:
        """Find immediate 1-hop neighbors and return count."""
        pass

    @abstractmethod
    def traversal_2hop(self, node_id: int) -> int:
        """Traverse 2 hops and return distinct neighbor count."""
        pass

    @abstractmethod
    def traversal_3hop(self, node_id: int) -> int:
        """Traverse 3 hops and return distinct neighbor count (or limit)."""
        pass

    @abstractmethod
    def aggregation_degree(self) -> List[Dict]:
        """Compute top 10 users by degree (neighbor count)."""
        pass

    @abstractmethod
    def aggregation_country(self) -> List[Dict]:
        """Compute average user age and total user count grouped by country."""
        pass

    @abstractmethod
    def execute_write(self, node_dict: Dict, edge_tuple: Tuple[int, int, float, int]) -> bool:
        """Insert a single node and an incident edge (for mixed workload write phase)."""
        pass

    @abstractmethod
    def get_storage_footprint(self) -> Dict[str, Any]:
        """Return memory and disk usage metrics where observable."""
        pass

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

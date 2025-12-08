"""
Spatial Clustering Engine (Layer 5)
Implements DBSCAN for detecting geographic disease hotspots

Based on: "Detecting Epidemic Cases Using Trajectory Big Data"
Algorithm: DBSCAN (Density-Based Spatial Clustering of Applications with Noise)
"""

import os
import sys
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import math

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from sklearn.cluster import DBSCAN
    import numpy as np
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Warning: scikit-learn not available. Spatial clustering will be disabled.")


class ClusteringEngine:
    """
    Detects spatial clusters of disease signals using DBSCAN
    """
    
    def __init__(self):
        """Initialize the clustering engine"""
        # Default clustering parameters
        self.default_params = {
            "eps_km": 50.0,        # 50km radius
            "min_samples": 3       # Minimum 3 signals to form cluster
        }
        
        # Disease-specific parameters (can be customized)
        self.disease_params = {
            "cholera": {"eps_km": 50, "min_samples": 3},
            "dengue": {"eps_km": 30, "min_samples": 5},     # More localized
            "covid-19": {"eps_km": 100, "min_samples": 5},  # More widespread
            "ebola": {"eps_km": 20, "min_samples": 2},      # Highly localized
            "default": {"eps_km": 50, "min_samples": 3}
        }
    
    def detect_clusters(
        self,
        signals: List[Dict],
        disease_name: str = "default",
        custom_params: Optional[Dict] = None
    ) -> Dict:
        """
        Detect spatial clusters in disease signals
        
        Args:
            signals: List of signal dictionaries with lat/lon
            disease_name: Disease name for parameter selection
            custom_params: Custom clustering parameters
            
        Returns:
            Dictionary with cluster information
        """
        if not SKLEARN_AVAILABLE:
            return {
                "clusters_found": False,
                "cluster_count": 0,
                "largest_cluster_size": 0,
                "cluster_bonus": 0.0,
                "error": "scikit-learn not available"
            }
        
        # Get clustering parameters
        params = custom_params or self.disease_params.get(
            disease_name.lower(),
            self.default_params
        )
        
        # Filter signals with valid coordinates
        valid_signals = [
            s for s in signals
            if s.get('latitude') is not None and s.get('longitude') is not None
        ]
        
        if len(valid_signals) < params["min_samples"]:
            return {
                "clusters_found": False,
                "cluster_count": 0,
                "largest_cluster_size": len(valid_signals),
                "cluster_bonus": 0.0,
                "message": f"Not enough signals with coordinates ({len(valid_signals)} < {params['min_samples']})"
            }
        
        # Extract coordinates
        coords = np.array([
            [s['latitude'], s['longitude']]
            for s in valid_signals
        ])
        
        # Convert eps from km to radians (for lat/lon distance)
        # Earth radius = 6371 km
        eps_radians = params["eps_km"] / 6371.0
        
        # Run DBSCAN clustering
        db = DBSCAN(
            eps=eps_radians,
            min_samples=params["min_samples"],
            metric='haversine'  # Great circle distance
        )
        
        # Fit the model
        labels = db.fit_predict(np.radians(coords))
        
        # Analyze results
        unique_labels = set(labels)
        cluster_count = len([l for l in unique_labels if l != -1])  # Exclude noise (-1)
        
        if cluster_count == 0:
            return {
                "clusters_found": False,
                "cluster_count": 0,
                "largest_cluster_size": 0,
                "cluster_bonus": 0.0,
                "noise_points": list(labels).count(-1)
            }
        
        # Find largest cluster
        cluster_sizes = {}
        for label in unique_labels:
            if label != -1:
                cluster_sizes[label] = list(labels).count(label)
        
        largest_cluster_size = max(cluster_sizes.values())
        
        # Calculate cluster bonus
        cluster_bonus = self._calculate_cluster_bonus(largest_cluster_size)
        
        # Get cluster centers
        clusters_info = []
        for label in unique_labels:
            if label != -1:
                cluster_mask = labels == label
                cluster_coords = coords[cluster_mask]
                center_lat = np.mean(cluster_coords[:, 0])
                center_lon = np.mean(cluster_coords[:, 1])
                size = len(cluster_coords)
                
                clusters_info.append({
                    "cluster_id": int(label),
                    "size": int(size),
                    "center_latitude": float(center_lat),
                    "center_longitude": float(center_lon),
                    "signal_indices": [i for i, l in enumerate(labels) if l == label]
                })
        
        return {
            "clusters_found": True,
            "cluster_count": cluster_count,
            "largest_cluster_size": largest_cluster_size,
            "cluster_bonus": cluster_bonus,
            "clusters": clusters_info,
            "noise_points": int(list(labels).count(-1)),
            "parameters": params
        }
    
    def _calculate_cluster_bonus(self, cluster_size: int) -> float:
        """
        Calculate risk bonus from cluster size
        
        Formula: log10(cluster_size) × 0.15
        
        Examples:
        - 3 signals: log10(3) × 0.15 = 0.072 (7.2% bonus)
        - 5 signals: log10(5) × 0.15 = 0.105 (10.5% bonus)
        - 10 signals: log10(10) × 0.15 = 0.15 (15% bonus)
        - 100 signals: log10(100) × 0.15 = 0.30 (30% bonus, capped at 15%)
        
        Args:
            cluster_size: Number of signals in cluster
            
        Returns:
            Bonus multiplier (0.0-0.15)
        """
        if cluster_size < 3:
            return 0.0
        
        bonus = math.log10(cluster_size) * 0.15
        
        # Cap at 15% maximum
        return min(bonus, 0.15)
    
    def calculate_distance_km(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate great circle distance between two points
        
        Uses Haversine formula
        
        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates
            
        Returns:
            Distance in kilometers
        """
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Earth radius in kilometers
        r = 6371
        
        return r * c


def get_clustering_engine() -> ClusteringEngine:
    """Get a ClusteringEngine instance"""
    return ClusteringEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Spatial Clustering Engine Test")
    print("=" * 60)
    print()
    
    if not SKLEARN_AVAILABLE:
        print("ERROR: scikit-learn not installed")
        print("Install with: pip install scikit-learn")
        sys.exit(1)
    
    engine = ClusteringEngine()
    
    # Test scenarios
    test_cases = [
        {
            "name": "Cholera outbreak in Nigeria - Multiple cities (should cluster)",
            "disease": "cholera",
            "signals": [
                {"latitude": 6.5244, "longitude": 3.3792, "location": "Lagos"},
                {"latitude": 6.4550, "longitude": 3.3941, "location": "Lagos suburbs"},
                {"latitude": 6.6018, "longitude": 3.3515, "location": "Ikeja"},
                {"latitude": 6.4698, "longitude": 3.5852, "location": "Lekki"},
                {"latitude": 9.0579, "longitude": 7.4951, "location": "Abuja"},  # Far away
            ]
        },
        {
            "name": "Dengue in Southeast Asia - Scattered (should cluster)",
            "disease": "dengue",
            "signals": [
                {"latitude": 13.7563, "longitude": 100.5018, "location": "Bangkok"},
                {"latitude": 13.8080, "longitude": 100.5629, "location": "Bangkok North"},
                {"latitude": 13.7307, "longitude": 100.5418, "location": "Bangkok South"},
                {"latitude": 13.6905, "longitude": 100.7501, "location": "Samut Prakan"},
                {"latitude": 14.3532, "longitude": 100.5698, "location": "Ayutthaya"},
                {"latitude": 18.7883, "longitude": 98.9853, "location": "Chiang Mai"},  # Far
            ]
        },
        {
            "name": "Isolated cases - No cluster expected",
            "disease": "default",
            "signals": [
                {"latitude": 40.7128, "longitude": -74.0060, "location": "New York"},
                {"latitude": 51.5074, "longitude": -0.1278, "location": "London"},
            ]
        },
        {
            "name": "Single city outbreak - Dense cluster",
            "disease": "dengue",
            "signals": [
                {"latitude": 19.0760, "longitude": 72.8777, "location": "Mumbai 1"},
                {"latitude": 19.0896, "longitude": 72.8656, "location": "Mumbai 2"},
                {"latitude": 19.1136, "longitude": 72.8697, "location": "Mumbai 3"},
                {"latitude": 19.0728, "longitude": 72.8826, "location": "Mumbai 4"},
                {"latitude": 19.0330, "longitude": 72.8479, "location": "Mumbai 5"},
                {"latitude": 19.0445, "longitude": 72.8626, "location": "Mumbai 6"},
            ]
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test['name']}")
        print("-" * 50)
        print(f"Disease: {test['disease']}")
        print(f"Signals: {len(test['signals'])}")
        
        result = engine.detect_clusters(
            signals=test["signals"],
            disease_name=test["disease"]
        )
        
        print(f"\nResults:")
        print(f"  Clusters Found: {result['clusters_found']}")
        print(f"  Cluster Count: {result['cluster_count']}")
        print(f"  Largest Cluster: {result['largest_cluster_size']} signals")
        print(f"  Cluster Bonus: {result['cluster_bonus']:.4f} ({result['cluster_bonus']*100:.1f}%)")
        
        if result.get('clusters'):
            print(f"\n  Cluster Details:")
            for cluster in result['clusters']:
                print(f"    Cluster {cluster['cluster_id']}: {cluster['size']} signals")
                print(f"      Center: ({cluster['center_latitude']:.4f}, {cluster['center_longitude']:.4f})")
        
        if result.get('noise_points', 0) > 0:
            print(f"\n  Noise Points (outliers): {result['noise_points']}")
    
    print()
    print("=" * 60)
    print("Test Complete")
    print("=" * 60)

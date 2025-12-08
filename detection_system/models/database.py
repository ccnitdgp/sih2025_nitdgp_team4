"""
Supabase database client for the Disease Detection System
"""
import os
import sys
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from supabase import create_client, Client
from config import SUPABASE_URL, SUPABASE_KEY


class SupabaseClient:
    """Client for interacting with Supabase database"""
    
    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    # ========================================================================
    # Disease Operations
    # ========================================================================
    
    def get_all_diseases(self) -> List[Dict[str, Any]]:
        """Get all diseases from the database"""
        response = self.client.table("diseases").select("*").execute()
        return response.data
    
    def get_disease_by_id(self, disease_id: UUID) -> Optional[Dict[str, Any]]:
        """Get a disease by its ID"""
        response = self.client.table("diseases").select("*").eq("id", str(disease_id)).execute()
        return response.data[0] if response.data else None
    
    def get_disease_by_icd_code(self, icd_code: str) -> Optional[Dict[str, Any]]:
        """Get a disease by its ICD-11 code"""
        response = self.client.table("diseases").select("*").eq("icd_code", icd_code).execute()
        return response.data[0] if response.data else None
    
    def search_diseases_by_title(self, search_term: str) -> List[Dict[str, Any]]:
        """Search diseases by title (case-insensitive)"""
        response = self.client.table("diseases").select("*").ilike("title_clean", f"%{search_term.lower()}%").execute()
        return response.data
    
    def get_diseases_with_risk_score(self, min_score: float = 0.01) -> List[Dict[str, Any]]:
        """Get diseases with risk score above threshold"""
        response = self.client.table("diseases").select("*").gte("risk_score", min_score).order("risk_score", desc=True).execute()
        return response.data
    
    def update_disease_score(self, disease_id: UUID, new_score: float, last_signal_at: datetime = None) -> Dict[str, Any]:
        """Update a disease's risk score"""
        update_data = {"risk_score": new_score}
        if last_signal_at:
            update_data["last_signal_at"] = last_signal_at.isoformat()
        response = self.client.table("diseases").update(update_data).eq("id", str(disease_id)).execute()
        return response.data[0] if response.data else None
    
    def bulk_insert_diseases(self, diseases: List[Dict[str, Any]]) -> int:
        """Bulk insert diseases (for seeding)"""
        # Supabase has a limit on bulk inserts, so we batch them
        batch_size = 500
        total_inserted = 0
        
        for i in range(0, len(diseases), batch_size):
            batch = diseases[i:i + batch_size]
            response = self.client.table("diseases").insert(batch).execute()
            total_inserted += len(response.data)
        
        return total_inserted
    
    def get_diseases_for_decay(self, days_threshold: int = 3) -> List[Dict[str, Any]]:
        """Get diseases that need score decay applied"""
        # Get diseases with risk_score > 0 that haven't been updated recently
        response = self.client.table("diseases").select("*").gt("risk_score", 0).execute()
        return response.data
    
    # ========================================================================
    # News Signal Operations
    # ========================================================================
    
    def insert_news_signal(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a new news signal"""
        response = self.client.table("news_signals").insert(signal).execute()
        return response.data[0] if response.data else None
    
    def check_article_processed(self, article_url: str) -> bool:
        """Check if an article has already been processed"""
        response = self.client.table("news_signals").select("id").eq("article_url", article_url).limit(1).execute()
        return len(response.data) > 0
    
    def get_recent_signals(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent news signals"""
        response = self.client.table("news_signals").select("*").order("processed_at", desc=True).limit(limit).execute()
        return response.data
    
    # ========================================================================
    # Score History Operations
    # ========================================================================
    
    def insert_score_history(self, history: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a score history record"""
        response = self.client.table("score_history").insert(history).execute()
        return response.data[0] if response.data else None
    
    def get_score_history_for_disease(self, disease_id: UUID, limit: int = 50) -> List[Dict[str, Any]]:
        """Get score history for a specific disease"""
        response = self.client.table("score_history").select("*").eq("disease_id", str(disease_id)).order("created_at", desc=True).limit(limit).execute()
        return response.data
    
    # ========================================================================
    # Corroboration Group Operations (for Layer 1)
    # ========================================================================
    
    def get_corroboration_count(self, disease_id: UUID, location: str, days: int = 7) -> int:
        """
        Get count of sources reporting same disease in location within timeframe
        
        Args:
            disease_id: Disease UUID
            location: Location name
            days: Time window in days
            
        Returns:
            Number of unique sources
        """
        from datetime import timedelta
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        response = self.client.table("news_signals").select("source_name").eq(
            "disease_id", str(disease_id)
        ).ilike("location_name", f"%{location}%").gte("processed_at", cutoff_date).execute()
        
        if response.data:
            unique_sources = len(set(s["source_name"] for s in response.data))
            return unique_sources
        
        return 1
    
    def insert_corroboration_group(self, group_data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a corroboration group"""
        response = self.client.table("corroboration_groups").insert(group_data).execute()
        return response.data[0] if response.data else None
    
    # ========================================================================
    # Spatial Cluster Operations (for Layer 5)
    # ========================================================================
    
    def insert_spatial_cluster(self, cluster_data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert a spatial cluster"""
        response = self.client.table("spatial_clusters").insert(cluster_data).execute()
        return response.data[0] if response.data else None
    
    def get_recent_signals_for_clustering(
        self,
        disease_id: UUID,
        days: int = 30
    ) -> List[Dict[str, Any]]:
        """Get recent signals with coordinates for clustering analysis"""
        from datetime import timedelta
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        response = self.client.table("news_signals").select(
            "*"
        ).eq("disease_id", str(disease_id)).gte(
            "processed_at", cutoff_date
        ).not_.is_("latitude", "null").not_.is_("longitude", "null").execute()
        
        return response.data


# Create a singleton instance
_db_client = None

def get_db_client() -> SupabaseClient:
    """Get the database client singleton"""
    global _db_client
    if _db_client is None:
        _db_client = SupabaseClient()
    return _db_client

"""
Pydantic schemas for the Disease Detection System
"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID


# ============================================================================
# Extraction Schemas (for Gemini LLM output)
# ============================================================================

class Location(BaseModel):
    """Location extracted from news article"""
    name: str = Field(description="Location name (city, state, or country)")
    type: Literal["city", "state", "country", "region"] = Field(description="Type of location")
    country: str = Field(description="Country name")


class DiseaseSignal(BaseModel):
    """Disease signal extracted from news article"""
    disease_name: str = Field(description="Name of the disease mentioned")
    disease_aliases: List[str] = Field(default_factory=list, description="Alternative names or related terms")
    locations: List[Location] = Field(default_factory=list, description="Locations mentioned")
    severity: Literal["low", "medium", "high", "critical"] = Field(description="Severity assessment")
    case_count: Optional[int] = Field(default=None, description="Number of cases if mentioned")
    death_count: Optional[int] = Field(default=None, description="Number of deaths if mentioned")
    status: Literal["suspected", "confirmed", "ongoing", "contained"] = Field(description="Outbreak status")
    time_reference: str = Field(default="", description="Time reference from article")
    key_phrases: List[str] = Field(default_factory=list, description="Key phrases indicating severity")


class ExtractionResult(BaseModel):
    """Complete extraction result from Gemini LLM"""
    is_health_related: bool = Field(description="Whether the article is health-related")
    signals: List[DiseaseSignal] = Field(default_factory=list, description="Extracted disease signals")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score of extraction")


# ============================================================================
# Database Schemas
# ============================================================================

class Disease(BaseModel):
    """Disease record from Supabase"""
    id: Optional[UUID] = None
    icd_code: Optional[str] = None
    foundation_uri: Optional[str] = None
    title: str
    title_clean: str
    chapter_no: Optional[str] = None
    class_kind: Optional[str] = None
    is_leaf: bool = False
    is_epidemic: bool = False
    risk_score: float = 0.0
    last_signal_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    # Metadata for advanced risk scoring
    cfr: Optional[float] = None  # Case Fatality Rate
    r0_min: Optional[float] = None
    r0_max: Optional[float] = None
    incubation_days_min: Optional[int] = None
    incubation_days_max: Optional[int] = None
    transmissibility: Optional[float] = None
    seasonal_months: Optional[List[int]] = None
    endemic_regions: Optional[List[str]] = None
    metadata_updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class NewsSignal(BaseModel):
    """News signal record for Supabase"""
    id: Optional[UUID] = None
    article_url: str
    article_title: str
    source_name: str
    source_credibility: int = Field(ge=0, le=100)
    published_at: Optional[datetime] = None
    disease_id: Optional[UUID] = None
    location_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    severity: Literal["low", "medium", "high", "critical"]
    case_count: Optional[int] = None
    death_count: Optional[int] = None
    raw_extraction: Optional[dict] = None
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ScoreHistory(BaseModel):
    """Score history record for audit trail"""
    id: Optional[UUID] = None
    disease_id: UUID
    old_score: float
    new_score: float
    change_reason: Literal["signal_detected", "time_decay"]
    signal_id: Optional[UUID] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============================================================================
# Article Schema (for RSS feed processing)
# ============================================================================

class Article(BaseModel):
    """Article from RSS feed"""
    url: str
    title: str
    summary: Optional[str] = None
    published_at: Optional[datetime] = None
    source_name: str
    source_credibility: int = Field(ge=0, le=100)


# ============================================================================
# Advanced Scoring Schemas
# ============================================================================

class CorroborationGroup(BaseModel):
    """Corroboration group tracking multi-source reports"""
    id: Optional[UUID] = None
    disease_id: Optional[UUID] = None
    location_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    time_window_start: datetime
    time_window_end: datetime
    signal_ids: List[UUID]
    source_count: int
    corroboration_score: float
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SpatialCluster(BaseModel):
    """Spatial cluster from DBSCAN analysis"""
    id: Optional[UUID] = None
    disease_id: Optional[UUID] = None
    cluster_date: datetime
    center_latitude: float
    center_longitude: float
    radius_km: Optional[float] = None
    signal_ids: List[UUID]
    cluster_size: int
    cluster_bonus: float
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

-- ============================================================================
-- Supabase Table Definitions for Arogyam Disease Detection System
-- Run these SQL commands in the Supabase SQL Editor
-- ============================================================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- Table: diseases
-- Stores ICD-11 disease classification data with risk scores
-- ============================================================================
CREATE TABLE IF NOT EXISTS diseases (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    icd_code TEXT,
    foundation_uri TEXT,
    title TEXT NOT NULL,
    title_clean TEXT NOT NULL,
    chapter_no TEXT,
    class_kind TEXT,
    is_leaf BOOLEAN DEFAULT FALSE,
    is_epidemic BOOLEAN DEFAULT FALSE,
    risk_score FLOAT DEFAULT 0.0 CHECK (risk_score >= 0.0 AND risk_score <= 1.0),
    last_signal_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for diseases table
CREATE INDEX IF NOT EXISTS idx_diseases_icd_code ON diseases(icd_code);
CREATE INDEX IF NOT EXISTS idx_diseases_title_clean ON diseases(title_clean);
CREATE INDEX IF NOT EXISTS idx_diseases_chapter_no ON diseases(chapter_no);
CREATE INDEX IF NOT EXISTS idx_diseases_risk_score ON diseases(risk_score DESC);
CREATE INDEX IF NOT EXISTS idx_diseases_is_epidemic ON diseases(is_epidemic);

-- ============================================================================
-- Disease Metadata Columns (for advanced risk scoring)
-- Run these ALTER statements to add metadata to existing diseases table
-- ============================================================================
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS cfr FLOAT CHECK (cfr >= 0.0 AND cfr <= 1.0);
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS r0_min FLOAT CHECK (r0_min >= 0.0);
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS r0_max FLOAT CHECK (r0_max >= 0.0);
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS incubation_days_min INTEGER;
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS incubation_days_max INTEGER;
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS transmissibility FLOAT CHECK (transmissibility >= 0.0 AND transmissibility <= 1.0);
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS seasonal_months INTEGER[];
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS endemic_regions TEXT[];
ALTER TABLE diseases ADD COLUMN IF NOT EXISTS metadata_updated_at TIMESTAMPTZ;

COMMENT ON COLUMN diseases.cfr IS 'Case Fatality Rate (0.0-1.0)';
COMMENT ON COLUMN diseases.r0_min IS 'Minimum basic reproduction number';
COMMENT ON COLUMN diseases.r0_max IS 'Maximum basic reproduction number';
COMMENT ON COLUMN diseases.transmissibility IS 'Transmissibility score (0.0-1.0)';
COMMENT ON COLUMN diseases.seasonal_months IS 'Array of high-risk months (1-12)';
COMMENT ON COLUMN diseases.endemic_regions IS 'Array of endemic region names';

-- ============================================================================
-- Table: news_signals
-- Stores extracted signals from news articles
-- ============================================================================
CREATE TABLE IF NOT EXISTS news_signals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    article_url TEXT NOT NULL,
    article_title TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_credibility INTEGER CHECK (source_credibility >= 0 AND source_credibility <= 100),
    published_at TIMESTAMPTZ,
    disease_id UUID REFERENCES diseases(id) ON DELETE SET NULL,
    location_name TEXT,
    latitude FLOAT,
    longitude FLOAT,
    severity TEXT CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    case_count INTEGER,
    death_count INTEGER,
    raw_extraction JSONB,
    processed_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for news_signals table
CREATE INDEX IF NOT EXISTS idx_news_signals_article_url ON news_signals(article_url);
CREATE INDEX IF NOT EXISTS idx_news_signals_disease_id ON news_signals(disease_id);
CREATE INDEX IF NOT EXISTS idx_news_signals_processed_at ON news_signals(processed_at DESC);
CREATE INDEX IF NOT EXISTS idx_news_signals_source_name ON news_signals(source_name);

-- ============================================================================
-- Table: score_history
-- Audit trail for disease score changes
-- ============================================================================
CREATE TABLE IF NOT EXISTS score_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disease_id UUID NOT NULL REFERENCES diseases(id) ON DELETE CASCADE,
    old_score FLOAT NOT NULL,
    new_score FLOAT NOT NULL,
    change_reason TEXT CHECK (change_reason IN ('signal_detected', 'time_decay')),
    signal_id UUID REFERENCES news_signals(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for score_history table
CREATE INDEX IF NOT EXISTS idx_score_history_disease_id ON score_history(disease_id);
CREATE INDEX IF NOT EXISTS idx_score_history_created_at ON score_history(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_score_history_change_reason ON score_history(change_reason);

-- ============================================================================
-- Table: corroboration_groups
-- Tracks multi-source reporting of same outbreak for credibility scoring
-- ============================================================================
CREATE TABLE IF NOT EXISTS corroboration_groups (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disease_id UUID REFERENCES diseases(id) ON DELETE SET NULL,
    location_name TEXT NOT NULL,
    latitude FLOAT,
    longitude FLOAT,
    time_window_start TIMESTAMPTZ NOT NULL,
    time_window_end TIMESTAMPTZ NOT NULL,
    signal_ids UUID[] NOT NULL,
    source_count INTEGER NOT NULL DEFAULT 1,
    corroboration_score FLOAT CHECK (corroboration_score >= 0.0 AND corroboration_score <= 1.0),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for corroboration_groups table
CREATE INDEX IF NOT EXISTS idx_corroboration_disease_id ON corroboration_groups(disease_id);
CREATE INDEX IF NOT EXISTS idx_corroboration_location ON corroboration_groups(location_name);
CREATE INDEX IF NOT EXISTS idx_corroboration_time_window ON corroboration_groups(time_window_start, time_window_end);
CREATE INDEX IF NOT EXISTS idx_corroboration_source_count ON corroboration_groups(source_count DESC);

COMMENT ON TABLE corroboration_groups IS 'Tracks multiple sources reporting same outbreak for corroboration scoring';

-- ============================================================================
-- Table: spatial_clusters
-- Stores DBSCAN clustering results for geographic outbreak detection
-- ============================================================================
CREATE TABLE IF NOT EXISTS spatial_clusters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    disease_id UUID REFERENCES diseases(id) ON DELETE SET NULL,
    cluster_date DATE NOT NULL,
    center_latitude FLOAT NOT NULL,
    center_longitude FLOAT NOT NULL,
    radius_km FLOAT,
    signal_ids UUID[] NOT NULL,
    cluster_size INTEGER NOT NULL,
    cluster_bonus FLOAT DEFAULT 0.0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for spatial_clusters table
CREATE INDEX IF NOT EXISTS idx_spatial_clusters_disease_id ON spatial_clusters(disease_id);
CREATE INDEX IF NOT EXISTS idx_spatial_clusters_date ON spatial_clusters(cluster_date DESC);
CREATE INDEX IF NOT EXISTS idx_spatial_clusters_size ON spatial_clusters(cluster_size DESC);
CREATE INDEX IF NOT EXISTS idx_spatial_clusters_location ON spatial_clusters(center_latitude, center_longitude);

COMMENT ON TABLE spatial_clusters IS 'DBSCAN clustering results for detecting geographic disease hotspots';

-- ============================================================================
-- Row Level Security (RLS) Policies
-- Enable if you want to restrict access
-- ============================================================================

-- ALTER TABLE diseases ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE news_signals ENABLE ROW LEVEL SECURITY;
-- ALTER TABLE score_history ENABLE ROW LEVEL SECURITY;

-- Allow public read access (adjust as needed)
-- CREATE POLICY "Allow public read" ON diseases FOR SELECT USING (true);
-- CREATE POLICY "Allow public read" ON news_signals FOR SELECT USING (true);
-- CREATE POLICY "Allow public read" ON score_history FOR SELECT USING (true);

-- ============================================================================
-- Useful Views
-- ============================================================================

-- View: High risk diseases (score > 0.1)
CREATE OR REPLACE VIEW high_risk_diseases AS
SELECT 
    d.id,
    d.icd_code,
    d.title,
    d.chapter_no,
    d.risk_score,
    d.last_signal_at,
    CASE 
        WHEN d.risk_score >= 0.8 THEN 'Confirmed Outbreak'
        WHEN d.risk_score >= 0.4 THEN 'Probable Event'
        WHEN d.risk_score >= 0.1 THEN 'Unverified Signal'
        ELSE 'Baseline'
    END as risk_classification
FROM diseases d
WHERE d.risk_score > 0.1
ORDER BY d.risk_score DESC;

-- View: Recent signals with disease info
CREATE OR REPLACE VIEW recent_signals_with_diseases AS
SELECT 
    ns.id,
    ns.article_title,
    ns.source_name,
    ns.severity,
    ns.case_count,
    ns.death_count,
    ns.location_name,
    ns.processed_at,
    d.title as disease_name,
    d.icd_code,
    d.risk_score as current_risk_score
FROM news_signals ns
LEFT JOIN diseases d ON ns.disease_id = d.id
ORDER BY ns.processed_at DESC
LIMIT 100;

-- ============================================================================
-- Helper Functions
-- ============================================================================

-- Function to get disease count by chapter
CREATE OR REPLACE FUNCTION get_disease_count_by_chapter()
RETURNS TABLE(chapter_no TEXT, disease_count BIGINT, avg_risk_score FLOAT) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        d.chapter_no,
        COUNT(*) as disease_count,
        AVG(d.risk_score) as avg_risk_score
    FROM diseases d
    GROUP BY d.chapter_no
    ORDER BY d.chapter_no;
END;
$$ LANGUAGE plpgsql;

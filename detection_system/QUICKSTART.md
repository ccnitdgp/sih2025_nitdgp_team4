uide

## 1. Install Dependencies (1 min)
```bash
cd d:\arogyam\Arogyam\detection_system
pip install -r requirements.txt
```

## 2. Configure Environment (2 min)
Create `.env` file:
```
SUPABASE_URL=your-project-url.supabase.co
SUPABASE_KEY=your-anon-key
GEMINI_API_KEY=your-gemini-key
```

## 3. Create Database Tables (1 min)
- Open Supabase SQL Editor
- Copy/paste contents of `scripts/create_tables.sql`
- Run it

## 4. Seed Diseases (5 min)
```bash
# Convert XLSX to CSV
python scripts/seed_diseases.py --convert-only

# Seed to Supabase (takes 2-3 minutes for 37K diseases)
python scripts/seed_diseases.py
```

## 5. Run Detection Pipeline
```bash
# Test with dry run (doesn't save)
python scripts/run_detection.py --dry-run --verbose --max-articles 3

# Real run (processes 5 articles per feed)
python scripts/run_detection.py --verbose --max-articles 5
```

## 6. Check Results

### In Supabase:
```sql
-- High risk diseases
SELECT * FROM high_risk_diseases;

-- Recent signals
SELECT * FROM recent_signals_with_diseases LIMIT 20;
```

### Quick Check Script:
```bash
python check_scores.py
```

## Expected Outcomes

After running with `--max-articles 5` (~65 articles):
- **Matched signals**: 5-15 disease signals detected
- **Risk scores**: Diseases with scores 0.05-0.60
- **Classifications**: Mostly "Baseline" and "Unverified Signal", some "Probable Event"

After running with `--max-articles 20` (~260 articles):
- **Matched signals**: 15-30 disease signals
- **Risk scores**: Higher probability of scores > 0.4
- **Classifications**: Mix of all categories

## Troubleshooting

**No diseases with scores > 0:**
- Check `.env` file has correct Supabase credentials
- Run `python check_scores.py` to see if data is saving
- Check `detection_system.log` for errors

**"Disease not found in Supabase":**
- Make sure you ran `python scripts/seed_diseases.py`
- Check Supabase has ~37K rows in `diseases` table

**"GEMINI_API_KEY not set":**
- Get API key from https://aistudio.google.com/apikey
- Add to `.env` file

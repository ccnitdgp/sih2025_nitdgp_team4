import sys
sys.path.insert(0, '.')

from models.database import get_db_client

print("=" * 60)
print("Checking Disease Scores in Supabase")
print("=" * 60)

db = get_db_client()

# Get ALL diseases with risk_score > 0 (not just > 0.1)
print("\n1. Diseases with ANY risk score (> 0):")
response = db.client.table("diseases").select("*").gt("risk_score", 0).order("risk_score", desc=True).limit(20).execute()

if response.data:
    print(f"   Found {len(response.data)} diseases with scores")
    for d in response.data:
        print(f"   {d['risk_score']:.4f} | {d.get('icd_code', 'NO_CODE'):10s} | {d['title'][:50]}")
else:
    print("   No diseases with scores > 0")

# Check score_history
print("\n2. Recent score history:")
response = db.client.table("score_history").select("*").order("created_at", desc=True).limit(20).execute()

if response.data:
    print(f"   Found {len(response.data)} score changes")
    for h in response.data[:10]:
        print(f"   {h['old_score']:.4f} -> {h['new_score']:.4f} | Reason: {h['change_reason']}")
else:
    print("   No score history found")

# Check news_signals with disease_id
print("\n3. News signals that matched diseases:")
response = db.client.table("news_signals").select("*").not_.is_("disease_id", "null").limit(20).execute()

if response.data:
    print(f"   Found {len(response.data)} signals with diseases matched")
    for s in response.data[:5]:
        print(f"   {s['source_name']:30s} | Severity: {s['severity']:8s} | Disease ID: {s['disease_id']}")
else:
    print("   No signals matched to diseases")

print("\n" + "=" * 60)

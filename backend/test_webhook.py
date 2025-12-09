import requests
import json

# Test if webhook endpoint is accessible
ngrok_url = "https://a45d5af13b19.ngrok-free.app"

print("Testing webhook endpoints...")
print("=" * 60)

# Test 1: Root endpoint
print("\n1. Testing root endpoint:")
try:
    response = requests.get(f"{ngrok_url}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"   Error: {e}")

# Test 2: Health endpoint
print("\n2. Testing health endpoint:")
try:
    response = requests.get(f"{ngrok_url}/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"   Error: {e}")

# Test 3: Webhook GET (verification)
print("\n3. Testing webhook verification:")
try:
    response = requests.get(f"{ngrok_url}/whatsapp/webhook")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.text}")
except Exception as e:
    print(f"   Error: {e}")

# Test 4: Webhook POST (simulate WhatsApp message)
print("\n4. Testing webhook POST with sample message:")
payload = {
    "object": "whatsapp_business_account",
    "entry": [{
        "id": "WHATSAPP_BUSINESS_ACCOUNT_ID",
        "changes": [{
            "value": {
                "messaging_product": "whatsapp",
                "metadata": {
                    "display_phone_number": "1234567890",
                    "phone_number_id": "860088627191288"
                },
                "contacts": [{
                    "profile": {"name": "Test User"},
                    "wa_id": "1234567890"
                }],
                "messages": [{
                    "from": "1234567890",
                    "id": "wamid.test123",
                    "timestamp": "1234567890",
                    "type": "text",
                    "text": {"body": "hi"}
                }]
            },
            "field": "messages"
        }]
    }]
}

try:
    response = requests.post(
        f"{ngrok_url}/whatsapp/webhook",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
except Exception as e:
    print(f"   Error: {e}")

print("\n" + "=" * 60)
print("Done!")


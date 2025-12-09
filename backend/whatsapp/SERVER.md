# WhatsApp Standalone Server

Run the WhatsApp webhook server independently for testing and development.

## Quick Start

### 1. Configure Environment

Create `.env` in the `backend` directory:

```bash
WHATSAPP_PHONE_NUMBER_ID=your_phone_number_id
WHATSAPP_ACCESS_TOKEN=your_access_token
WHATSAPP_WEBHOOK_VERIFY_TOKEN=your_verify_token
WHATSAPP_APP_SECRET=your_app_secret
```

### 2. Start Server

**From backend directory:**
```bash
python -m whatsapp.server
```

**Or from whatsapp directory:**
```bash
cd whatsapp
python server.py
```

**Or use the scripts:**
```bash
# Linux/Mac
./whatsapp/start.sh

# Windows
whatsapp\start.bat
```

Server starts at: `http://localhost:8001`

### 3. Expose with Ngrok

In a new terminal:
```bash
ngrok http 8001
```

Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)

### 4. Configure Webhook in Meta

1. Go to [Meta for Developers](https://developers.facebook.com/)
2. Your App → WhatsApp → Configuration
3. Edit Webhook:
   - **Callback URL**: `https://abc123.ngrok.io/webhooks/whatsapp`
   - **Verify Token**: Your `WHATSAPP_WEBHOOK_VERIFY_TOKEN`
4. Click "Verify and Save"
5. Subscribe to `messages`

### 5. Test!

Send a message to your WhatsApp Business number. The bot should respond!

## Endpoints

- `GET /` - Server status
- `GET /health` - Health check
- `GET /webhooks/whatsapp` - Webhook verification
- `POST /webhooks/whatsapp` - Message processing

## Database

Uses local SQLite: `whatsapp_bot.db`

Sessions and registrations are stored here during testing.

## Logs

All activity is logged to console with timestamps:
```
2024-01-01 12:00:00 - INFO - Received webhook payload
2024-01-01 12:00:01 - INFO - Processing message from 919876543210
2024-01-01 12:00:02 - INFO - ✅ Message processed: Language selector sent
```

## Troubleshooting

### Server won't start
- Check if port 8001 is available
- Verify Python version (3.11+)
- Install dependencies: `pip install -r ../requirements.txt`

### Webhook verification fails
- Check verify token matches exactly
- Ensure ngrok URL is correct
- Look at server logs

### Bot doesn't respond
- Check logs for errors
- Verify access token is valid
- Ensure phone number ID is correct

## Production Deployment

For production, use the main backend server instead:
```bash
cd backend
python -m backend.main
```

This standalone server is for development and testing only.



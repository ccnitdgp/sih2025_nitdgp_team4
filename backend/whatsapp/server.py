"""
Standalone FastAPI server for WhatsApp webhook.
Run this to test WhatsApp integration without the main backend.

Usage:
    python -m whatsapp.server
    
    or
    
    cd whatsapp && python server.py
"""

import logging
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from .config import whatsapp_config
from .webhook_handler import webhook_handler
from .conversation_flow import ConversationFlowController

# Configure logging
logging.basicConfig(
  level=logging.INFO,
  format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database setup
DATABASE_URL = "sqlite:///./whatsapp_bot.db"  # Local SQLite for standalone testing
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
try:
  import sys
  import os
  sys.path.append(os.path.dirname(os.path.dirname(__file__)))
  from whatsapp_models import Base
  Base.metadata.create_all(bind=engine)
  logger.info("Database tables created successfully")
except Exception as e:
  logger.error(f"Error creating tables: {e}")

# Create FastAPI app
app = FastAPI(
  title="WhatsApp Bot Webhook Server",
  version="1.0.0",
  description="Standalone server for WhatsApp Business API webhook"
)

# Add CORS
app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)


# Log all requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
  logger.info(f"🌐 {request.method} {request.url.path} from {request.client.host}")
  response = await call_next(request)
  logger.info(f"   ↳ Response: {response.status_code}")
  return response


# Database dependency
def get_db():
  db = SessionLocal()
  try:
    yield db
  finally:
    db.close()


@app.get("/")
def root():
  """Root endpoint."""
  return {
    "status": "running",
    "service": "WhatsApp Bot Webhook",
    "version": "1.0.0",
    "config_status": "configured" if whatsapp_config.is_configured() else "not configured"
  }


@app.get("/health")
def health_check():
  """Health check endpoint."""
  return {
    "status": "healthy",
    "database": "connected",
    "whatsapp_config": whatsapp_config.is_configured()
  }


@app.post("/test-webhook")
async def test_webhook(request: Request):
  """Test endpoint to simulate WhatsApp webhook."""
  body = await request.body()
  logger.info(f"🧪 TEST WEBHOOK RECEIVED: {body.decode()}")
  return {"status": "test received"}


@app.get("/webhooks/whatsapp")
@app.get("/whatsapp/webhook")  # Alternative path for compatibility
async def verify_webhook(request: Request):
  """
  Webhook verification endpoint.
  Meta sends GET request during setup.
  """
  try:
    challenge = await webhook_handler.verify_webhook(request)
    logger.info("Webhook verification successful")
    return Response(content=challenge, media_type="text/plain")
  except HTTPException as e:
    logger.error(f"Webhook verification failed: {e.detail}")
    raise
  except Exception as e:
    logger.error(f"Webhook verification error: {str(e)}")
    raise HTTPException(status_code=500, detail=str(e))


@app.post("/webhooks/whatsapp")
@app.post("/whatsapp/webhook")  # Alternative path for compatibility
async def receive_messages(request: Request, db: Session = Depends(get_db)):
  """
  Webhook endpoint for receiving WhatsApp messages.
  """
  try:
    logger.info("=" * 60)
    logger.info("📨 WEBHOOK POST REQUEST RECEIVED")
    logger.info("=" * 60)
    
    # Get raw body for signature verification
    body = await request.body()
    logger.info(f"Body length: {len(body)} bytes")
    
    # Verify signature
    signature = request.headers.get("X-Hub-Signature-256", "")
    logger.info(f"Signature present: {bool(signature)}")
    
    if signature and not webhook_handler.verify_signature(body, signature):
      logger.error("❌ Invalid webhook signature")
      raise HTTPException(status_code=403, detail="Invalid signature")
    
    # Parse JSON
    import json
    payload = json.loads(body)
    logger.info(f"📦 Received webhook payload: {json.dumps(payload, indent=2)}")
    
    # Parse messages
    messages = webhook_handler.parse_webhook_payload(payload)
    logger.info(f"📬 Parsed {len(messages)} messages")
    
    if not messages:
      logger.warning("⚠️ No messages to process")
      return {"status": "success", "processed": 0}
    
    # Process each message
    for i, message in enumerate(messages):
      logger.info(f"Message {i+1}: {message}")
      
      should_process = webhook_handler.should_process_message(message)
      logger.info(f"Should process: {should_process}")
      
      if should_process:
        try:
          logger.info(f"🔄 Processing message from {message['from_number']}")
          
          flow_controller = ConversationFlowController(db)
          success, response = flow_controller.handle_message(
            phone_number=message["from_number"],
            message_text=message.get("text_body"),
            button_reply_id=message.get("button_reply_id"),
            list_reply_id=message.get("list_reply_id")
          )
          
          if success:
            logger.info(f"✅ Message processed: {response}")
          else:
            logger.warning(f"⚠️ Message processing issue: {response}")
            
        except Exception as e:
          logger.error(f"❌ Error processing message: {str(e)}", exc_info=True)
      else:
        logger.info(f"⏭️ Skipping message (filtered out)")
    
    logger.info("=" * 60)
    return {"status": "success", "processed": len(messages)}
  
  except json.JSONDecodeError as e:
    logger.error(f"❌ Invalid JSON payload: {str(e)}")
    raise HTTPException(status_code=400, detail="Invalid JSON")
  except Exception as e:
    logger.error(f"❌ Webhook processing error: {str(e)}", exc_info=True)
    return {"status": "error", "message": str(e)}


@app.on_event("startup")
async def startup_event():
  """Startup event handler."""
  logger.info("=" * 60)
  logger.info("WhatsApp Bot Webhook Server Starting")
  logger.info("=" * 60)
  logger.info(f"Database: {DATABASE_URL}")
  logger.info(f"WhatsApp Config: {'✅ Configured' if whatsapp_config.is_configured() else '❌ Not Configured'}")
  if whatsapp_config.is_configured():
    logger.info(f"Phone Number ID: {whatsapp_config.phone_number_id}")
  else:
    logger.warning("⚠️ WhatsApp credentials not configured!")
    logger.warning("Set environment variables: WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_ACCESS_TOKEN")
  logger.info("=" * 60)


if __name__ == "__main__":
  import uvicorn
  
  print("\n" + "=" * 60)
  print("Starting WhatsApp Bot Webhook Server")
  print("=" * 60)
  print("\nServer will start at: http://localhost:8001")
  print("Webhook URL: http://localhost:8001/webhooks/whatsapp")
  print("\nTo expose via ngrok:")
  print("  ngrok http 8001")
  print("=" * 60 + "\n")
  
  uvicorn.run(
    "whatsapp.server:app",
    host="0.0.0.0",
    port=8001,
    reload=True,
    log_level="info"
  )



"""
FastAPI routes for WhatsApp webhook.
"""

import json
import logging
from fastapi import APIRouter, Request, Response, HTTPException, Depends
from sqlalchemy.orm import Session

from .webhook_handler import webhook_handler
from .conversation_flow import ConversationFlowController

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/webhooks/whatsapp", tags=["WhatsApp"])


def get_db():
  """Database dependency - to be injected from main app."""
  raise NotImplementedError("Database dependency must be provided by main app")


@router.get("", summary="WhatsApp webhook verification")
async def verify_webhook(request: Request):
  """Verify webhook during setup."""
  try:
    challenge = await webhook_handler.verify_webhook(request)
    return Response(content=challenge, media_type="text/plain")
  except HTTPException:
    raise
  except Exception as e:
    logger.error(f"Webhook verification error: {str(e)}")
    raise HTTPException(status_code=500, detail=str(e))


@router.post("", summary="WhatsApp message webhook")
async def receive_messages(request: Request, db: Session = Depends(get_db)):
  """Receive and process WhatsApp messages."""
  try:
    # Get raw body for signature verification
    body = await request.body()
    
    # Verify signature
    signature = request.headers.get("X-Hub-Signature-256", "")
    if signature and not webhook_handler.verify_signature(body, signature):
      logger.error("Invalid webhook signature")
      raise HTTPException(status_code=403, detail="Invalid signature")
    
    # Parse JSON
    payload = json.loads(body)
    
    # Parse messages
    messages = webhook_handler.parse_webhook_payload(payload)
    
    # Process each message
    for message in messages:
      if webhook_handler.should_process_message(message):
        try:
          flow_controller = ConversationFlowController(db)
          success, response = flow_controller.handle_message(
            phone_number=message["from_number"],
            message_text=message.get("text_body"),
            button_reply_id=message.get("button_reply_id"),
            list_reply_id=message.get("list_reply_id")
          )
          logger.info(f"Processed message from {message['from_number']}: {response}")
        except Exception as e:
          logger.error(f"Error processing message: {str(e)}", exc_info=True)
    
    return {"status": "success"}
  
  except json.JSONDecodeError as e:
    logger.error(f"Invalid JSON payload: {str(e)}")
    raise HTTPException(status_code=400, detail="Invalid JSON")
  except Exception as e:
    logger.error(f"Webhook processing error: {str(e)}", exc_info=True)
    return {"status": "error", "message": str(e)}



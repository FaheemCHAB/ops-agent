# app/domain/order/agent/logger.py
import logging
from datetime import datetime

agent_logger = logging.getLogger("order_agent")
agent_logger.setLevel(logging.INFO)

# Add to your agent methods
def log_agent_decision(order_id: str, decision: str, reason: str):
    timestamp = datetime.utcnow().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "order_id": order_id,
        "decision": decision,
        "reason": reason[:200],  # Truncate long reasons
        "agent": "OrderValidationAgent"
    }
    agent_logger.info(f"Agent decision: {log_entry}")
# app/apis/agent_monitor.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
import os

router = APIRouter(prefix="/agent", tags=["agent-monitor"])

@router.get("/status")
async def get_agent_status():
    """Check if agent services are running"""
    return {
        "status": "active",
        "agent": "OrderValidationAgent",
        "llm_configured": bool(os.getenv("OPENAI_API_KEY")),
        "features": ["stock_validation", "retailer_validation"]
    }

@router.get("/agent-check")
async def check_agent_methods():
    """Check if agent methods are available"""
    from app.domain.order.order_service import OrderService
    from app.core.database import AsyncSessionLocal
    
    async with AsyncSessionLocal() as db:
        service = OrderService(db)
        
        methods = [
            "_validate_order_with_agent" in dir(service),
            "_apply_agent_decision" in dir(service),
            "agent_enabled" in dir(service)
        ]
        
        return {
            "methods_exist": all(methods),
            "_validate_order_with_agent": methods[0],
            "_apply_agent_decision": methods[1],
            "agent_enabled": service.agent_enabled
        }

@router.get("/decisions/recent")
async def get_recent_decisions(
    db: AsyncSession = Depends(get_db),
    limit: int = 10
):
    """Get recent agent decisions"""
    # You can query orders with agent notes
    from sqlalchemy import select
    from app.domain.models.order.order import Order
    
    stmt = select(Order).where(
        Order.notes.contains("[Agent")
    ).order_by(Order.updated_at.desc()).limit(limit)
    
    result = await db.execute(stmt)
    orders = result.scalars().all()
    
    decisions = []
    for order in orders:
        if "[Agent" in order.notes:
            decisions.append({
                "order_id": str(order.id),
                "status": order.status.value,
                "updated_at": order.updated_at,
                "agent_notes": order.notes
            })
    
    return {"recent_decisions": decisions}
# app/domain/order/agent/tools/validation_tools.py
from crewai.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from sqlalchemy import select
import logging

logger = logging.getLogger("order_agent")

@tool
async def check_stock_tool(product_id: str, db_session: AsyncSession) -> str:
    """Check if product has sufficient stock"""
    try:
        logger.info(f"📦 Checking stock for product: {product_id}")
        
        from app.domain.models.stock.stock import Stock
        
        stmt = select(Stock).where(Stock.product_id == UUID(product_id))
        result = await db_session.execute(stmt)
        stock = result.scalar_one_or_none()
        
        if stock:
            response = f"Product {product_id}: {stock.stock_quantity} units available"
            logger.info(f"📊 Stock result: {response}")
            return f"✅ {response}"
        else:
            response = f"Product {product_id}: No stock record found"
            logger.warning(f"⚠️ {response}")
            return f"❌ {response}"
            
    except Exception as e:
        error_msg = f"Error checking stock for {product_id}: {str(e)}"
        logger.error(error_msg)
        return f"❌ {error_msg}"

@tool
async def check_retailer_tool(retailer_id: str, db_session: AsyncSession) -> str:
    """Check if retailer is active and valid"""
    try:
        logger.info(f"👤 Checking retailer: {retailer_id}")
        
        from app.domain.models.retailer.retailer import Retailer
        
        stmt = select(Retailer).where(Retailer.id == UUID(retailer_id))
        result = await db_session.execute(stmt)
        retailer = result.scalar_one_or_none()
        
        if retailer:
            status = "ACTIVE" if retailer.is_active else "INACTIVE"
            response = f"Retailer: {retailer.name} ({retailer.company_name}) - Status: {status}"
            logger.info(f"📊 Retailer result: {response}")
            return f"✅ {response}"
        else:
            response = f"Retailer {retailer_id}: Not found"
            logger.warning(f"⚠️ {response}")
            return f"❌ {response}"
            
    except Exception as e:
        error_msg = f"Error checking retailer {retailer_id}: {str(e)}"
        logger.error(error_msg)
        return f"❌ {error_msg}"

# Optional: Add more tools
@tool
async def check_expiry_tool(product_id: str, db_session: AsyncSession) -> str:
    """Check product expiry date"""
    try:
        logger.info(f"📅 Checking expiry for product: {product_id}")
        
        from app.domain.models.product.product import Product
        from datetime import datetime
        
        stmt = select(Product).where(Product.id == UUID(product_id))
        result = await db_session.execute(stmt)
        product = result.scalar_one_or_none()
        
        if product and hasattr(product, 'expiry_date') and product.expiry_date:
            days_left = (product.expiry_date - datetime.utcnow().date()).days
            if days_left < 0:
                response = f"Product {product.name}: EXPIRED {abs(days_left)} days ago"
                logger.warning(f"⚠️ {response}")
                return f"❌ {response}"
            elif days_left <= 7:
                response = f"Product {product.name}: Expires in {days_left} days (URGENT)"
                logger.warning(f"⚠️ {response}")
                return f"⚠️ {response}"
            else:
                response = f"Product {product.name}: Expires in {days_left} days"
                logger.info(f"📊 {response}")
                return f"✅ {response}"
        else:
            response = f"Product {product_id}: No expiry data available"
            logger.info(f"📊 {response}")
            return f"ℹ️ {response}"
            
    except Exception as e:
        error_msg = f"Error checking expiry for {product_id}: {str(e)}"
        logger.error(error_msg)
        return f"❌ {error_msg}"


@tool
async def check_stock_with_details(product_id: str, db_session: AsyncSession) -> str:
    """Check stock with detailed quantity information"""
    try:
        logger.info(f"📦 Checking stock with details for product: {product_id}")
        
        from app.domain.models.stock.stock import Stock
        from app.domain.models.product.product import Product
        from sqlalchemy import select
        
        # Get stock
        stmt = select(Stock).where(Stock.product_id == UUID(product_id))
        result = await db_session.execute(stmt)
        stock = result.scalar_one_or_none()
        
        # Get product name
        product_stmt = select(Product).where(Product.id == UUID(product_id))
        product_result = await db_session.execute(product_stmt)
        product = product_result.scalar_one_or_none()
        
        product_name = product.name if product else f"Product {product_id}"
        
        if stock:
            response = f"Product '{product_name}' ({product_id}): {stock.stock_quantity} units available"
            logger.info(f"📊 Stock result: {response}")
            return response
        else:
            response = f"Product '{product_name}' ({product_id}): No stock record found (0 units)"
            logger.warning(f"⚠️ {response}")
            return response
            
    except Exception as e:
        error_msg = f"Error checking stock for {product_id}: {str(e)}"
        logger.error(error_msg)
        return error_msg
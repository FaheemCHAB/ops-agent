# app/domain/order/agent/order_validation_agent.py
import os
import logging
from crewai import Agent, Task, Crew, LLM   # ← ADD LLM HERE
from crewai.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
import json

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("order_agent")


class OrderValidationAgent:

    def __init__(self, db_session: AsyncSession):
        self.db = db_session

        # ✅ FIX: Use CrewAI's LLM class directly - NOT a raw dict
        self.llm = LLM(
            model="openai/gpt-4o-mini",        # Must be prefixed with "openai/"
            api_key=os.getenv("OPENAI_API_KEY"),
            temperature=0.1,
        )

        logger.info(f"🤖 OrderValidationAgent initialized | model=openai/gpt-4o-mini")

        if not os.getenv("OPENAI_API_KEY"):
            logger.error("❌ OPENAI_API_KEY is not set in environment!")

    async def validate_order(self, order_id: str) -> dict:
        logger.info(f"🔍 Starting validation for order: {order_id}")

        try:
            order_info = await self._get_order_info_with_stock(order_id)
            if not order_info:
                logger.error(f"❌ Order {order_id} not found")
                return {"success": False, "error": "Order not found"}

            logger.info(f"📋 Found order: Retailer={order_info['retailer_name']}, Items={order_info['item_count']}")

            agent = Agent(
                role="Order Validator",
                goal="Validate new orders for stock availability and retailer status.",
                backstory="You check if orders can be fulfilled based on stock and retailer data.",
                tools=[self._create_stock_tool(), self._create_retailer_tool()],
                llm=self.llm,           # ✅ Pass the LLM object, not a dict
                verbose=True,
                max_iter=3,
            )

            task = Task(
                description=f"""
                Validate order {order_id}:
                - Retailer: {order_info['retailer_name']}
                - Items: {order_info['items_with_quantities']}

                Steps:
                1. Check stock availability for each product
                2. Check retailer active status

                Respond ONLY with this JSON (no extra text):
                {{
                    "decision": "APPROVE",
                    "reason": "All items in stock and retailer is active",
                    "stock_summary": "1 item in stock",
                    "items": [
                        {{
                            "product_id": "...",
                            "product_name": "...",
                            "requested": 10,
                            "available": 100,
                            "status": "IN_STOCK"
                        }}
                    ]
                }}
                Decision rules:
                - APPROVE: retailer active AND all items have sufficient stock
                - REVIEW: retailer active BUT some items low/out of stock
                - REJECT: retailer inactive OR critical stock issues
                """,
                expected_output='Valid JSON with keys: decision, reason, stock_summary, items',
                agent=agent,
            )

            logger.info("🚀 Starting crew execution...")
            crew = Crew(agents=[agent], tasks=[task], verbose=False)
            result = crew.kickoff()
            result_str = str(result)

            logger.info(f"✅ Crew done. Output preview: {result_str[:200]}")
            return self._parse_result_with_stock(result_str, order_id, order_info)

        except Exception as e:
            logger.error(f"❌ Agent validation failed for {order_id}: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    # -------------------------------------------------------------------------
    # Tools - MUST BE SYNCHRONOUS for CrewAI
    # -------------------------------------------------------------------------

    def _create_stock_tool(self):
        """Create stock checking tool - synchronous wrapper for async DB calls"""
        db = self.db
        
        @tool("check_stock_with_details")
        def stock_tool(product_id: str) -> str:
            """Check available stock quantity for a product by its product_id UUID string."""
            import asyncio
            from uuid import UUID
            from sqlalchemy import select
            from app.domain.models.stock.stock import Stock
            from app.domain.models.product.product import Product
            
            logger.info(f"📦 Stock tool called for product: {product_id}")
            
            try:
                # Create new event loop for this sync context
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                async def check_stock():
                    try:
                        # Get stock
                        stmt = select(Stock).where(Stock.product_id == UUID(product_id))
                        result = await db.execute(stmt)
                        stock = result.scalar_one_or_none()
                        
                        # Get product name
                        product_stmt = select(Product).where(Product.id == UUID(product_id))
                        product_result = await db.execute(product_stmt)
                        product = product_result.scalar_one_or_none()
                        
                        product_name = product.name if product else f"Product {product_id}"
                        
                        if stock:
                            return f"✅ Product '{product_name}': {stock.stock_quantity} units available"
                        else:
                            return f"❌ Product '{product_name}': No stock record found (0 units)"
                    except Exception as e:
                        logger.error(f"Stock check error: {e}")
                        return f"❌ Error checking stock: {str(e)}"
                
                result = loop.run_until_complete(check_stock())
                loop.close()
                
                logger.info(f"📊 Stock result: {result[:120]}")
                return result
                
            except Exception as e:
                logger.error(f"Tool error: {e}")
                return f"❌ Tool error: {str(e)}"
        
        return stock_tool

    def _create_retailer_tool(self):
        """Create retailer validation tool - synchronous wrapper for async DB calls"""
        db = self.db
        
        @tool("check_retailer")
        def retailer_tool(retailer_id: str) -> str:
            """Check if a retailer is active and valid by their retailer_id UUID string."""
            import asyncio
            from uuid import UUID
            from sqlalchemy import select
            from app.domain.models.retailer.retailer import Retailer
            
            logger.info(f"👤 Retailer tool called for: {retailer_id}")
            
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                async def check_retailer():
                    try:
                        stmt = select(Retailer).where(Retailer.id == UUID(retailer_id))
                        result = await db.execute(stmt)
                        retailer = result.scalar_one_or_none()
                        
                        if retailer:
                            status = "ACTIVE" if retailer.is_active else "INACTIVE"
                            return f"✅ Retailer: {retailer.name} ({retailer.company_name}) - Status: {status}"
                        else:
                            return f"❌ Retailer {retailer_id}: Not found"
                    except Exception as e:
                        logger.error(f"Retailer check error: {e}")
                        return f"❌ Error checking retailer: {str(e)}"
                
                result = loop.run_until_complete(check_retailer())
                loop.close()
                
                logger.info(f"📊 Retailer result: {result[:120]}")
                return result
                
            except Exception as e:
                logger.error(f"Tool error: {e}")
                return f"❌ Tool error: {str(e)}"
        
        return retailer_tool

    # -------------------------------------------------------------------------
    # DB helpers
    # -------------------------------------------------------------------------

    async def _get_order_info_with_stock(self, order_id: str) -> dict | None:
        from uuid import UUID
        from sqlalchemy import select
        from app.domain.models.order.order import Order
        from app.domain.models.stock.stock import Stock

        stmt = (
            select(Order)
            .where(Order.id == UUID(order_id))
            .options(
                selectinload(Order.items),
                selectinload(Order.retailer),
            )
        )
        result = await self.db.execute(stmt)
        order = result.scalar_one_or_none()

        if not order:
            return None

        items_with_quantities = []
        stock_summary = []

        for item in order.items:
            stock_stmt = select(Stock).where(Stock.product_id == item.product_id)
            stock_result = await self.db.execute(stock_stmt)
            stock = stock_result.scalar_one_or_none()

            available = stock.stock_quantity if stock else 0
            requested = item.requested_quantity

            items_with_quantities.append(
                f"{requested}x {item.product_name} (Available: {available})"
            )
            stock_summary.append({
                "product_id": str(item.product_id),
                "product_name": item.product_name,
                "requested": requested,
                "available": available,
                "status": "IN_STOCK" if available >= requested else "OUT_OF_STOCK",
            })

        return {
            "retailer_name": order.retailer.name if order.retailer else "Unknown",
            "retailer_id": str(order.retailer_id),
            "items_with_quantities": ", ".join(items_with_quantities),
            "stock_summary": stock_summary,
            "item_count": len(order.items),
        }

    # -------------------------------------------------------------------------
    # Parsing
    # -------------------------------------------------------------------------

    def _parse_result_with_stock(self, agent_output: str, order_id: str, order_info: dict) -> dict:
        try:
            if "{" in agent_output and "}" in agent_output:
                json_start = agent_output.find("{")
                json_end = agent_output.rfind("}") + 1
                data = json.loads(agent_output[json_start:json_end])

                stock_info = {
                    "summary": data.get("stock_summary", ""),
                    "items": data.get("items") or order_info.get("stock_summary", []),
                }
                if not data.get("items"):
                    stock_info["summary"] = self._generate_stock_summary(order_info.get("stock_summary", []))

                return {
                    "success": True,
                    "order_id": order_id,
                    "decision": data.get("decision", "REVIEW"),
                    "reason": data.get("reason", "No reason provided"),
                    "stock_info": stock_info,
                    "raw_output": agent_output,
                }
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"⚠️ JSON parse failed: {e} — falling back to keyword detection")

        # Keyword fallback
        upper = agent_output.upper()
        decision = "APPROVE" if "APPROVE" in upper else ("REJECT" if "REJECT" in upper else "REVIEW")
        reason = next((l.strip() for l in agent_output.splitlines() if l.strip()), agent_output[:150])

        return {
            "success": True,
            "order_id": order_id,
            "decision": decision,
            "reason": reason[:200],
            "stock_info": {
                "items": order_info.get("stock_summary", []),
                "summary": self._generate_stock_summary(order_info.get("stock_summary", [])),
            },
            "raw_output": agent_output,
        }

    def _generate_stock_summary(self, stock_items: list) -> str:
        if not stock_items:
            return "No stock information available"
        in_stock = sum(1 for i in stock_items if i.get("status") == "IN_STOCK")
        out = len(stock_items) - in_stock
        if out == 0:
            return f"✅ All {in_stock} items in stock"
        if in_stock == 0:
            return f"❌ All {out} items out of stock"
        return f"⚠️ {in_stock} in stock, {out} out of stock"
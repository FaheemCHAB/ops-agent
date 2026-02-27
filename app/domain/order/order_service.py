# app/domain/order/order_service.py
import asyncio
import logging
from fastapi import HTTPException, status
from typing import Optional
from uuid import UUID
from datetime import datetime
import math

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.enums.order_status import OrderStatus
from app.domain.models.order.order import Order
from app.domain.models.orderItem.order_item import OrderItem
from app.domain.models.product.product import Product
from app.domain.models.stock.stock import Stock
from app.domain.order.order_repository import OrderRepository
from app.domain.orderItem.order_item_repository import OrderItemRepository
from app.domain.order.order_schema import (
    OrderCreate, OrderUpdate, OrderStatusUpdate,
    OrderListResponse, PaginatedOrderResponse, RetailerOrderResponse, RetailerOrderItemResponse
)

# Setup logging
agent_logger = logging.getLogger("order_agent")

class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.item_repo = OrderItemRepository(db)
        self.agent_enabled = True  # Feature flag
        
        agent_logger.info("OrderService initialized with agent enabled")
    
    async def create_order(self, order_data: OrderCreate, current_user) -> Order:
        """
        Create a purchase order - retailer specifies only products and quantities.
        No pricing or calculations are done at this stage.
        """
        try:
            if not order_data.items:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Order must contain at least one item"
                )

            # Create order
            order = Order(
                retailer_id=current_user.id,
                notes=order_data.notes,
                status=OrderStatus.PENDING
            )

            # Add order items (no pricing)
            for item_data in order_data.items:
                # Verify product exists
                stmt = select(Product).where(Product.id == item_data.product_id)
                result = await self.db.execute(stmt)
                product = result.scalar_one_or_none()

                if not product:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Product {item_data.product_id} not found"
                    )
                
                # Get stock for this product
                stock_stmt = select(Stock).where(Stock.product_id == product.id)
                stock_result = await self.db.execute(stock_stmt)
                stock = stock_result.scalar_one_or_none()

                available_quantity = stock.stock_quantity if stock else 0

                # Create order item with only basic info (no prices)
                order_item = OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    product_sku=getattr(product, "sku", None),
                    available_quantity=available_quantity,
                    requested_quantity=item_data.quantity
                )
                order.items.append(order_item)

            # Save order
            order = await self.order_repo.create(order)
            
            # ===========================================
            # NEW: Trigger agent validation (background)
            # ===========================================
            if self.agent_enabled:
                agent_logger.info(f"🔄 Order {order.id} created, triggering agent validation")
                asyncio.create_task(
                    self._validate_order_with_agent(order.id)
                )
                agent_logger.info(f"🎯 Agent task launched for order {order.id}")
            else:
                agent_logger.warning(f"⚠️ Agent disabled, skipping validation for order {order.id}")
            
            return order

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error creating order: {str(e)}"
            )
    
    # =========================================================================
    # AGENT METHODS - ADD THESE TO YOUR ORDER SERVICE
    # =========================================================================
    
    async def _validate_order_with_agent(self, order_id: UUID):
        """Background task: validate order with AI agent"""
        agent_logger.info(f"🚀 ========== STARTING AGENT FOR ORDER {order_id} ==========")
        
        try:
            # IMPORTANT: Create NEW database session for the agent
            from app.core.database import AsyncSessionLocal
            
            async with AsyncSessionLocal() as agent_db:
                agent_logger.info(f"📥 Importing OrderValidationAgent...")
                from app.domain.order.agent.order_validation_agent import OrderValidationAgent
                
                agent_logger.info(f"🤖 Creating agent instance with NEW database session...")
                agent = OrderValidationAgent(agent_db)  # Pass new session
                
                agent_logger.info(f"🔍 Calling agent.validate_order()...")
                result = await agent.validate_order(str(order_id))
                
                agent_logger.info(f"📋 Agent returned: success={result.get('success')}, decision={result.get('decision')}")
                
                agent_logger.info(f"📝 Applying agent decision to order...")
                # Use the agent_db session to update order
                await self._apply_agent_decision(order_id, result, agent_db)
                
                agent_logger.info(f"✅ ========== AGENT COMPLETED FOR ORDER {order_id} ==========")
        
        except ImportError as e:
            agent_logger.error(f"❌ IMPORT ERROR: Cannot import agent modules: {e}")
            agent_logger.error("💡 Check if crewai is installed: pip install crewai")
        except Exception as e:
            agent_logger.error(f"❌ AGENT FAILED for order {order_id}: {str(e)}", exc_info=True)
    
    async def _apply_agent_decision(self, order_id: UUID, agent_result: dict, db_session: AsyncSession):
        """Update order based on agent decision - use provided session"""
        try:
            # Get fresh order with the new session
            from app.domain.order.order_repository import OrderRepository
            order_repo = OrderRepository(db_session)
            
            if not agent_result.get("success"):
                agent_logger.warning(f"⚠️ Agent failed for {order_id}: {agent_result.get('error')}")
                return
            
            decision = agent_result.get("decision", "REVIEW")
            reason = agent_result.get("reason", "No reason provided")
            stock_info = agent_result.get("stock_info", {})  # Get stock info
            
            agent_logger.info(f"📊 Applying decision '{decision}' to order {order_id}")
            agent_logger.info(f"📝 Reason: {reason[:100]}")
            
            # Update order status
            order = await order_repo.get_by_id(order_id)
            if order:
                # Map decision to order status
                if decision == "APPROVE":
                    new_status = OrderStatus.ACCEPTED
                elif decision == "REJECT":
                    new_status = OrderStatus.DECLINED
                else:
                    new_status = OrderStatus.PENDING
                
                order.status = new_status
                
                # Add agent note WITH STOCK INFO
                timestamp = datetime.utcnow().strftime("%H:%M:%S")
                
                # Include stock quantities in note
                stock_note = ""
                if stock_info:
                    stock_note = f"\n📊 Stock Check: {stock_info.get('summary', '')}"
                
                agent_note = f"[AI Agent {timestamp}] {decision}: {reason}{stock_note}"
                
                if order.notes:
                    order.notes = f"{order.notes}\n{agent_note}"
                else:
                    order.notes = agent_note
                
                order.updated_at = datetime.utcnow()
                
                await order_repo.update(order)
                
                agent_logger.info(f"✅ Order {order_id} updated to {new_status}")
                
                # Print to console with stock info
                print(f"\n{'='*60}")
                print(f"🤖 AI AGENT RESULT FOR ORDER {order_id}")
                print(f"📋 Decision: {decision}")
                print(f"📝 Reason: {reason}")
                if stock_info:
                    print(f"📦 Stock Summary: {stock_info.get('summary', '')}")
                    if 'items' in stock_info:
                        for item in stock_info['items']:
                            status_emoji = "✅" if item.get('status') == 'IN_STOCK' else "❌"
                            print(f"   {status_emoji} {item.get('product_name', 'Unknown')}: Requested {item.get('requested', 0)}, Available {item.get('available', 0)}")
                print(f"🔄 Status changed to: {new_status}")
                print(f"{'='*60}\n")
                
            else:
                agent_logger.error(f"❌ Order {order_id} not found when applying agent decision")
                
        except Exception as e:
            agent_logger.error(f"❌ Failed to apply agent decision: {e}", exc_info=True)
    
    # =========================================================================
    # YOUR EXISTING METHODS (keep these as they were)
    # =========================================================================
    
    async def get_order_by_id(self, order_id: UUID, current_user) -> Order:
        """Get order by ID with authorization check"""
        order = await self.order_repo.get_by_id(order_id, include_items=True)

        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Order {order_id} not found"
            )

        if not self._can_access_order(current_user, order):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this order"
            )

        return order

    async def list_orders(
        self,
        page: int,
        page_size: int,
        status: Optional[OrderStatus],
    ) -> PaginatedOrderResponse:
        """List orders with filtering and pagination"""
        orders, total = await self.order_repo.get_all(
            page=page,
            page_size=page_size,
            status=status,
        )

        items = []
        for order in orders:
                items.append(OrderListResponse(
                    id=order.id,
                    retailer_id=order.retailer_id,
                    retailer_name=getattr(order.retailer, "name", None),
                    retailer_company_name=getattr(order.retailer, "company_name", None),
                    status=order.status,
                    created_at=order.created_at,
                    item_count=len(order.items),
                    notes=order.notes
                ))

        return PaginatedOrderResponse(
            items=items,
            total=len(items),
            page=page,
            page_size=page_size,
            total_pages=math.ceil(len(items) / page_size) if len(items) > 0 else 0
        )

    async def update_order(
        self,
        order_id: UUID,
        order_update: OrderUpdate,
        current_user
    ) -> Order:
        """Update order fields"""
        order = await self.get_order_by_id(order_id, current_user)

        if not self._can_modify_order(current_user, order):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to modify this order"
            )

        if order_update.status is not None:
            self._validate_status_transition(order.status, order_update.status)
            order.status = order_update.status

        if order_update.notes is not None:
            order.notes = order_update.notes

        order.updated_at = datetime.utcnow()
        order = await self.order_repo.update(order)
        return order

    async def update_order_status(
        self,
        order_id: UUID,
        status_update: OrderStatusUpdate,
        current_user
    ) -> Order:
        """Update order status with validation"""
        order = await self.get_order_by_id(order_id, current_user)

        if not self._can_modify_order(current_user, order):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to modify this order"
            )

        self._validate_status_transition(order.status, status_update.status)
        
        order.status = status_update.status
        if status_update.notes:
            order.notes = status_update.notes
        
        order.updated_at = datetime.utcnow()

        order = await self.order_repo.update(order)
        return order

    async def cancel_order(self, order_id: UUID, current_user):
        """Cancel an order"""
        order = await self.get_order_by_id(order_id, current_user)

        if str(order.retailer_id) != str(current_user.id) and not self._is_admin(current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the retailer can cancel this order"
            )

        if order.status not in [OrderStatus.PENDING, OrderStatus.CANCELLED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot cancel order with status {order.status}"
            )

        order.status = OrderStatus.CANCELLED
        order.updated_at = datetime.utcnow()
        await self.order_repo.update(order)

    async def get_order_summary(self, user_id: UUID, is_retailer: bool = True) -> dict:
        """Get order summary statistics (no financial totals)"""
        status_counts = await self.order_repo.count_by_status(user_id, is_retailer)
        
        return {
            "total_orders": sum(status_counts.values()),
            "pending_orders": status_counts.get(OrderStatus.PENDING, 0),
            "accepted_orders": status_counts.get(OrderStatus.ACCEPTED, 0),
            "shipped_orders": status_counts.get(OrderStatus.SHIPPED, 0),
            # Removed: total_value (no pricing in orders)
        }

    # Helper methods
    def _validate_status_transition(self, current: OrderStatus, new: OrderStatus):
        """Validate status transition"""
        allowed_transitions = {
        OrderStatus.PENDING: [OrderStatus.INVOICED, OrderStatus.CANCELLED, OrderStatus.ACCEPTED],
        OrderStatus.INVOICED: [OrderStatus.ACCEPTED, OrderStatus.DECLINED],
        OrderStatus.ACCEPTED: [OrderStatus.SHIPPED],
        OrderStatus.DECLINED: [],
        OrderStatus.SHIPPED: [],
        OrderStatus.CANCELLED: [],
    }

        if new not in allowed_transitions.get(current, []):
            raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from {current} to {new}"
        )

    def _can_access_order(self, user, order: Order) -> bool:
        """Check if user can access order"""
        return (
            self._is_admin(user) or
            str(order.retailer_id) == str(user.id)
        )

    def _can_modify_order(self, user, order: Order) -> bool:
        """Check if user can modify order"""
        if str(order.retailer_id) == str(user.id):
            return order.status == OrderStatus.PENDING
        return self._is_admin(user)

    def _is_admin(self, user) -> bool:
        """Check if admin"""
        return getattr(user, 'role', None)
    
    async def get_orders_by_retailer_id(self, retailer_id: UUID, current_user):
        if not self._is_admin(current_user) and str(current_user.id) != str(retailer_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized"
            )

        orders = await self.order_repo.get_by_retailer(retailer_id)
        
        response = []
        for order in orders:
            items = [RetailerOrderItemResponse.model_validate(item) for item in order.items]
            response.append(
                RetailerOrderResponse(
                    id=order.id,
                    retailer_id=order.retailer_id,
                    status=order.status,
                    notes=order.notes,
                    created_at=order.created_at,
                    updated_at=order.updated_at,
                    items=items
                )
            )
        return response
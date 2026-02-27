from sqlalchemy import Column, Integer, ForeignKey, DateTime,Date
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from sqlalchemy.sql import func
from app.core.database import Base  # Import Base from database.py

class Stock(Base):
    __tablename__ = "stocks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stock_quantity = Column(Integer, nullable=False, default=0)
    
    # Foreign keys with indexes for performance
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    
    # Auto-managed timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    stock_expiry = Column(Date, nullable=True)
    
    # Relationships (lazy loading by default)
    product = relationship("Product", backref="stocks")
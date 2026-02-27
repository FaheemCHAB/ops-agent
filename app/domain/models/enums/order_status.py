from enum import Enum

class OrderStatus(str, Enum):
    PENDING = "PENDING"
    INVOICED = "INVOICED"
    CANCELLED = "CANCELLED"
    SHIPPED = "SHIPPED"
    CREDIT = "CREDIT" 

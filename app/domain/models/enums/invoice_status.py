from enum import Enum

class InvoiceStatus(str, Enum):
    PENDING = "PENDING"
    GENERATED = "GENERATED"
    ACCEPTED = "ACCEPTED"
    DECLINED = "DECLINED"
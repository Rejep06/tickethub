from enum import StrEnum


class StaffRole(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"


class EventType(StrEnum):
    SPORT = "sport"
    CONCERT = "concert"
    OTHER = "other"


class EventStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    CANCELLED = "cancelled"


class SeatMapMode(StrEnum):
    GEOMETRY = "geometry"
    SIMPLE_LIST = "simple_list"


class SeatStatus(StrEnum):
    FREE = "free"
    RESERVED = "reserved"
    SOLD = "sold"


class OrderStatus(StrEnum):
    CREATED = "created"
    WAITING_PAYMENT = "waiting_payment"
    PAYMENT_PROOF_SENT = "payment_proof_sent"
    PAID = "paid"
    TICKETS_SENT = "tickets_sent"
    CANCELLED = "cancelled"


class OrderSource(StrEnum):
    BOT = "bot"
    ADMIN = "admin"


class PaymentMethod(StrEnum):
    SBP = "sbp"


class PaymentStatus(StrEnum):
    CREATED = "created"
    WAITING_PAYMENT = "waiting_payment"
    PROOF_SENT = "proof_sent"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class FileKind(StrEnum):
    PAYMENT_PROOF = "payment_proof"
    TICKET_PDF = "ticket_pdf"
    EXPORT = "export"
    OTHER = "other"


class DeliveryChannel(StrEnum):
    TELEGRAM = "telegram"
    EMAIL = "email"


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"


class AuditActorType(StrEnum):
    STAFF = "staff"
    CUSTOMER = "customer"
    SYSTEM = "system"

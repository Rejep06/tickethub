"""initial schema

Revision ID: 20260310_0001
Revises:
Create Date: 2026-03-10 00:00:01
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260310_0001"
down_revision = None
branch_labels = None
depends_on = None


staff_role = postgresql.ENUM("admin", "manager", name="staff_role", create_type=False)
event_type = postgresql.ENUM(
    "sport", "concert", "other", name="event_type", create_type=False
)
event_status = postgresql.ENUM(
    "draft",
    "published",
    "archived",
    "cancelled",
    name="event_status",
    create_type=False,
)
seat_map_mode = postgresql.ENUM(
    "geometry", "simple_list", name="seat_map_mode", create_type=False
)
seat_status = postgresql.ENUM(
    "free", "reserved", "sold", name="seat_status", create_type=False
)
order_status = postgresql.ENUM(
    "created",
    "waiting_payment",
    "payment_proof_sent",
    "paid",
    "tickets_sent",
    "cancelled",
    name="order_status",
    create_type=False,
)
order_source = postgresql.ENUM("bot", "admin", name="order_source", create_type=False)
delivery_channel = postgresql.ENUM(
    "telegram", "email", name="delivery_channel", create_type=False
)
delivery_channel_log = postgresql.ENUM(
    "telegram", "email", name="delivery_channel_log", create_type=False
)
payment_method = postgresql.ENUM("sbp", name="payment_method", create_type=False)
payment_status = postgresql.ENUM(
    "created",
    "waiting_payment",
    "proof_sent",
    "confirmed",
    "rejected",
    "expired",
    name="payment_status",
    create_type=False,
)
file_kind = postgresql.ENUM(
    "payment_proof",
    "ticket_pdf",
    "export",
    "other",
    name="file_kind",
    create_type=False,
)
audit_actor_type = postgresql.ENUM(
    "staff", "customer", "system", name="audit_actor_type", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    staff_role.create(bind, checkfirst=True)
    event_type.create(bind, checkfirst=True)
    event_status.create(bind, checkfirst=True)
    seat_map_mode.create(bind, checkfirst=True)
    seat_status.create(bind, checkfirst=True)
    order_status.create(bind, checkfirst=True)
    order_source.create(bind, checkfirst=True)
    delivery_channel.create(bind, checkfirst=True)
    delivery_channel_log.create(bind, checkfirst=True)
    payment_method.create(bind, checkfirst=True)
    payment_status.create(bind, checkfirst=True)
    file_kind.create(bind, checkfirst=True)
    audit_actor_type.create(bind, checkfirst=True)

    op.create_table(
        "staff_users",
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("role", staff_role, nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("email", name="uq_staff_users_email"),
        sa.UniqueConstraint("telegram_chat_id", name="uq_staff_users_telegram_chat_id"),
    )
    op.create_index("ix_staff_users_email", "staff_users", ["email"], unique=False)
    op.create_index("ix_staff_users_role", "staff_users", ["role"], unique=False)

    op.create_table(
        "customers",
        sa.Column("telegram_user_id", sa.BigInteger(), nullable=False),
        sa.Column("telegram_chat_id", sa.BigInteger(), nullable=True),
        sa.Column("username", sa.String(length=255), nullable=True),
        sa.Column("first_name", sa.String(length=255), nullable=True),
        sa.Column("last_name", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("telegram_user_id", name="uq_customers_telegram_user_id"),
    )
    op.create_index(
        "ix_customers_telegram_user_id", "customers", ["telegram_user_id"], unique=False
    )

    op.create_table(
        "files",
        sa.Column("kind", file_kind, nullable=False),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=255), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "uploaded_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column(
            "uploaded_by_customer_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_customer_id"], ["customers.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint("storage_path", name="uq_files_storage_path"),
    )
    op.create_index("ix_files_kind", "files", ["kind"], unique=False)

    op.create_table(
        "events",
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("event_type", event_type, nullable=False),
        sa.Column("organizer_name", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=255), nullable=True),
        sa.Column("venue_name", sa.String(length=255), nullable=True),
        sa.Column("venue_address", sa.String(length=255), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sales_start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sales_end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", event_status, nullable=False),
        sa.Column(
            "has_seat_map",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column(
            "updated_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
    )
    op.create_index("ix_events_title", "events", ["title"], unique=False)
    op.create_index("ix_events_event_type", "events", ["event_type"], unique=False)
    op.create_index("ix_events_status", "events", ["status"], unique=False)
    op.create_index("ix_events_starts_at", "events", ["starts_at"], unique=False)

    op.create_table(
        "ticket_categories",
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("price_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("stock_total", sa.Integer(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("event_id", "name", name="uq_ticket_categories_event_name"),
    )
    op.create_index(
        "ix_ticket_categories_event_id", "ticket_categories", ["event_id"], unique=False
    )

    op.create_table(
        "seat_map_versions",
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("mode", seat_map_mode, nullable=False),
        sa.Column("raw_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "created_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["created_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint(
            "event_id", "version", name="uq_seat_map_versions_event_version"
        ),
    )
    op.create_index(
        "ix_seat_map_versions_event_id", "seat_map_versions", ["event_id"], unique=False
    )
    op.create_index(
        "ix_seat_map_versions_is_active",
        "seat_map_versions",
        ["is_active"],
        unique=False,
    )

    op.create_table(
        "event_seats",
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("seat_map_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_category_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("sector_name", sa.String(length=100), nullable=True),
        sa.Column("row_label", sa.String(length=50), nullable=True),
        sa.Column("seat_number", sa.String(length=50), nullable=True),
        sa.Column("seat_label", sa.String(length=100), nullable=True),
        sa.Column("seat_code", sa.String(length=120), nullable=False),
        sa.Column("status", seat_status, nullable=False),
        sa.Column("reserved_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")
        ),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["seat_map_version_id"], ["seat_map_versions.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["ticket_category_id"], ["ticket_categories.id"], ondelete="SET NULL"
        ),
        sa.UniqueConstraint(
            "event_id",
            "seat_map_version_id",
            "seat_code",
            name="uq_event_seats_event_version_code",
        ),
    )
    op.create_index(
        "ix_event_seats_event_id", "event_seats", ["event_id"], unique=False
    )
    op.create_index(
        "ix_event_seats_ticket_category_id",
        "event_seats",
        ["ticket_category_id"],
        unique=False,
    )
    op.create_index(
        "ix_event_seats_seat_map_version_id",
        "event_seats",
        ["seat_map_version_id"],
        unique=False,
    )
    op.create_index("ix_event_seats_status", "event_seats", ["status"], unique=False)
    op.create_index(
        "ix_event_seats_is_active", "event_seats", ["is_active"], unique=False
    )
    op.create_index(
        "ix_event_seats_seat_code", "event_seats", ["seat_code"], unique=False
    )

    op.create_table(
        "orders",
        sa.Column("order_no", sa.String(length=32), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", order_status, nullable=False),
        sa.Column("source", order_source, nullable=False),
        sa.Column(
            "total_amount", sa.Numeric(12, 2), nullable=False, server_default="0"
        ),
        sa.Column("payment_deadline_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("order_no", name="uq_orders_order_no"),
    )
    op.create_index("ix_orders_order_no", "orders", ["order_no"], unique=False)
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"], unique=False)
    op.create_index("ix_orders_status", "orders", ["status"], unique=False)
    op.create_index("ix_orders_source", "orders", ["source"], unique=False)

    op.create_table(
        "order_items",
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_seat_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivery_channel", delivery_channel, nullable=True),
        sa.Column("delivery_email", sa.String(length=255), nullable=True),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["event_seat_id"], ["event_seats.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["ticket_category_id"], ["ticket_categories.id"], ondelete="RESTRICT"
        ),
    )
    op.create_index(
        "ix_order_items_order_id", "order_items", ["order_id"], unique=False
    )
    op.create_index(
        "ix_order_items_event_id", "order_items", ["event_id"], unique=False
    )
    op.create_index(
        "ix_order_items_ticket_category_id",
        "order_items",
        ["ticket_category_id"],
        unique=False,
    )
    op.create_index(
        "ix_order_items_event_seat_id", "order_items", ["event_seat_id"], unique=False
    )

    op.create_table(
        "payments",
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("method", payment_method, nullable=False),
        sa.Column("status", payment_status, nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "confirmed_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["confirmed_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"], unique=False)
    op.create_index("ix_payments_status", "payments", ["status"], unique=False)

    op.create_table(
        "payment_proofs",
        sa.Column("payment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("file_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "uploaded_by_customer_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["payment_id"], ["payments.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["uploaded_by_customer_id"], ["customers.id"], ondelete="SET NULL"
        ),
    )
    op.create_index(
        "ix_payment_proofs_payment_id", "payment_proofs", ["payment_id"], unique=False
    )
    op.create_index(
        "ix_payment_proofs_file_id", "payment_proofs", ["file_id"], unique=False
    )

    op.create_table(
        "order_item_deliveries",
        sa.Column("order_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("channel", delivery_channel_log, nullable=False),
        sa.Column("recipient_email", sa.String(length=255), nullable=True),
        sa.Column("recipient_telegram_chat_id", sa.Integer(), nullable=True),
        sa.Column("file_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_text", sa.Text(), nullable=True),
        sa.Column(
            "sent_by_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.ForeignKeyConstraint(["file_id"], ["files.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["order_item_id"], ["order_items.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["sent_by_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
    )
    op.create_index(
        "ix_order_item_deliveries_order_item_id",
        "order_item_deliveries",
        ["order_item_id"],
        unique=False,
    )

    op.create_table(
        "staff_refresh_tokens",
        sa.Column("staff_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=255), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["staff_user_id"], ["staff_users.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint("token_hash", name="uq_staff_refresh_tokens_token_hash"),
    )
    op.create_index(
        "ix_staff_refresh_tokens_staff_user_id",
        "staff_refresh_tokens",
        ["staff_user_id"],
        unique=False,
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("actor_type", audit_actor_type, nullable=False),
        sa.Column("actor_staff_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("actor_customer_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("entity_type", sa.String(length=120), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column(
            "before_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("after_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_customer_id"], ["customers.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["actor_staff_user_id"], ["staff_users.id"], ondelete="SET NULL"
        ),
    )
    op.create_index(
        "ix_audit_logs_actor_type", "audit_logs", ["actor_type"], unique=False
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index(
        "ix_audit_logs_entity_type", "audit_logs", ["entity_type"], unique=False
    )
    op.create_index(
        "ix_audit_logs_entity_id", "audit_logs", ["entity_id"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_audit_logs_entity_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity_type", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_actor_type", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index(
        "ix_staff_refresh_tokens_staff_user_id", table_name="staff_refresh_tokens"
    )
    op.drop_table("staff_refresh_tokens")

    op.drop_index(
        "ix_order_item_deliveries_order_item_id", table_name="order_item_deliveries"
    )
    op.drop_table("order_item_deliveries")

    op.drop_index("ix_payment_proofs_file_id", table_name="payment_proofs")
    op.drop_index("ix_payment_proofs_payment_id", table_name="payment_proofs")
    op.drop_table("payment_proofs")

    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_index("ix_payments_order_id", table_name="payments")
    op.drop_table("payments")

    op.drop_index("ix_order_items_event_seat_id", table_name="order_items")
    op.drop_index("ix_order_items_ticket_category_id", table_name="order_items")
    op.drop_index("ix_order_items_event_id", table_name="order_items")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_table("order_items")

    op.drop_index("ix_orders_source", table_name="orders")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_index("ix_orders_order_no", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_event_seats_seat_code", table_name="event_seats")
    op.drop_index("ix_event_seats_is_active", table_name="event_seats")
    op.drop_index("ix_event_seats_status", table_name="event_seats")
    op.drop_index("ix_event_seats_seat_map_version_id", table_name="event_seats")
    op.drop_index("ix_event_seats_ticket_category_id", table_name="event_seats")
    op.drop_index("ix_event_seats_event_id", table_name="event_seats")
    op.drop_table("event_seats")

    op.drop_index("ix_seat_map_versions_is_active", table_name="seat_map_versions")
    op.drop_index("ix_seat_map_versions_event_id", table_name="seat_map_versions")
    op.drop_table("seat_map_versions")

    op.drop_index("ix_ticket_categories_event_id", table_name="ticket_categories")
    op.drop_table("ticket_categories")

    op.drop_index("ix_events_starts_at", table_name="events")
    op.drop_index("ix_events_status", table_name="events")
    op.drop_index("ix_events_event_type", table_name="events")
    op.drop_index("ix_events_title", table_name="events")
    op.drop_table("events")

    op.drop_index("ix_files_kind", table_name="files")
    op.drop_table("files")

    op.drop_index("ix_customers_telegram_user_id", table_name="customers")
    op.drop_table("customers")

    op.drop_index("ix_staff_users_role", table_name="staff_users")
    op.drop_index("ix_staff_users_email", table_name="staff_users")
    op.drop_table("staff_users")

    audit_actor_type.drop(bind=op.get_bind(), checkfirst=True)
    file_kind.drop(bind=op.get_bind(), checkfirst=True)
    payment_status.drop(bind=op.get_bind(), checkfirst=True)
    payment_method.drop(bind=op.get_bind(), checkfirst=True)
    delivery_channel_log.drop(bind=op.get_bind(), checkfirst=True)
    delivery_channel.drop(bind=op.get_bind(), checkfirst=True)
    order_source.drop(bind=op.get_bind(), checkfirst=True)
    order_status.drop(bind=op.get_bind(), checkfirst=True)
    seat_status.drop(bind=op.get_bind(), checkfirst=True)
    seat_map_mode.drop(bind=op.get_bind(), checkfirst=True)
    event_status.drop(bind=op.get_bind(), checkfirst=True)
    event_type.drop(bind=op.get_bind(), checkfirst=True)
    staff_role.drop(bind=op.get_bind(), checkfirst=True)

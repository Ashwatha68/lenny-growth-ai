"""Initial schema — creates all core tables.

Revision ID: 0001
Revises: 
Create Date: 2026-08-01

Tables created:
  - sessions         (chat sessions / conversations)
  - messages         (individual chat messages with JSON sources)
  - artifacts        (generated HTML/Markdown/code artifacts)
  - transcript_chunks (Lenny's Podcast RAG search index — optional, loaded from YAML)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── sessions ─────────────────────────────────────────────────────────────
    op.create_table(
        "sessions",
        sa.Column("id",          sa.String(36), primary_key=True, nullable=False),
        sa.Column("title",       sa.String(255), nullable=False, server_default="New Conversation"),
        sa.Column("active_llm",  sa.String(50),  nullable=False, server_default="ollama"),
        sa.Column("model_name",  sa.String(100), nullable=False, server_default="llama3:latest"),
        sa.Column("skill_mode",  sa.String(50),  nullable=False, server_default="auto"),
        sa.Column("created_at",  sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at",  sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # ── messages ─────────────────────────────────────────────────────────────
    op.create_table(
        "messages",
        sa.Column("id",         sa.String(36), primary_key=True, nullable=False),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role",       sa.String(20),  nullable=False),   # "user" | "assistant" | "system"
        sa.Column("content",    sa.Text,        nullable=False),
        sa.Column("sources",    sa.JSON,        nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_messages_session_id", "messages", ["session_id"])

    # ── artifacts ────────────────────────────────────────────────────────────
    op.create_table(
        "artifacts",
        sa.Column("id",         sa.String(36), primary_key=True, nullable=False),
        sa.Column("session_id", sa.String(36), sa.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", sa.String(36), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=True),
        sa.Column("type",       sa.String(50),  nullable=False),   # "html" | "markdown" | "code"
        sa.Column("title",      sa.String(255), nullable=False),
        sa.Column("content",    sa.Text,        nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_artifacts_session_id", "artifacts", ["session_id"])
    op.create_index("ix_artifacts_message_id", "artifacts", ["message_id"])

    # ── transcript_chunks ─────────────────────────────────────────────────────
    op.create_table(
        "transcript_chunks",
        sa.Column("id",            sa.String(36),  primary_key=True, nullable=False),
        sa.Column("guest",         sa.String(255), nullable=False),
        sa.Column("title",         sa.String(255), nullable=False),
        sa.Column("publish_date",  sa.String(50),  nullable=True),
        sa.Column("episode_slug",  sa.String(255), nullable=False),
        sa.Column("chunk_index",   sa.Integer,     nullable=False),
        sa.Column("content",       sa.Text,        nullable=False),
    )
    op.create_index("ix_transcript_chunks_guest", "transcript_chunks", ["guest"])
    op.create_index("ix_transcript_chunks_episode_slug", "transcript_chunks", ["episode_slug"])


def downgrade() -> None:
    op.drop_table("transcript_chunks")
    op.drop_table("artifacts")
    op.drop_table("messages")
    op.drop_table("sessions")

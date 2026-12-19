"""Editable help centre with insert-only initial articles."""
from alembic import op
import sqlalchemy as sa

from app.services.help_seed_v1 import seed

revision = "20261219_04_help"
down_revision = "20261219_03_document_delivery"
branch_labels = depends_on = None


def upgrade():
    categories = op.create_table(
        "help_categories",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False),
    )
    articles = op.create_table(
        "help_articles",
        sa.Column("id", sa.String(48), primary_key=True),
        sa.Column("category_id", sa.String(48), sa.ForeignKey("help_categories.id"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("target", sa.String(96), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("published", sa.Boolean(), nullable=False),
        sa.Column("featured", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_help_articles_category", "help_articles", ["category_id", "published", "position"])
    seed(op.get_bind(), categories, articles)


def downgrade():
    raise RuntimeError("Conservare i contenuti modificati dalla sede. Ripristinare il backup per il rollback.")

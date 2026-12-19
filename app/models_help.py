from sqlalchemy import Boolean, Column, ForeignKey, Index, Integer, String, Text, event

from app.model_base import Base


class HelpCategory(Base):
    __tablename__ = "help_categories"
    id = Column(String(48), primary_key=True)
    title = Column(String(120), nullable=False)
    position = Column(Integer, nullable=False)
    published = Column(Boolean, nullable=False)


class HelpArticle(Base):
    __tablename__ = "help_articles"
    id = Column(String(48), primary_key=True)
    category_id = Column(String(48), ForeignKey("help_categories.id"), nullable=False)
    title = Column(String(160), nullable=False)
    body = Column(Text, nullable=False)
    target = Column(String(96), nullable=False)
    position = Column(Integer, nullable=False)
    published = Column(Boolean, nullable=False)
    featured = Column(Boolean, nullable=False)
    __table_args__ = (Index("ix_help_articles_category", "category_id", "published", "position"),)


@event.listens_for(HelpArticle.__table__, "after_create")
def seed_fresh_schema(table, connection, **kwargs):
    from app.services.help_seed_v1 import seed

    seed(connection, HelpCategory.__table__, table)

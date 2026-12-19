"""Single registry shared by database bootstrap and all mapped classes."""
from sqlalchemy.orm import declarative_base

Base = declarative_base()

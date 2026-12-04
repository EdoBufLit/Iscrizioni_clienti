from sqlalchemy import Column, ForeignKey, Integer

from app.db import Base


class SuperAdminAffiliationNoticeRead(Base):
    __tablename__ = "super_admin_affiliation_notice_reads"

    admin_id = Column(
        Integer, ForeignKey("admin_users.id", ondelete="CASCADE"), primary_key=True
    )
    event_id = Column(
        Integer, ForeignKey("affiliation_events.id", ondelete="CASCADE"), primary_key=True
    )

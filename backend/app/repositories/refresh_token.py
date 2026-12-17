import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken


class RefreshTokenRepository:
    """Database operations for refresh-token lifecycle records."""

    @staticmethod
    def get_by_hash(
        db: Session,
        token_hash: str,
        *,
        lock: bool = False,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash
        )
        if lock:
            statement = statement.with_for_update()
        return db.scalar(statement)

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> RefreshToken:
        token_record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        db.add(token_record)
        db.flush()
        return token_record

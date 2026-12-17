from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_token,
    verify_password,
    verify_token,
)
from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import TokenResponse


class AuthService:
    """Authentication and persisted refresh-token lifecycle operations."""

    def __init__(
        self,
        user_repository: type[UserRepository] = UserRepository,
        refresh_token_repository: type[RefreshTokenRepository] = (
            RefreshTokenRepository
        ),
    ) -> None:
        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository

    def login(
        self,
        db: Session,
        *,
        email: str,
        password: str,
    ) -> TokenResponse:
        user = self.user_repository.get_by_email(db, email.lower())
        if (
            user is None
            or not user.is_active
            or not verify_password(password, user.hashed_password)
        ):
            raise AuthenticationException()

        return self._issue_token_pair(db, user)

    def rotate_refresh_token(
        self,
        db: Session,
        refresh_token: str,
    ) -> TokenResponse:
        payload = verify_token(refresh_token, expected_type="refresh")
        if payload is None:
            raise AuthenticationException("Invalid or expired refresh token.")

        user_id = self._subject_id(payload)
        token_record = self.refresh_token_repository.get_by_hash(
            db,
            hash_token(refresh_token),
            lock=True,
        )
        user = self.user_repository.get_by_id(db, user_id)
        now = datetime.now(UTC)

        if (
            token_record is None
            or token_record.revoked_at is not None
            or self._as_utc(token_record.expires_at) <= now
            or user is None
            or not user.is_active
        ):
            raise AuthenticationException("Invalid or expired refresh token.")

        token_record.revoked_at = now
        return self._issue_token_pair(db, user)

    def revoke_refresh_token(self, db: Session, refresh_token: str) -> None:
        payload = verify_token(refresh_token, expected_type="refresh")
        if payload is None:
            return

        token_record = self.refresh_token_repository.get_by_hash(
            db,
            hash_token(refresh_token),
            lock=True,
        )
        if token_record is not None and token_record.revoked_at is None:
            token_record.revoked_at = datetime.now(UTC)
            db.commit()

    def _issue_token_pair(self, db: Session, user: User) -> TokenResponse:
        access_token = create_access_token(str(user.id))
        refresh_token = create_refresh_token(str(user.id))
        payload = verify_token(refresh_token, expected_type="refresh")
        expiration = payload.get("exp") if payload is not None else None
        if not isinstance(expiration, (int, float)):
            raise RuntimeError("Generated refresh token has no valid expiry.")

        self.refresh_token_repository.create(
            db,
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=datetime.fromtimestamp(expiration, UTC),
        )
        db.commit()
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
        )

    @staticmethod
    def _subject_id(payload: dict[str, object]) -> UUID:
        subject = payload.get("sub")
        try:
            if not isinstance(subject, str):
                raise ValueError
            return UUID(subject)
        except ValueError:
            raise AuthenticationException(
                "Invalid or expired refresh token."
            ) from None

    @staticmethod
    def _as_utc(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)

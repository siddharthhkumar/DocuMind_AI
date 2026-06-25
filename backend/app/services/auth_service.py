"""Authentication service handling database operations for users."""

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.db.models import User
from app.models.auth import UserCreate, UserUpdate

logger = structlog.get_logger(__name__)


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """
    Retrieve a user from the database by email address.
    """
    try:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    except Exception as e:
        logger.error("Error retrieving user by email", email=email, error=str(e))
        raise


async def create_user(db: AsyncSession, user_create: UserCreate) -> User:
    """
    Create a new user record in the database.
    Hashes the user's password before persisting.
    """
    try:
        hashed_pwd = hash_password(user_create.password)
        db_user = User(
            email=user_create.email,
            hashed_password=hashed_pwd,
            full_name=user_create.full_name,
        )
        db.add(db_user)
        # Session commit is called here, though the get_db dependency can roll back if commit raises an error.
        await db.commit()
        await db.refresh(db_user)
        logger.info("User created successfully", user_id=str(db_user.id), email=db_user.email)
        return db_user
    except Exception as e:
        logger.error("Error creating user", email=user_create.email, error=str(e))
        await db.rollback()
        raise


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User | None:
    """
    Authenticate a user.
    Returns the User object if credentials match, else None.
    """
    user = await get_user_by_email(db, email)
    if not user:
        logger.warning("Authentication failed: User not found", email=email)
        return None

    if not verify_password(password, user.hashed_password):
        logger.warning("Authentication failed: Incorrect password", email=email)
        return None

    logger.info("User authenticated successfully", user_id=str(user.id), email=user.email)
    return user


async def update_user(db: AsyncSession, db_user: User, user_update: UserUpdate) -> User:
    """
    Update an existing user's record in the database.
    Properly hashes password if a new password is provided.
    """
    try:
        update_data = user_update.model_dump(exclude_unset=True)

        if "password" in update_data and update_data["password"]:
            db_user.hashed_password = hash_password(update_data["password"])

        if "email" in update_data:
            db_user.email = update_data["email"]

        if "full_name" in update_data:
            db_user.full_name = update_data["full_name"]

        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        logger.info("User updated successfully", user_id=str(db_user.id))
        return db_user
    except Exception as e:
        logger.error("Error updating user", user_id=str(db_user.id), error=str(e))
        await db.rollback()
        raise

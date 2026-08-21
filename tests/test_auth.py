from app.services.auth_service import get_password_hash, verify_password, create_access_token
from jose import jwt
from app.config import settings


def test_password_hashing():
    pwd = "secretpassword123"
    hashed = get_password_hash(pwd)
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_jwt_creation_and_decoding():
    token = create_access_token({"sub": "test@example.com"})
    assert isinstance(token, str)
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert payload.get("sub") == "test@example.com"

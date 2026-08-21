from services.auth_service import hash_password, verify_password, create_access_token

def test_bcrypt_fix():
    print("Testing fixed bcrypt hashing...")
    pwd = "my_secret_password_123!"
    hashed = hash_password(pwd)
    print(f"Hashed result: {hashed}")
    assert verify_password(pwd, hashed) is True, "Verification failed"
    assert verify_password("wrong_password", hashed) is False, "Invalid password passed verification"
    print("Bcrypt hashing & verification working cleanly!")

    print("Testing long password truncation handling (> 72 bytes)...")
    long_pwd = "a" * 100
    long_hashed = hash_password(long_pwd)
    assert verify_password(long_pwd, long_hashed) is True, "Long password verification failed"
    print("Long password handling passed!")

if __name__ == "__main__":
    test_bcrypt_fix()

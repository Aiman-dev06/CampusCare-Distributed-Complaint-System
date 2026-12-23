
from security import hash_password, verify_password

password = "Test123"

saved_hash = hash_password(password)

print("Password Hash:", saved_hash)
print("Correct Password:", verify_password("Test123", saved_hash))
print("Wrong Password:", verify_password("Wrong123", saved_hash))

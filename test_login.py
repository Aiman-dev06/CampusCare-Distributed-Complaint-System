
from getpass import getpass
from auth import login_user

print("===== LOGIN TEST =====")

username = input("Username: ")
password = getpass("Password: ")

user = login_user(username, password)

if user:
    print("\nLOGIN SUCCESSFUL!")
    print("Name:", user["full_name"])
    print("Role:", user["role"])
    print("Campus:", user["campus"])
else:
    print("\nInvalid username or password.")

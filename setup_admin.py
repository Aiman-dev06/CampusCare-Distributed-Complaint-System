
from getpass import getpass
from auth import create_user

print("Create Main Admin Account")

full_name = input("Admin Name: ")
username = input("Admin Username: ")
password = getpass("Admin Password: ")

if create_user(full_name, username, password, "admin", "MAIN"):
    print("\nAdmin account created successfully!")
else:
    print("\nAdmin account could not be created.")

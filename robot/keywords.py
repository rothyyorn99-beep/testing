from robot.api.deco import keyword

class MyKeywords:
    def __init__(self):
        self.logged_in = False

    def open_application(self):
        print("✅ Opening the application...")

    def login_with_credentials(self, username, password):
        print(f"🔑 Logging in with: {username} / {password}")
        # Fake validation
        if username == "admin" and password == "1234":
            self.logged_in = True
            print("✔️ Login successful")
        else:
            print("❌ Login failed")

    def verify_login_successful(self):
        if self.logged_in:
            print("✔️ User is logged in")
        else:
            raise AssertionError("❌ User not logged in!")

    def search_item(self, item):
        print(f"🔍 Searching for: {item}")

    def verify_search_results(self):
        print("📄 Search results verified!")

    def close_application(self):
        print("❌ Closing the application...")

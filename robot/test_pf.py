import os
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

CHROMEDRIVER_PATH = r"D:\project\jmeter\robot\chromedriver.exe"
BASE_PROFILE_DIR = r"D:\project\jmeter\robot\selenium_profiles"

# Create 10 profiles
PROFILE_NAMES = [f"Profile_{i+1}" for i in range(10)]

def create_profile(profile_name, remote_port=9222):
    """Create a fresh Chrome profile folder"""
    profile_path = Path(BASE_PROFILE_DIR) / profile_name
    profile_path.mkdir(parents=True, exist_ok=True)  # create folder if not exists

    options = Options()
    options.add_argument(f"--user-data-dir={profile_path}")
    options.add_argument(f"--profile-directory={profile_name}")
    options.add_argument(f"--remote-debugging-port={remote_port}")
    options.add_argument("--headless=new")  # headless mode: initialize profile
    options.add_argument("--disable-gpu")

    # Launch Chrome briefly to initialize the profile
    driver = webdriver.Chrome(service=Service(CHROMEDRIVER_PATH), options=options)
    print(f"[DEBUG] Created profile: {profile_name}")
    driver.quit()  # close immediately

def main():
    for i, profile in enumerate(PROFILE_NAMES):
        create_profile(profile, remote_port=9222 + i)

if __name__ == "__main__":
    main()

import os
import subprocess
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

# Path to chromedriver
CHROMEDRIVER_PATH = r"D:\project\jmeter\robot\chromedriver.exe"

# Original Chrome user data dir
DEFAULT_USER_DATA_DIR = r"C:\Users\rothy.yorn\AppData\Local\Google\Chrome\User Data"

# Custom directory for Selenium to avoid DevTools error
CUSTOM_USER_DATA_BASE = r"D:\project\jmeter\robot"

def kill_chromedriver():
    """Kill existing ChromeDriver processes"""
    print("[DEBUG] Killing ChromeDriver processes...")
    try:
        subprocess.run("taskkill /f /im chromedriver.exe", shell=True, check=True)
    except subprocess.CalledProcessError:
        print("[DEBUG] No chromedriver.exe found.")


def launch_chrome(profile_name="Profile 3"):
    """Launch Chrome with a safe non-default user-data-dir"""
    print(f"[DEBUG] Verifying profile path: {DEFAULT_USER_DATA_DIR}\\{profile_name}")
    profile_path = Path(DEFAULT_USER_DATA_DIR) / profile_name

    if not profile_path.exists():
        raise FileNotFoundError(f"Profile {profile_name} not found!")

    # Create custom dir for Selenium
    custom_dir = Path(CUSTOM_USER_DATA_BASE) / profile_name.replace(" ", "_")
    custom_dir.mkdir(parents=True, exist_ok=True)

    print(f"[DEBUG] Using custom dir: {custom_dir}")

    options = Options()
    options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    # ✅ Use custom dir to avoid DevTools error
    options.add_argument(f"--user-data-dir={custom_dir}")
    options.add_argument(f"--profile-directory={profile_name}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--remote-debugging-port=9222")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-features=CloudMessaging")


    print("[DEBUG] Attempting to launch Chrome...")
    service = Service(CHROMEDRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def main():
    kill_chromedriver()
    driver = launch_chrome("Default")
    driver.get("https://www.google.com")
    time.sleep(300)
    driver.quit()


if __name__ == "__main__":
    print("[DEBUG] Starting debug process...")
    main()

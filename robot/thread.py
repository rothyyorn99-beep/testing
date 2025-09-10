import os
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from concurrent.futures import ThreadPoolExecutor
import threading

# Paths
CHROMEDRIVER_PATH = r"D:\project\jmeter\robot\chromedriver.exe"
BASE_PROFILE_DIR = r"D:\project\jmeter\robot\selenium_profiles"

# Max concurrent Chrome instances
MAX_CONCURRENT = 3  # change this to limit number of Chrome running simultaneously
semaphore = threading.Semaphore(MAX_CONCURRENT)

# Lock for printing
print_lock = threading.Lock()

def launch_chrome(profile_name, remote_port):
    profile_path = Path(BASE_PROFILE_DIR) / profile_name
    profile_path.mkdir(parents=True, exist_ok=True)

    options = Options()
    options.add_argument(f"--user-data-dir={profile_path}")
    options.add_argument(f"--profile-directory={profile_name}")
    options.add_argument(f"--remote-debugging-port={remote_port}")
    options.add_argument("--disable-notifications")
    options.add_argument("--disable-blink-features=AutomationControlled")

    # Acquire semaphore before launching Chrome
    with semaphore:
        with print_lock:
            print(f"[WORKING] Launching Chrome: {profile_name}")

        driver = webdriver.Chrome(service=Service(CHROMEDRIVER_PATH), options=options)
        driver.get("https://www.google.com")
        time.sleep(10)  # simulate work
        driver.quit()

        with print_lock:
            print(f"[ENDED] Chrome closed: {profile_name}")

def main():
    profiles_input = input("Enter profile names separated by comma: ")
    profile_names = [p.strip() for p in profiles_input.split(",") if p.strip()]

    if not profile_names:
        print("No profiles provided. Exiting.")
        return

    # Launch profiles in threads
    with ThreadPoolExecutor(max_workers=len(profile_names)) as executor:
        for i, profile in enumerate(profile_names):
            executor.submit(launch_chrome, profile, 9222 + i)
            time.sleep(5)

if __name__ == "__main__":
    main()

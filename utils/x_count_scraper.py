
import time
import os
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def login_to_x(driver, username=None, password=None):
    """Login to X (Twitter) using credentials from .env or parameters"""
    if not username:
        username = os.getenv("X_USERNAME")
    if not password:
        password = os.getenv("X_PASSWORD")
    
    if not username or not password:
        print("No X login credentials found")
        return False
    
    try:
        print("Attempting to login to X...")
        driver.get("https://x.com/login")
        
        wait = WebDriverWait(driver, 15)
        
        # Fill username
        username_input = wait.until(
            EC.presence_of_element_located((By.XPATH, "//input[@autocomplete='username']"))
        )
        username_input.clear()
        username_input.send_keys(username)
        
        # Click Next
        next_button = driver.find_element(By.XPATH, "//span[text()='Next']")
        next_button.click()
        time.sleep(2)
        
        # Fill password
        password_input = wait.until(
            EC.presence_of_element_located((By.XPATH, "//input[@name='password']"))
        )
        password_input.clear()
        password_input.send_keys(password)
        
        # Click Login
        login_button = driver.find_element(By.XPATH, "//span[text()='Log in']")
        login_button.click()
        
        # Wait for login completion
        wait.until(
            EC.any_of(
                EC.presence_of_element_located((By.XPATH, "//span[text()='Home']")),
                EC.presence_of_element_located((By.XPATH, "//a[@aria-label='Profile']")),
                EC.presence_of_element_located((By.XPATH, "//nav[@role='navigation']"))
            )
        )
        print("Successfully logged into X")
        time.sleep(3)
        return True
        
    except Exception as e:
        print(f"Login failed: {e}")
        return False

def parse_count_text(count_text):
    """Convert count text like '1.2K', '278', '1M' to actual numbers"""
    if not count_text:
        return 0
    
    # Remove commas and spaces
    count_text = count_text.replace(',', '').replace(' ', '').upper()
    
    try:
        if 'K' in count_text:
            number = float(count_text.replace('K', ''))
            return int(number * 1000)
        elif 'M' in count_text:
            number = float(count_text.replace('M', ''))
            return int(number * 1000000)
        elif 'B' in count_text:
            number = float(count_text.replace('B', ''))
            return int(number * 1000000000)
        else:
            return int(count_text)
    except ValueError:
        return 0

def get_x_user_counts(driver, username, auto_login=True):
    """
    Get follower and following counts for X user
    Returns tuple: (followers_count, following_count)
    """
    username = username.lstrip('@')
    
    try:
        # Login if enabled
        if auto_login:
            login_success = login_to_x(driver)
            if not login_success:
                print("Login failed, proceeding without login")
        
        # Navigate to profile
        profile_url = f"https://x.com/{username}"
        print(f"Getting counts for: {profile_url}")
        driver.get(profile_url)
        time.sleep(5)
        
        wait = WebDriverWait(driver, 15)
        
        # Check if profile exists
        error_selectors = [
            "//span[contains(text(), \"This account doesn't exist\")]",
            "//span[contains(text(), 'User not found')]",
            "//span[contains(text(), 'These Tweets are protected')]",
            "//span[contains(text(), 'Something went wrong')]"
        ]
        
        for selector in error_selectors:
            if driver.find_elements(By.XPATH, selector):
                raise Exception(f"Profile error or not found: {username}")
        
        # Look for follower/following counts
        followers_count = 0
        following_count = 0
        
        # Multiple strategies to find counts
        count_selectors = [
            # Strategy 1: Direct links to followers/following pages
            "//a[contains(@href, '/followers')]//span",
            "//a[contains(@href, '/following')]//span",
            # Strategy 2: Look for specific count patterns
            "//span[contains(@class, 'css-1jxf684')]",
            # Strategy 3: Numbers near "Followers" and "Following" text
            "//span[contains(text(), 'Followers')]/preceding-sibling::span",
            "//span[contains(text(), 'Following')]/preceding-sibling::span"
        ]
        
        # Try to find followers count
        for selector in ["//a[contains(@href, '/followers')]//span", 
                        "//span[contains(text(), 'Followers')]/..//span"]:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for element in elements:
                    text = element.text.strip()
                    # Check if it's a number pattern
                    if text and (text.isdigit() or any(char in text for char in ['K', 'M', 'k', 'm', '.', ','])):
                        if not text.lower() in ['followers', 'following', 'posts', 'tweets']:
                            parsed = parse_count_text(text)
                            if parsed > 0 and followers_count == 0:
                                followers_count = parsed
                                print(f"Found followers count: {text} -> {parsed}")
                                break
            except Exception:
                continue
        
        # Try to find following count
        for selector in ["//a[contains(@href, '/following')]//span",
                        "//span[contains(text(), 'Following')]/..//span"]:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                for element in elements:
                    text = element.text.strip()
                    if text and (text.isdigit() or any(char in text for char in ['K', 'M', 'k', 'm', '.', ','])):
                        if not text.lower() in ['followers', 'following', 'posts', 'tweets']:
                            parsed = parse_count_text(text)
                            if parsed > 0 and following_count == 0:
                                following_count = parsed
                                print(f"Found following count: {text} -> {parsed}")
                                break
            except Exception:
                continue
        
        # Alternative approach: look for the profile stats section
        if followers_count == 0 or following_count == 0:
            try:
                # Look for all numeric spans and try to match them with context
                numeric_spans = driver.find_elements(By.XPATH, "//span[text()[matches(., '^[0-9,.KMB]+$', 'i')]]")
                
                for span in numeric_spans:
                    try:
                        text = span.text.strip()
                        parsed = parse_count_text(text)
                        
                        # Check parent/sibling elements for context
                        parent_text = span.find_element(By.XPATH, "./..").text.lower()
                        
                        if 'followers' in parent_text and followers_count == 0:
                            followers_count = parsed
                        elif 'following' in parent_text and following_count == 0:
                            following_count = parsed
                            
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"Alternative parsing failed: {e}")
        
        print(f"Final counts for @{username}: {followers_count} followers, {following_count} following")
        return followers_count, following_count
        
    except Exception as e:
        raise Exception(f"Failed to get X counts for @{username}: {str(e)}")
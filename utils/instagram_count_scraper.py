import time
import os
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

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

def login_to_instagram(driver, username=None, password=None):
    """Login to Instagram using credentials from .env or parameters"""
    if not username:
        username = os.getenv("INSTA_USERNAME")
    if not password:
        password = os.getenv("INSTA_PASSWORD")
    
    if not username or not password:
        print("No Instagram login credentials found")
        return False
    
    try:
        print("Attempting to login to Instagram...")
        driver.get("https://www.instagram.com/accounts/login/")
        
        wait = WebDriverWait(driver, 15)
        
        # Wait for login form
        username_input = wait.until(
            EC.presence_of_element_located((By.NAME, "username"))
        )
        password_input = driver.find_element(By.NAME, "password")
        
        # Fill credentials
        username_input.clear()
        username_input.send_keys(username)
        password_input.clear()
        password_input.send_keys(password)
        
        # Click login button
        login_button = driver.find_element(By.XPATH, "//button[@type='submit']")
        login_button.click()
        
        # Wait for login to complete - look for main page elements
        try:
            wait.until(
                EC.any_of(
                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/direct/')]")),
                    EC.presence_of_element_located((By.XPATH, "//svg[@aria-label='Home']")),
                    EC.presence_of_element_located((By.XPATH, "//span[text()='Search']"))
                )
            )
            print("Successfully logged into Instagram")
            time.sleep(3)
            return True
        except TimeoutException:
            # Check if login failed due to verification or other issues
            if driver.find_elements(By.XPATH, "//div[contains(text(), 'We suspect automated behavior')]"):
                raise Exception("Instagram detected automated behavior - account may be temporarily restricted")
            elif driver.find_elements(By.XPATH, "//div[contains(text(), 'Sorry, your password was incorrect')]"):
                raise Exception("Incorrect Instagram credentials")
            else:
                print("Login may have failed - timeout waiting for home elements")
                return False
            
    except Exception as e:
        print(f"Instagram login failed: {e}")
        return False

def get_instagram_user_counts(driver, username, auto_login=True):
    """
    Get follower and following counts for Instagram user
    Returns tuple: (followers_count, following_count)
    """
    username = username.lstrip('@')
    
    try:
        # Login if enabled
        if auto_login:
            login_success = login_to_instagram(driver)
            if not login_success:
                print("Login failed, proceeding without login (results may be limited)")
        
        # Navigate to profile
        profile_url = f"https://www.instagram.com/{username}/"
        print(f"Getting counts for: {profile_url}")
        driver.get(profile_url)
        time.sleep(5)
        
        wait = WebDriverWait(driver, 15)
        
        # Check if profile exists or is private
        error_indicators = [
            "//span[contains(text(), 'Sorry, this page')]",
            "//h2[contains(text(), 'This account is private')]",
            "//span[contains(text(), 'User not found')]"
        ]
        
        for selector in error_indicators:
            if driver.find_elements(By.XPATH, selector):
                # Check if it's just a private account
                if "private" in selector:
                    print("Account is private, trying to get basic counts...")
                else:
                    raise Exception(f"Profile not found or error: {username}")
        
        followers_count = 0
        following_count = 0
        
        # Instagram profile stats are typically in a specific structure
        # Look for the profile stats section
        stats_selectors = [
            # Modern Instagram structure
            "//a[contains(@href, '/followers/')]",
            "//a[contains(@href, '/following/')]",
            # Alternative selectors for count text
            "//span[contains(text(), 'followers')]/../span",
            "//span[contains(text(), 'following')]/../span"
        ]
        
        # Try to find followers count
        try:
            # Look for followers link or text
            followers_elements = driver.find_elements(By.XPATH, 
                "//a[contains(@href, '/followers/')]//span | //span[contains(text(), 'followers')]/preceding-sibling::span")
            
            for element in followers_elements:
                text = element.text.strip()
                if text and (text.replace(',', '').isdigit() or any(char in text for char in ['K', 'M', 'k', 'm'])):
                    parsed = parse_count_text(text)
                    if parsed > 0:
                        followers_count = parsed
                        print(f"Found followers count: {text} -> {parsed}")
                        break
        except Exception as e:
            print(f"Error finding followers count: {e}")
        
        # Try to find following count
        try:
            following_elements = driver.find_elements(By.XPATH, 
                "//a[contains(@href, '/following/')]//span | //span[contains(text(), 'following')]/preceding-sibling::span")
            
            for element in following_elements:
                text = element.text.strip()
                if text and (text.replace(',', '').isdigit() or any(char in text for char in ['K', 'M', 'k', 'm'])):
                    parsed = parse_count_text(text)
                    if parsed > 0:
                        following_count = parsed
                        print(f"Found following count: {text} -> {parsed}")
                        break
        except Exception as e:
            print(f"Error finding following count: {e}")
        
        # Alternative approach: look for profile header section
        if followers_count == 0 or following_count == 0:
            try:
                # Instagram often has stats in header section
                header_section = driver.find_element(By.XPATH, "//header")
                stats_text = header_section.text
                
                # Look for patterns like "1,234 followers" or "567 following"
                import re
                
                followers_match = re.search(r'([\d,KM.]+)\s*followers', stats_text, re.IGNORECASE)
                if followers_match and followers_count == 0:
                    followers_count = parse_count_text(followers_match.group(1))
                    print(f"Found followers from text: {followers_match.group(1)} -> {followers_count}")
                
                following_match = re.search(r'([\d,KM.]+)\s*following', stats_text, re.IGNORECASE)
                if following_match and following_count == 0:
                    following_count = parse_count_text(following_match.group(1))
                    print(f"Found following from text: {following_match.group(1)} -> {following_count}")
                    
            except Exception as e:
                print(f"Alternative parsing failed: {e}")
        
        # Last resort: look for any numbers that might be counts
        if followers_count == 0 or following_count == 0:
            try:
                # Find all elements that contain numbers
                numeric_elements = driver.find_elements(By.XPATH, 
                    "//span[text()[matches(., '^[0-9,KM.]+$')]] | //a[text()[matches(., '^[0-9,KM.]+$')]]")
                
                for element in numeric_elements:
                    try:
                        text = element.text.strip()
                        if text:
                            parsed = parse_count_text(text)
                            
                            # Try to determine if it's followers or following based on position/context
                            parent_text = element.find_element(By.XPATH, "../..").text.lower()
                            
                            if 'followers' in parent_text and followers_count == 0:
                                followers_count = parsed
                            elif 'following' in parent_text and following_count == 0:
                                following_count = parsed
                                
                    except Exception:
                        continue
                        
            except Exception as e:
                print(f"Last resort parsing failed: {e}")
        
        print(f"Final counts for @{username}: {followers_count} followers, {following_count} following")
        return followers_count, following_count
        
    except Exception as e:
        raise Exception(f"Failed to get Instagram counts for @{username}:   {str(e)}")
    
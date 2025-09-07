import os
import requests
import time
from typing import Dict, Optional
from dotenv import load_dotenv

load_dotenv()

class TwitterAPIClient:
    """
    TwitterAPI.io client for accessing Twitter user statistics
    Focused on getting follower/following counts for user segmentation
    """
    
    def __init__(self):
        self.api_token = os.getenv("TWITTERAPI_TOKEN") or os.getenv("TWITTERAPI_KEY")
        if not self.api_token:
            raise ValueError("TWITTERAPI_TOKEN (or TWITTERAPI_KEY) not found in environment variables")
        
        self.base_url = "https://api.twitterapi.io/twitter"
        self.headers = {
            "x-api-key": self.api_token,
            "Content-Type": "application/json"
        }
    
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """
        Get user information including follower/following counts
        """
        username = username.lstrip('@')
        
        # Try user lookup endpoint first
        url = f"{self.base_url}/user/lookup"
        params = {"userName": username}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data and data.get('code') == 0 and data.get('data'):
                user_data = data['data']
                return {
                    'data': {
                        'id': user_data.get('id_str') or user_data.get('id'),
                        'username': user_data.get('screen_name') or username,
                        'public_metrics': {
                            'followers_count': user_data.get('followers_count', 0),
                            'following_count': user_data.get('friends_count', 0),
                            'tweet_count': user_data.get('statuses_count', 0)
                        }
                    }
                }
            
            # If direct lookup fails, try getting counts via followers endpoint
            print(f"Direct lookup failed, trying followers endpoint...")
            return self._get_counts_via_followers(username)
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                raise Exception("TwitterAPI.io rate limit exceeded. Please wait before making more requests or check your account quota.")
            elif e.response.status_code == 402:
                raise Exception("TwitterAPI.io payment required. Please add a payment method to your account.")
            else:
                print(f"HTTP error: {e}")
                return self._get_counts_via_followers(username)
        except requests.exceptions.RequestException as e:
            print(f"User lookup failed: {e}")
            return self._get_counts_via_followers(username)
    
    def _get_counts_via_followers(self, username: str) -> Optional[Dict]:
        """
        Fallback method to get counts by querying followers endpoint
        """
        url = f"{self.base_url}/user/followers"
        params = {"userName": username, "limit": 1}
        
        try:
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            if data and data.get('code') == 0:
                # Extract total count from response
                total_followers = data.get('data', {}).get('total_count', 0)
                
                # Now try following endpoint
                following_url = f"{self.base_url}/user/followings"
                following_response = requests.get(following_url, headers=self.headers, params=params)
                total_following = 0
                
                if following_response.status_code == 200:
                    following_data = following_response.json()
                    if following_data and following_data.get('code') == 0:
                        total_following = following_data.get('data', {}).get('total_count', 0)
                
                return {
                    'data': {
                        'id': f'user_{username}',
                        'username': username,
                        'public_metrics': {
                            'followers_count': total_followers,
                            'following_count': total_following
                        }
                    }
                }
            
            return None
            
        except requests.exceptions.RequestException as e:
            print(f"Followers endpoint failed: {e}")
            return None
    
    def check_api_status(self) -> Dict:
        """
        Check if API is working by testing with a simple request
        """
        try:
            # Test with a known account
            test_data = self.get_user_by_username("elonmusk")
            
            if test_data and test_data.get('data'):
                return {
                    'status': 'connected',
                    'message': 'TwitterAPI.io connection successful'
                }
            else:
                return {
                    'status': 'error',
                    'message': 'API request failed - check your token'
                }
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                return {
                    'status': 'rate_limited',
                    'message': 'TwitterAPI.io rate limit exceeded'
                }
            elif e.response.status_code == 402:
                return {
                    'status': 'payment_required',
                    'message': 'TwitterAPI.io requires payment - add payment method to your account'
                }
            else:
                return {
                    'status': 'error',
                    'message': f'HTTP error: {e.response.status_code}'
                }
        except Exception as e:
            return {
                'status': 'error',
                'message': f'Connection failed: {str(e)}'
            }
                
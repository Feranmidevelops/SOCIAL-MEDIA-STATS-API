from flask import Flask, request, jsonify
import os
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

@app.route("/api/user-stats", methods=["GET"])
def get_user_stats():
    """
    API endpoint to get follower and following counts for user segmentation
    
    Parameters:
    - platform: 'x' or 'instagram'
    - username: username without @ symbol
    - method: 'api' or 'webscraping' (for X only, default: api)
    
    Returns:
    {
        "status": "success|error",
        "data": {
            "username": "username",
            "platform": "x|instagram", 
            "followers_count": 1234,
            "following_count": 567,
            "segment": "micro|macro|mega|celebrity"
        },
        "message": "description",
        "timestamp": "2025-01-01T12:00:00Z"
    }
    """
    
    platform = request.args.get("platform")
    username = request.args.get("username")
    method = request.args.get("method", "api")
    
    # Validation
    if not platform or not username:
        return jsonify({
            "status": "error",
            "message": "Missing required parameters: platform and username",
            "data": None
        }), 400
    
    if platform not in ["x", "instagram"]:
        return jsonify({
            "status": "error", 
            "message": "Platform must be 'x' or 'instagram'",
            "data": None
        }), 400
    
    username = username.lstrip('@')
    
    try:
        if platform == "x":
            if method == "api":
                followers_count, following_count = get_x_counts_api(username)
            else:
                followers_count, following_count = get_x_counts_scraping(username)
        else:  # instagram
            followers_count, following_count = get_instagram_counts_scraping(username)
        
        # Determine user segment based on follower count
        segment = determine_user_segment(followers_count)
        
        return jsonify({
            "status": "success",
            "data": {
                "username": username,
                "platform": platform,
                "followers_count": followers_count,
                "following_count": following_count,
                "segment": segment
            },
            "message": f"Successfully retrieved stats for @{username}",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e),
            "data": None,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }), 500

def determine_user_segment(followers_count):
    """Segment users based on follower count"""
    if followers_count < 1000:
        return "nano"
    elif followers_count < 10000:
        return "micro"
    elif followers_count < 100000:
        return "macro" 
    elif followers_count < 1000000:
        return "mega"
    else:
        return "celebrity"

def get_x_counts_api(username):
    """Get X follower/following counts using TwitterAPI.io"""
    try:
        from utils.twitterapi_client import TwitterAPIClient
        client = TwitterAPIClient()
        
        # Get user info which should include counts
        user_data = client.get_user_by_username(username)
        
        if user_data and user_data.get('data'):
            metrics = user_data['data'].get('public_metrics', {})
            followers_count = metrics.get('followers_count', 0)
            following_count = metrics.get('following_count', 0)
            return followers_count, following_count
        else:
            raise Exception("User not found or API error")
            
    except Exception as e:
        error_msg = str(e)
        if "rate limit" in error_msg.lower() or "429" in error_msg:
            raise Exception("TwitterAPI.io rate limit exceeded. Wait a few minutes or check your account quota.")
        elif "payment required" in error_msg.lower() or "402" in error_msg:
            raise Exception("TwitterAPI.io requires payment. Add a payment method to your account.")
        else:
            raise Exception(f"TwitterAPI.io error: {error_msg}")

def get_x_counts_scraping(username):
    """Get X follower/following counts using web scraping"""
    try:
        from utils.driver_setup import create_driver
        from utils.x_count_scraper import get_x_user_counts
        
        driver = create_driver(headless=True)
        try:
            return get_x_user_counts(driver, username)
        finally:
            driver.quit()
            
    except Exception as e:
        raise Exception(f"X scraping error: {str(e)}")

def get_instagram_counts_scraping(username):
    """Get Instagram follower/following counts using web scraping"""
    try:
        from utils.driver_setup import create_driver
        from utils.instagram_count_scraper import get_instagram_user_counts
        
        driver = create_driver(headless=True)
        try:
            return get_instagram_user_counts(driver, username)
        finally:
            driver.quit()
            
    except Exception as e:
        raise Exception(f"Instagram scraping error: {str(e)}")

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "message": "Social Media Stats API is running",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    })

@app.route("/api/test-connection", methods=["GET"])
def test_connection():
    """Test API connections"""
    results = {}
    
    # Test TwitterAPI.io
    try:
        from utils.twitterapi_client import TwitterAPIClient
        client = TwitterAPIClient()
        status = client.check_api_status()
        results["twitterapi"] = status
    except Exception as e:
        results["twitterapi"] = {"status": "error", "message": str(e)}
    
    # Test web scraping capability
    try:
        from utils.driver_setup import create_driver
        driver = create_driver(headless=True)
        driver.quit()
        results["webscraping"] = {"status": "ready", "message": "WebDriver working"}
    except Exception as e:
        results["webscraping"] = {"status": "error", "message": str(e)}
    
    return jsonify({
        "status": "success",
        "connections": results,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    })

if __name__ == "__main__":
    print("Starting Social Media Stats API...")
    print("Endpoints:")
    print("  GET /api/user-stats?platform=x&username=elonmusk")
    print("  GET /api/health")
    print("  GET /api/test-connection")
    app.run(debug=True, host='0.0.0.0', port=5000)
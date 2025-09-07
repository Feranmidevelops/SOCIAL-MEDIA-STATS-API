Social Media Stats API
Flask API for retrieving follower and following counts from X (Twitter) and Instagram for user segmentation analysis.
Overview
Takes a social media username and returns follower count, following count, and user segment classification (nano/micro/macro/mega/celebrity).
Setup

Install dependencies:
bashpip install -r requirements.txt

Configure .env file:
TWITTERAPI_TOKEN=your_twitterapi_io_token
X_USERNAME=your_x_email@gmail.com
X_PASSWORD=your_x_password
INSTA_USERNAME=your_instagram_username
INSTA_PASSWORD=your_instagram_password

Run the API:
bashpython app.py


Usage
Main Endpoint
GET /api/user-stats
Parameters:

platform (required): x or instagram
username (required): username without @ symbol
method (optional): api or webscraping (X only)

Example:
bashcurl "http://localhost:5000/api/user-stats?platform=x&username=elonmusk&method=webscraping"
Response:
json{
  "status": "success",
  "data": {
    "username": "elonmusk",
    "platform": "x",
    "followers_count": 165000000,
    "following_count": 500,
    "segment": "celebrity"
  },
  "message": "Successfully retrieved stats for @elonmusk",
  "timestamp": "2025-01-01T12:00:00Z"
}
Other Endpoints

/api/health - Health check
/api/test-connection - Test connections

User Segments
SegmentFollower Rangenano< 1,000micro1,000 - 9,999macro10,000 - 99,999mega100,000 - 999,999celebrity1,000,000+
Rate Limits
The TwitterAPI.io service currently has rate limits affecting the method=api option. Adding a payment method to your TwitterAPI.io account resolves this issue.
Workaround: Use method=webscraping for X data, which works without external APIs.
Code Examples
Python:
pythonimport requests

response = requests.get("http://localhost:5000/api/user-stats", params={
    "platform": "x",
    "username": "jack",
    "method": "webscraping"
})

data = response.json()
if data['status'] == 'success':
    segment = data['data']['segment']
    followers = data['data']['followers_count']
    print(f"User segment: {segment}, Followers: {followers:,}")
JavaScript:
javascriptfetch('http://localhost:5000/api/user-stats?platform=instagram&username=cristiano')
  .then(response => response.json())
  .then(data => {
    if (data.status === 'success') {
      console.log(`Segment: ${data.data.segment}`);
      console.log(`Followers: ${data.data.followers_count.toLocaleString()}`);
    }
  });
Recommended Usage
Use web scraping methods for production:
bashcurl "http://localhost:5000/api/user-stats?platform=x&username=jack&method=webscraping"
curl "http://localhost:5000/api/user-stats?platform=instagram&username=cristiano"

Web scraping is more reliable as it doesn't depend on external API quotas.

Production Deployment
bashpip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
Error Responses

json{
  "status": "error",
  "message": "User not found or account private",
  "data": null,
  "timestamp": "2025-01-01T12:00:00Z"
}


File Structure
social-media-stats-api/
├── app.py
├── requirements.txt
├── .env
├── README.md
└── utils/
    ├── driver_setup.py
    ├── twitterapi_client.py
    ├── x_count_scraper.py
    └── instagram_count_scraper.py
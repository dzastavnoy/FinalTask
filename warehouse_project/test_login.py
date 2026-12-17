import urllib.request
import json

# Test login
url = "http://localhost:80/api/v1/auth"
data = json.dumps({"login": "admin", "password": "admin123"}).encode()
req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")

try:
    resp = urllib.request.urlopen(req)
    body = json.loads(resp.read())
    print(f"Status: {resp.status}")
    print(f"Response: {json.dumps(body, indent=2)}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    print(f"Status: {e.code}")
    print(f"Response: {body}")

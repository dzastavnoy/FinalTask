import urllib.request
import json

# Check OpenAPI spec
try:
    resp = urllib.request.urlopen("http://localhost:80/openapi.json")
    spec = json.loads(resp.read())
    print("Registered routes:")
    for path, methods in spec.get("paths", {}).items():
        for method in methods:
            print(f"  {method.upper()} {path}")
except Exception as e:
    print(f"Error: {e}")

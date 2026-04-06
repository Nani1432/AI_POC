import requests
import json

url = "http://localhost:8000/query"
payload = {"prompt": "Show me the top 5 most expensive products in Electronics"}
headers = {"Content-Type": "application/json"}

try:
    response = requests.post(url, json=payload, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Error: {e}")

"""
diag.py - 直接打 REST API 診斷 Azure 404 問題
"""
import urllib.request
import json, os
from dotenv import load_dotenv

load_dotenv()

ENDPOINT = os.environ["AZURE_DOC_INTELLIGENCE_ENDPOINT"].rstrip("/")
KEY = os.environ["AZURE_DOC_INTELLIGENCE_KEY"]

print(f"Endpoint: {ENDPOINT}")
print(f"Key (first 8): {KEY[:8]}...")
print()

def check(label, url):
    req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": KEY})
    try:
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read())
            print(f"[OK] {label}")
            for m in data.get("value", []):
                print(f"  - {m['modelId']}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"[FAIL {e.code}] {label}")
        print(f"  {body}")
    print()

# 新版 SDK 路徑
check("documentintelligence 2024-02-29-preview",
      f"{ENDPOINT}/documentintelligence/documentModels?api-version=2024-02-29-preview")

# 舊版 Form Recognizer 路徑
check("formrecognizer 2023-07-31",
      f"{ENDPOINT}/formrecognizer/documentModels?api-version=2023-07-31")

# 標準 Cognitive Services info
check("cognitive services info",
      f"{ENDPOINT}/cognitiveservices/accounts")

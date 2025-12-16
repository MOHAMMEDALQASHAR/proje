import os
import requests

TEMPLATES = {
    "200": "https://upload.wikimedia.org/wikipedia/commons/9/9c/100_T%C3%BCrk_Liras%C4%B1_front.jpg", # Placeholder if 200 not found easily, let's use list
}

# Better URLs (Direct links to static images)
# Using identifying features (Front faces)
URLS = {
    "200": "https://upload.wikimedia.org/wikipedia/commons/e/ea/200_T%C3%BCrk_Liras%C4%B1_front.jpg",
    "100": "https://upload.wikimedia.org/wikipedia/commons/9/9c/100_T%C3%BCrk_Liras%C4%B1_front.jpg",
    "50":  "https://upload.wikimedia.org/wikipedia/commons/1/12/50_T%C3%BCrk_Liras%C4%B1_front.jpg",
    "20":  "https://upload.wikimedia.org/wikipedia/commons/5/5f/20_T%C3%BCrk_Liras%C4%B1_front.jpg",
    "10":  "https://upload.wikimedia.org/wikipedia/commons/d/dd/10_T%C3%BCrk_Liras%C4%B1_front.jpg",
    "5":   "https://upload.wikimedia.org/wikipedia/commons/b/b6/5_T%C3%BCrk_Liras%C4%B1_front.jpg"
}

# Fallback Generic URLs if above fail (Wikipedia often reliable)
# Note: For SIFT, even a clean digital image is "okay", but real Photos are better. 
# These wikimedia ones are "scans" which are perfect for SIFT templates.

def download_templates():
    save_dir = "currency_templates"
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    print("⬇️  Downloading Currency Templates...")
    
    headers = {'User-Agent': 'Mozilla/5.0'}

    for val, url in URLS.items():
        try:
            print(f"   Downloading {val} TL...")
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                path = os.path.join(save_dir, f"{val}.jpg")
                with open(path, 'wb') as f:
                    f.write(response.content)
                print(f"   ✅ Saved: {path}")
            else:
                print(f"   ❌ Failed {val} TL: Status {response.status_code}")
        except Exception as e:
            print(f"   ❌ Error {val} TL: {e}")

if __name__ == "__main__":
    download_templates()

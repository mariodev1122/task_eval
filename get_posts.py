
import os
import json
import time
import requests
from dotenv import load_dotenv

load_dotenv()

BEARER_TOKEN = os.getenv("X_BEARER_TOKEN")

OUTPUT_FILE = "post_data.json"
TARGET_POSTS = 1000
MAX_RESULTS = 100

# Recent Search: latest 7 days
API_URL = "https://api.x.com/2/tweets/search/recent"

# Broad English-language search, excluding replies and retweets
SEARCH_QUERY = "lang:en -is:reply -is:retweet"


def save_posts(posts):
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)


def collect_posts():
    if not BEARER_TOKEN:
        raise ValueError("X_BEARER_TOKEN is missing from .env")

    headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}"
    }

    params = {
        "query": SEARCH_QUERY,
        "max_results": MAX_RESULTS,
        "tweet.fields": "created_at,entities,lang,author_id,public_metrics"
    }

    posts = []
    seen_ids = set()
    next_token = None

    print("Starting X post collection...")

    while len(posts) < TARGET_POSTS:

        if next_token:
            params["next_token"] = next_token
        else:
            params.pop("next_token", None)

        response = requests.get(
            API_URL,
            headers=headers,
            params=params,
            timeout=30
        )

        if response.status_code == 429:
            print("Rate limit reached. Waiting 60 seconds...")
            time.sleep(60)
            continue

        if response.status_code != 200:
            print("X API error:", response.status_code)
            print(response.text)
            break

        result = response.json()

        for item in result.get("data", []):

            post_id = item.get("id")

            if not post_id or post_id in seen_ids:
                continue

            seen_ids.add(post_id)

            text = item.get("text", "")

            # Preserve hashtags returned by X's API
            entities = item.get("entities") or {}
            hashtag_entities = entities.get("hashtags") or []

            real_hashtags = [
                hashtag.get("tag")
                for hashtag in hashtag_entities
                if hashtag.get("tag")
            ]

            post = {
                "id": post_id,
                "title": "",
                "content": text,
                "hashtags": real_hashtags,
                "created_at": item.get("created_at"),
                "author_id": item.get("author_id"),
                "lang": item.get("lang"),
                "public_metrics": item.get("public_metrics", {})
            }

            posts.append(post)

            if len(posts) >= TARGET_POSTS:
                break

        save_posts(posts)

        print(f"Collected {len(posts)}/{TARGET_POSTS} posts")

        next_token = result.get("meta", {}).get("next_token")

        if not next_token:
            print("No more recent posts available.")
            break

    save_posts(posts)

    print("\nCollection completed.")
    print("Total posts:", len(posts))
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    collect_posts()

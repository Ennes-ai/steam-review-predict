from Collect_Spy import games
import json
import requests
import time
import os 
from dotenv import load_dotenv
import psycopg
import pprint
from pathlib import Path


def connect_database():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
)
    
def extract_game_tags(raw, appid):
    if not raw["appid"] and not raw["tags"]:
        return {
            "appid": appid,
            "tags": None
        }
    else:
        return {
            "success": True,
            "appid": appid,
            "tags": raw.get("tags", [])
        }

def collect_game_tags(url, appid_list):
    out_dir = Path("data/Tags")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    done = {int(p.stem) for p in out_dir.glob("*.json")}
    todo = [a for a in appid_list if a not in done]
    
    jumps = []
    
    for index,appid in enumerate(todo):
        deneme = 0
        while deneme < 3:
            try:
                response = requests.get(url = url,
                                        params ={"request": "appdetails", "appid": appid},
                                        timeout=30)
            except requests.exceptions.RequestException as e:
                print(f"Request failed for appid {appid}: {e}")
                time.sleep(10)
                deneme += 1
                continue
            
            if response.status_code == 200:
                data = extract_game_tags(raw = response.json(),appid = appid)
                print(f"{index+1}. Data for appid {appid} collected successfully remaining is {len(todo)- index + 1}.")
                path = out_dir / f"{appid}.json"
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                break
            elif response.status_code == 429:
                print(f"Rate limit exceeded for appid {appid}. Retrying...")
                deneme += 1
                if deneme > 3:
                    jumps.append((index, appid))
                    print(f"Skipping appid {appid} after 3 retries due to rate limiting.")
                    break
                time.sleep(60)
            elif response.status_code == 500:
                print(f"Server error for appid {appid}. Retrying...")
                deneme += 1
                continue
            else:
                print(f"Failed to collect data for appid {appid}. Status code: {response.status_code}. Retrying...")
                deneme += 1
                time.sleep(10)
        time.sleep(1) 
    
    if jumps:
        print("The following appids were skipped due to rate limiting:")
        for index, todo in jumps:
            print(f"Index: {index}, AppID: {todo}")
    else:
        print("All game tags have been collected and saved successfully.")

            
def get_appid_list(cur):
    cur.execute("""
                SELECT g.appid
                FROM games g
                JOIN review_stats r ON r.appid = g.appid
                WHERE r.positive + r.negative >= 50;
                """)
    response = cur.fetchall()
    return [row[0] for row in response]


if __name__ == "__main__":
    load_dotenv()
    with connect_database() as conn:
            with conn.cursor() as cur:
                game_appid_list = get_appid_list(cur=cur)
                collect_game_tags(
                    url="https://steamspy.com/api.php",
                    appid_list=game_appid_list,
                    )
    
import requests
import json
import pprint
from pathlib import Path
import DataBase
from datetime import date , datetime
import time
from dotenv import load_dotenv
import os
import psycopg



def connect_database():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
)



def extract_data(raw, appid):
    if not raw[str(appid)]["success"]:
         return {
             "appid": appid, 
             "success": False
             }
     
    else:
        data = raw[str(appid)]["data"]
        return {
            "success": True,
            "appid": appid,
            "name": data.get("name"),
            "is_free": data.get("is_free"),
            "required_age": data.get("required_age"),
            "release_date" : data.get("release_date", {}),
            "categories" : data.get("categories"),
            "platforms" : data.get("platforms"),
            "type" : data.get("type"),
            "supported_languages": data.get("supported_languages"),
            "content_descriptors" : data.get("content_descriptors", {}),
            "pc_requirements" : data.get("pc_requirements", {}),
            "short_description" : data.get("short_description"),
            "genres" : data.get("genres"),
            "developer": data.get("developers"),
            "publisher": data.get("publishers"),
        }
        

def get_appid_list(cur):
    cur.execute("""
                SELECT g.appid
                FROM games g
                JOIN review_stats r ON r.appid = g.appid
                WHERE r.positive + r.negative >= 50;
                """)
    response = cur.fetchall()
    return [row[0] for row in response]

def get_game_details_and_save(game_appid_list,url,jump : bool = False):
    jumps = []
    
    out_dir = Path("data/Store")
    out_dir.mkdir(parents=True, exist_ok=True)

    done = {int(p.stem) for p in out_dir.glob("*.json")}
    todo = [a for a in game_appid_list if a not in done]

    print(f"toplam: {len(game_appid_list)}, bitmis: {len(done)}, kalan: {len(todo)}")
    for index , appid in enumerate(todo):
        deneme = 0
        while deneme <= 3:
            try:
                response = requests.get(url = url, params ={"appids": appid, "cc": "us", "l": "english"}, timeout = 10)
            except requests.exceptions.RequestException as e:
                print(f"Request failed for appid {appid}: {e}. Retrying...")
                time.sleep(5)
                deneme += 1
                continue
            if response.status_code == 200:
                data = extract_data(response.json(), appid)
                
                print(f"{index+1}. Data for appid {appid} collected successfully remaining is {len(todo)- index + 1}.")
                
                path = Path("data/Store") / f"{appid}.json"
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False,indent=2)
                break
            elif response.status_code == 429:
                deneme += 1
                if deneme > 3:
                    jumps.append((index, appid))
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

        time.sleep(1)  # Sleep for 1 second between requests to avoid hitting the rate limit
    
    if jumps:
        print("The following appids were skipped due to rate limiting:")
        for index, todo in jumps:
            print(f"Index: {index}, AppID: {todo}")
    else:
        print("All game details have been collected and saved successfully.")

def parse_gamedetails_data():
    files = sorted(Path("data/Store").glob("*.json"))
    game_details_list = []
    for file in files:
        with open(file,"r", encoding="utf-8") as f:
            data = json.load(f)
        
        game_details_list.append(data)
    return game_details_list
        
def clear_gamedetails_data(game_list):
    def clear_date(date_str):
        d = date_str
        if not d:
            game_dic["release_date"]["date"] = None
        else:
            try:
                game_dic["release_date"]["date"] = datetime.strptime(d, "%b %d, %Y").date()
        
            except Exception as e:
                print(f"Error parsing  : {e}")
                game_dic["release_date"]["date"] = None
    empty_genres = 0
    genres_set = set()
    genre_appids = set()
    appid_date = set()
    for game_dic in game_list:
        if not game_dic.get("success"):
            continue
        
        if not game_dic["release_date"]:
            game_dic["release_date"] = {"coming_soon": None, "date": None}
        else:
            clear_date(game_dic["release_date"]["date"])
            appid_date.add(( game_dic["release_date"]["date"],game_dic["appid"]))

        if game_dic["genres"] is None or not isinstance(game_dic["genres"], list):
            empty_genres += 1
            game_dic["genres"] = []
        else:
            for genre in game_dic["genres"]:
                genres_set.add((int(genre["id"]),genre["description"]))
                genre_appids.add((game_dic["appid"],int(genre["id"])))
    result = DataBase.set_genres(genre_set = genres_set)
    result_game_genre = DataBase.set_game_genres(genre_set = genre_appids)
    result_appid_date = DataBase.update_games_release_date(game_list = appid_date)
    if result:
        print("Genres inserted successfully.")
    else:
        print("No new genres were inserted.")
        
    if result_game_genre:
        print("Game genres inserted successfully.")
    else:
        print("No new game genres were inserted.")
        
    if result_appid_date:
        print("Games release dates updated successfully.")
    else:
        print("No games release dates were updated.")
    print(f" genres len: {len(genre_appids)}")
    print(f"Empty genres count: {empty_genres}")
    print(f"Unique genres count: {len(genres_set)}")
    print(f"Unique genres: {sorted(genres_set, key=lambda x: x[0])}")
if __name__ == "__main__":
    load_dotenv()
    """with connect_database() as conn:
        with conn.cursor() as cur:
            game_appid_list = get_appid_list(cur=cur)
            get_game_details_and_save(
                game_appid_list=game_appid_list,
                url="https://store.steampowered.com/api/appdetails/",
                jump=False) """  
    game_details_list = parse_gamedetails_data()
    clear_gamedetails_data(game_details_list)
    none_count = sum(1 for g in game_details_list
                 if g.get("success") and g["release_date"]["date"] is None)
    print((none_count))
                
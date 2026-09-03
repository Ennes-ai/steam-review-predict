from Collect_Spy import games
import json
import requests
import time
import os 
from dotenv import load_dotenv
import psycopg
import pprint


def connect_database():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
)

def collect_game_tags(url, appid_list):
    for appid in appid_list:
        response = requests.get(url = url,
                                params ={"request": "appdetails", "appid": appid},
                                timeout=30)
        if response.status_code == 200:
            data = response.json()
            pprint.pprint(data)
            break
            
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
                    url="https://store.steampowered.com/api/appdetails/",
                    appid_list=game_appid_list,
                    )
    
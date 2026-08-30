from dotenv import load_dotenv
import psycopg
import os
from Collect_Spy import games

game = games()
game = game.liste

load_dotenv()

with psycopg.connect(
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    dbname=os.getenv("DB_NAME"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
) as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT version()")
        print(cur.fetchone())
        
        
def set_developers(game_list):

    developers = set()
    
    for game in game_list:
        developers.add(game["developer"])
    print(len(developers))
    
    
if __name__ == "__main__":
    game_list = games().liste
    set_developers(game_list)
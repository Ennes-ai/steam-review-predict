from dotenv import load_dotenv
import psycopg
from psycopg import sql
import os
from Collect_Spy import games



def connect_database():
    load_dotenv()
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),) 

def update_games_release_date(game_list, cur = None) -> bool:
    try:
        if not cur:
            with connect_database() as conn:
                with conn.cursor() as cur:
                    query = sql.SQL("""
                            UPDATE games SET release_date = %s WHERE appid = %s
                        """)
                        
                    cur.executemany(    
                            query,
                            list(game_list)
                        )
                    return cur.rowcount > 0
        else:
            query = sql.SQL("""
                UPDATE games SET release_date = %s WHERE appid = %s
                            """)
                                    
            cur.executemany(    
                query,
                list(game_list) 
                        )
            return cur.rowcount > 0
    except Exception as e:
        print(f"Error inserting genres: {e}")
        raise

def set_game_genres(genre_set : set, cur = None)-> bool:
    try:
        if not cur:
            with connect_database() as conn:
                with conn.cursor() as cur:
                    query = sql.SQL("""
                        INSERT INTO game_genres (appid, genre_id)
                        VALUES (%s, %s)
                        ON CONFLICT (genre_id,appid) DO NOTHING
                    """)
                    
                    cur.executemany(    
                        query,
                        list(genre_set)
                    )
                    return cur.rowcount > 0
        else:
            query = sql.SQL("""
                INSERT INTO genres (appid, genre_id)
                VALUES (%s, %s)
                ON CONFLICT (genre_id,appid) DO NOTHING
            """)
            
            cur.executemany(
                query,
                list(genre_set)
            )
            return cur.rowcount > 0
    except Exception as e:
        print(f"Error inserting genres: {e}")
        raise


def set_genres(genre_set : set, cur = None)-> bool:
    try:
        if not cur:
            with connect_database() as conn:
                with conn.cursor() as cur:
                    query = sql.SQL("""
                        INSERT INTO genres (genre_id, genre_name)
                        VALUES (%s, %s)
                        ON CONFLICT (genre_id) DO NOTHING
                    """)
                    
                    cur.executemany(
                        query,
                        list(genre_set)
                    )
                    return cur.rowcount > 0
        else:
            query = sql.SQL("""
                INSERT INTO genres (genre_id, genre_name)
                VALUES (%s, %s)
                ON CONFLICT (genre_id) DO NOTHING
            """)
            
            cur.executemany(
                query,
                list(genre_set)
            )
            return cur.rowcount > 0
    except Exception as e:
        print(f"Error inserting genres: {e}")
        raise
def set_developers(game_list , cur , column_name , table_name , name_col, id_col):
    lookup = set()
    
    for game in game_list:
        if game[column_name]:
            lookup.add(game[column_name])
  
    query = sql.SQL("""
        INSERT INTO {table} ({name_col})
        VALUES (%s)
        ON CONFLICT ({name_col}) DO NOTHING
    """).format(
        table = sql.Identifier(table_name),
        name_col = sql.Identifier(name_col)
        
    )
    
    
    cur.executemany(
    query,
    [(d,) for d in lookup]
)
    
    
    
    lookup_query  = sql.SQL("""
    SELECT {id_col}, {name_col} FROM {table}                            
                            """).format(
                                table = sql.Identifier(table_name),
                                name_col = sql.Identifier(name_col),
                                id_col = sql.Identifier(id_col)
                            )
    
    cur.execute(lookup_query)
    response = cur.fetchall()
    dic = {name: row_id for row_id, name in response}
    
    assert len(lookup) == len(dic) , "Lenght error! must be equal."
    return dic

def set_games(game_list, cur, dev_lookup, pub_lookup):
    rows = []
    for game in game_list:
        rows.append((
            game["appid"],
            game["name"],
            game["initialprice"],
            dev_lookup.get(game["developer"]),
            pub_lookup.get(game["publisher"]),
        ))

    cur.executemany(
        """
        INSERT INTO games (appid, name, initial_price, developer_id, publisher_id)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (appid) DO NOTHING
        """,
        rows
    )
            
def set_review_stats(game_list,cur,snapshot_date):
    rows = []
    for game in game_list:
            rows.append((
                game["appid"],
                game["positive"],
                game["negative"],
                game["owners_low"],
                game["owners_high"],
                snapshot_date
            ))
    
    cur.executemany(
            """
            INSERT INTO review_stats (appid, positive, negative, owners_low, owners_high, snapshot_date)
            VALUES (%s, %s, %s, %s, %s,%s)
            ON CONFLICT (appid, snapshot_date) DO NOTHING
            """,
            rows
        )
    
    
    
if __name__ == "__main__":
    isTrue =  load_dotenv()
    if isTrue:
        game_obj = games()
        game_list = game_obj.liste
        snapshot = game_obj.get_snapshot_date()
        with connect_database() as conn:
            with conn.cursor() as cur:
                dev_lookup = set_developers(game_list, cur, "developer", "developers", "developer_name", "developer_id")
                pub_lookup = set_developers(game_list, cur, "publisher", "publishers", "publisher_name", "publisher_id")
                set_games(game_list,cur,dev_lookup,pub_lookup)
                set_review_stats(game_list,cur,snapshot)
        
    else:
        raise(ValueError("env is not loaded"))
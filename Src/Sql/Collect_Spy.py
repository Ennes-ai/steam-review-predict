import requests
import json
import pandas as pd
import json
from pathlib import Path
import time
from collections import Counter
from collections import defaultdict
from datetime import date




class games():
    def __init__(self,url = "https://steamspy.com/api.php",start_page = 0,end_page = 50):
        self.url = url 
        self.start_page = start_page
        self.end_page = end_page

        self.liste = self.clean_games(liste=self.parse_json())

    def load_data(self):
        now_page = self.start_page
        while True:
            if not now_page == self.end_page:
                response = requests.get(self.url, params={"request": "all", "page": now_page}, timeout=30)
                
                if response.status_code != 200:
                    break

                data = response.json()
                if not data:
                    break
                else:
                    with open(f"data/raw/spy_page_{now_page}.json", "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False, indent=2)
                now_page +=1
                time.sleep(10)
            else:
                break

        
    def clean_games(self,liste):
        def clean_row(name):
            if not name:
                return None
            else:
                dev = name.split(",")[0].strip()   
                if dev:
                    return dev
            
        name_of = ["price","initialprice","discount"]
        for dic in liste:
            for name in name_of:
                if not dic[name]:
                    dic[name] = None if not name == "discount" else 0
                else:
                    dic[name] = int(dic[name])
                    
            if dic["owners"] is not None:
                owner_min , owner_max = self.parse_owners(dic["owners"])
                dic["owners_low"] = owner_min
                dic["owners_high"] = owner_max

            
            dic["developer"] = clean_row(dic["developer"])
            dic["publisher"] = clean_row(dic["publisher"])

        return liste

    
    def parse_owners(self,owners_str):
        try:
            splitted_str = owners_str.split("..")
            a = []
            for i in range(len(splitted_str)):
                a.append(int(splitted_str[i].replace(",","")))
            a = tuple(a)
            return a[0] , a[1]
                
        except Exception as e:
            return (None,None)
    
    
    def parse_json(self):
        liste = []
        files = sorted(Path("data/raw").glob("spy_page_*.json"))

        for f in files:
            
            with open(file=f, mode="r", encoding="utf-8") as file:
                data = json.load(file)

            for key, item in data.items():
                liste.append(item)

        return liste
    
    def get_snapshot_date(self):
        files = sorted(Path("data/raw").glob("spy_page_*.json"))
        return date.fromtimestamp(files[0].stat().st_mtime)
    
    def  get_appid_list(self):
            return [game["appid"] for game in self.liste if game["positive"] + game["negative"] >= 50]

if __name__ == "__main__":
    liste = games(url = "https://steamspy.com/api.php", start_page=3 , end_page=50)
    liste.parse_json()
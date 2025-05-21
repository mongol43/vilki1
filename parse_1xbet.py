import requests
import json
import time

from datetime import timedelta, datetime, date
from threading import Thread

def log_debug_1xbet(msg):
    with open('debug_1xbet.txt', 'a', encoding='utf-8') as f:
        f.write(f'{datetime.now()} | {msg}\n')

log_debug_1xbet('=== Script started ===')

def open_urls():
    urls = []
    try:
        with open('url_1xbet.txt', 'r') as f:
            for line in f.readlines():
                line = line.strip()
                if line != '':
                    urls.append(line)
    except Exception as e:
        log_debug_1xbet(f'Ошибка в [open_urls] => {e}')
        
    return urls

def connect_site():
    """ Подключение к 1xbet/melbet """
    global host
    
    r = None
    i = 0    
    while i < 3:
        all_url = open_urls()
        if len(all_url) != 0:            
            try:
                host = all_url[-1].strip().split("//")[1].split("/")[0]
            except:                
                host = all_url[-1].strip()
            url = f'https://{host}/service-api/LiveFeed/Web/GetSportsV2?country=1'
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
                'Accept': 'application/json, text/plain, */*',
                'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
                'Accept-Encoding': 'gzip, deflate',
                'Referer': f'https://{host}/ru/live/',
                'content-type': 'application/json',
                'x-requested-with': 'XMLHttpRequest',
                'Connection': 'keep-alive',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-origin',
                }   
        
            try:
                r = requests.get(url, headers=headers, timeout=7)
                log_debug_1xbet(f'connect_site: status={r.status_code}, url={url}')
                try:
                    log_debug_1xbet(f'connect_site: json sample: {r.json()}')
                except Exception as e:
                    log_debug_1xbet(f'connect_site: error parsing json: {e}')
                if r.status_code == 200:                                    
                    break
                else:
                    i+=1
                    time.sleep(1)                
                    continue        
            
            except Exception as e:
                log_debug_1xbet(f'Ошибка зеркала 1xbet: {e}')                
                i+=1            
        
        else:
            log_debug_1xbet('зеркало 1xbet не найдено')
            i+=1
    
    return r


def get_category_games():
    sp_disc = []
    r = connect_site()
    if r:
        try:
            dannie_jsons = r.json()
            log_debug_1xbet(f'get_category_games: json sample: {dannie_jsons}')
            for dannie_json in dannie_jsons.get('Value', []):
                sport_id = dannie_json['SSI']
                sp_disc.append(sport_id)
        except Exception as e:
            log_debug_1xbet(f'get_category_games: error parsing json: {e}')
    sp_disc.sort()
    return sp_disc


def get_all_matches_id():
    global host
    
    sp_disc = get_category_games()
    sp_id = []
    if len(sp_disc)!=0:    
        url = f"https://{host}/service-api/LiveFeed/Web/GetChampsV2?subSports={str(sp_disc).replace('[','').replace(']','').replace(' ','').strip()}&country=1"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'content-type': 'application/json',
            'x-requested-with': 'XMLHttpRequest',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            }
        r = None
        i = 0
        while i<3:
            try:
                r = requests.get(url, headers=headers, timeout=7)
                log_debug_1xbet(f'get_all_matches_id: status={r.status_code}, url={url}')
                try:
                    log_debug_1xbet(f'get_all_matches_id: json sample: {r.json()}')
                except Exception as e:
                    log_debug_1xbet(f'get_all_matches_id: error parsing json: {e}')
                if r.status_code == 200:                                    
                    break
                else:
                    i += 1
                    time.sleep(1)                
                    continue
            except Exception as e:
                log_debug_1xbet(f'get_all_matches_id: error: {e}')
                i += 1
                continue
        if r:
            try:
                dannie_jsons = r.json()
                log_debug_1xbet(f'get_all_matches_id: champs json sample: {dannie_jsons}')
                for dannie_json in dannie_jsons.get('Value', []):
                    dannie_id = dannie_json['LI']
                    sp_id.append(dannie_id)
            except Exception as e:
                log_debug_1xbet(f'get_all_matches_id: error parsing champs json: {e}')
    sp_id.sort()
    return sp_id


def poisk_matchey_1xbet():
    global host
    sp_matches = []
    def get_urls_match2(sp_urls_site, l_name):
        for sp in sp_urls_site:
            if sp[0].upper() in l_name.upper():
                return sp[1]
    sp_id = get_all_matches_id()
    sp_urls_site = []  
    if len(sp_id) != 0:
        champs = str(sp_id).replace('[','').replace(']','').replace(' ','').strip()
        url = f'https://{host}/service-api/LiveFeed/Web/GetGamesV2?champs={champs}&country=1'
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'content-type': 'application/json',
            'x-requested-with': 'XMLHttpRequest',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            }
        r = None
        i = 0
        while i < 3:
            try:
                r = requests.get(url, headers=headers, timeout=7)
                log_debug_1xbet(f'poisk_matchey_1xbet: status={r.status_code}, url={url}')
                try:
                    log_debug_1xbet(f'poisk_matchey_1xbet: json sample: {r.json()}')
                except Exception as e:
                    log_debug_1xbet(f'poisk_matchey_1xbet: error parsing json: {e}')
                if r.status_code == 200:                                    
                    break
                else:
                    i += 1
                    time.sleep(1)                
                    continue
            except Exception as e:
                log_debug_1xbet(f'poisk_matchey_1xbet: error: {e}')
                i += 1
                continue
        if r:
            try:
                dannie_jsons = r.json()
                log_debug_1xbet(f'poisk_matchey_1xbet: games json sample: {dannie_jsons}')
                for dannie_json in dannie_jsons.get('Value', []):
                    name_game = dannie_json['LE']
                    games = dannie_json['G']
                    for game in games:
                        try:
                            data_m = datetime.fromtimestamp(game['S']).strftime('%d.%m.%Y %H:%M')
                            home = game['O1E']
                            away = game['O2E']
                            kefs = ['','','']
                            dannie_kefs = game['E']
                            for kef in dannie_kefs:
                                try:
                                    if kef['T'] == 1:
                                        kefs[0] = kef['C']
                                    if kef['T'] == 3:
                                        kefs[2] = kef['C']
                                except: pass
                            match_id = game['I']
                            ci = game['I']
                            li = game['LI']
                            url_m = ''  
                            if kefs.count('') != 3:                            
                                m = [data_m, '', name_game, home, away, kefs, url_m, '1xbet', match_id]
                                sp_matches.append(m)
                        except Exception as e:
                            log_debug_1xbet(f'poisk_matchey_1xbet: error parsing game: {e}')
                            pass
            except Exception as e:
                log_debug_1xbet(f'poisk_matchey_1xbet: error parsing games json: {e}')
    return sp_matches


if __name__ == "__main__":
    sl_matches = poisk_matchey_1xbet()
    print(f'Собрано матчей {len(sl_matches)}')
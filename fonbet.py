import requests
import time
from datetime import timedelta, datetime, date

from threading import Thread
import json
import random



def parse_all_urls_fonbet():
    """ получение адресов фонбета """
    urls = [
            "//api-lb32.bk6bba-resources.com", "//line02w.bk6bba-resources.com",
            "//line03w.bk6bba-resources.com", "//line04w.bk6bba-resources.com",
            "//line05w.bk6bba-resources.com", "//line06w.bk6bba-resources.com",
            "//line08w.bk6bba-resources.com", "//line31w.bk6bba-resources.com",
            "//line32w.bk6bba-resources.com", "//line51w.bk6bba-resources.com",
            "//line52w.bk6bba-resources.com", "//line53w.bk6bba-resources.com",
            "//line54w.bk6bba-resources.com", "//line55w.bk6bba-resources.com"
            ]

    return urls


def podkluchenie(url):
    # ===================== подключение к сайту ====================
    global url_f
    header = {
        'Host': url_f,
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:92.0) Gecko/20100101 Firefox/92.0',
        'Accept': '*/*',
        'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
        'Accept-Encoding': 'gzip, deflate',
        'Origin': 'https://www.fon.bet',
        'Connection': 'keep-alive',
        'Referer': 'https://www.fon.bet',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'cross-site',
        'Pragma': 'no-cache',
        'Cache-Control': 'no-cache'
    }

    while True:
        try:
            r = requests.get(url, headers=header, timeout=5)
            # print(r.url)
            if r.status_code == 200:
                # print(r.status_code)
                break
        except Exception as e:
            vremya_oshibki = datetime.now().strftime("%d_%m_%Y %H:%M:%S")
            print(f'[{vremya_oshibki}]: Ошибка подключения: {e}')
            urls_fonbet = parse_all_urls_fonbet()
            url_f = random.choice(urls_fonbet).replace('//', '')
            time.sleep(4)
            continue

    return r


def poisk():
    """ поиск матчей """
    global url_f
    url_f = ''
    urls_fonbet = parse_all_urls_fonbet()
    for i in range(len(urls_fonbet)):
        url_f = urls_fonbet[i].replace('//', '')
        url = f'https://{url_f}/events/list?lang=en&version=30287008141&scopeMarket=1600'
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            r = podkluchenie(url)
            break
    return r

def poisk_matchey_fonbet():
    sl_matches = {}
    sp_matches = []
    try:
        r = poisk()
        r.encoding = 'utf-8'
        dannie_jsons = r.json()
        # print(dannie_jsons)
        sp_id = []
        for dannie in dannie_jsons['sports']:
            try:
                sport = dannie['parentId']
                # print(dannie)
                  # Киберспорт
                id_name = dannie['id']
                sport_name = dannie['name'].strip().replace('eSports.', '').replace('KoG.',
                                                                                        'King of Glory.').replace(
                        'LoL.', 'League of Legends.').strip()
                data = [id_name, sport_name, '', '', '']
                sp_id.append(data)
            except:
                pass

        sp_id_live = []
        for dannie in dannie_jsons['events']:
            live = dannie['place']
            if live == 'live':
                sport = dannie['sportId']
                for s_id in sp_id:
                    # print(s_id)
                    if sport == s_id[0]:
                        try:
                            # print(dannie)
                            match_id = dannie['id']
                            home = dannie['team1']
                            away = dannie['team2']
                            data_m = datetime.fromtimestamp(dannie['startTime']).strftime('%d.%m.%Y %H:%M')
                            url_m = f'https://www.fon.bet/sports/esports/{s_id[0]}/{match_id}/'

                            sl_matches[match_id] = [data_m, '', s_id[1], home, away, '', url_m, 'fonbet', match_id]

                            # print([data_m, match_id, s_id[1], home, away, url_m,'','','','','',0])

                        except:
                            pass

        for d in dannie_jsons['customFactors']:
            # print(d)
            event_id = d['e']
            try:
                if sl_matches[event_id] != '':
                    # print(sl_matches[event_id])
                    kefs = ['', '', '']
                    factors = d['factors']
                    for factor in factors:
                        if factor['f'] == 921:
                            kefs[0] = factor['v']
                        if factor['f'] == 922:
                            kefs[1] = factor['v']
                        if factor['f'] == 923:
                            kefs[2] = factor['v']
                    sl_matches[event_id][5] = kefs
                    # print(sl_matches[event_id])
                    sp_matches.append(sl_matches[event_id])
                    # print(sl_matches[event_id])
            except:
                pass

    except:
        pass

    return sp_matches


if __name__ == "__main__":
    sl_matches = poisk_matchey_fonbet()
    print(f'Собрано матчей {len(sl_matches)}')



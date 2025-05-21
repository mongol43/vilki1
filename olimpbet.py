import requests
import time
from datetime import timedelta, datetime, date

from threading import Thread
import json
import random


def podkluchenie(url):
    # ===================== подключение к сайту ====================

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
        'Accept-Encoding': 'gzip, deflate',
        'Referer': 'https://www.olimp.bet/live',
        # 'X-GUID': '424c4c307ca817bf211f90263e08f9b7',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
        'Connection': 'keep-alive',
    }

    while True:
        try:
            r = requests.get(url, headers=headers, timeout=5)
            # print(r.url)
            if r.status_code == 200:
                # print(r.status_code)
                break
        except Exception as e:
            vremya_oshibki = datetime.now().strftime("%d_%m_%Y %H:%M:%S")
            print(f'[{vremya_oshibki}]: Ошибка подключения: {e}')
            time.sleep(4)
            continue

    return r


def poisk_matchey_olimpbet():
    # поиск матчей """

    sp_matches = []
    
    # Список известных ID видов спорта, которые возвращают данные
    # На основе анализа вывода, заполним только теми ID, которые работают
    # Примеры: 1 - футбол, 2 - теннис, 3 - баскетбол, 5 - хоккей и т.д.
    # Этот список можно расширять по мере обнаружения новых действующих ID
    sport_ids = [1, 2, 3, 5, 9, 10, 40, 73, 112, 138, 140, 141]
    
    for sport_id in sport_ids:
        try:
            url = f'https://www.olimp.bet/api/v4/0/live/sports-with-competitions-with-events?vids[]={sport_id}:'
        
            r = podkluchenie(url)
            r.encoding = 'utf-8'
            json_data = r.json()
            
            # Проверка, что данные существуют и имеют ожидаемую структуру
            if not json_data or len(json_data) == 0 or 'payload' not in json_data[0]:
                print(f"Нет данных для ID спорта: {sport_id}, пропускаем")
                continue
                
            dannie_jsons = json_data[0]['payload']
            
            # Проверка, что есть соревнования с событиями
            if 'competitionsWithEvents' not in dannie_jsons or not dannie_jsons['competitionsWithEvents']:
                print(f"Нет событий для ID спорта: {sport_id}, пропускаем")
                continue
            
            for dannie in dannie_jsons['competitionsWithEvents']:
                
                if 'events' not in dannie or not dannie['events']:
                    continue
                    
                events = dannie['events']
                for event in events:
                    name_sport = event['sportName']
                    try:
                        # print(event)
                        id_name = event['id']
                        sport_name = event['competitionName'].replace('CS2.', 'Counter-Strike.')
                        match_id = event['id']
                        competitionId = event['competitionId']
                        home = event['team1Name']
                        away = event['team2Name']
                        data_m = datetime.fromtimestamp(event['startDateTime']).strftime('%d.%m.%Y %H:%M')
                        url_m = f'https://www.olimp.bet/live/{name_sport}'
                        
                        
                        kefs = ['', '', '']

                        try:
                            danniekefs = event['outcomes']
                            for danniekef in danniekefs:
                                ttype = danniekef['tableType']
                                if ttype == 'RESULT':
                                    # print(danniekef)
                                    if danniekef['shortName'] == 'П1':
                                        kefs[0] = danniekef['probability']
                                    elif danniekef['shortName'] == 'X':
                                        kefs[1] = danniekef['probability']
                                    elif danniekef['shortName'] == 'П2':
                                        kefs[2] = danniekef['probability']
                        except Exception as e:
                            print(f"Ошибка при обработке коэффициентов: {e}")
                            pass

                        # Добавляем матч в любом случае, независимо от наличия коэффициентов
                        m = [data_m, '', sport_name, home, away, kefs, url_m, 'olimpbet', match_id]
                        # print(m)
                        sp_matches.append(m)
                    except Exception as e:
                        print(f"Ошибка при обработке события: {e}")
                        pass

        except Exception as e:
            print(f"Общая ошибка для ID спорта {sport_id}: {e}")
            pass

    return sp_matches


if __name__ == "__main__":
    sl_matches = poisk_matchey_olimpbet()
    print(f'Собрано матчей {len(sl_matches)}')
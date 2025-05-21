import requests
import time
import json
import random
from datetime import datetime

def parse_leon_api():
    """Получение данных из API Leon.ru для киберспорта"""
    # Основной API URL для киберспорта
    base_url = "https://leon.ru/api-2/betline/changes/inplayupcoming"
    
    # Параметры запроса
    params = {
        "ctag": "ru-RU",
        "vtag": "9c2cd386-31e1-4ce9-a140-28e9b63a9300",  # Этот токен может меняться
        "family": "esport",
        "hideClosed": "true",
        "flags": "reg,urlv2,mm2,rrc,nodup"
    }
    
    # Заголовки для имитации браузера
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://leon.ru/live/esports',
        'Origin': 'https://leon.ru',
        'Connection': 'keep-alive',
        'Sec-Fetch-Dest': 'empty',
        'Sec-Fetch-Mode': 'cors',
        'Sec-Fetch-Site': 'same-origin',
    }
    
    try:
        # Выполняем запрос к API
        response = requests.get(base_url, params=params, headers=headers, timeout=10)
        
        # Проверяем успешность запроса
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Ошибка запроса: {response.status_code}")
            return None
    except Exception as e:
        print(f"Ошибка при получении данных: {str(e)}")
        return None

def normalize_game_name(game_name):
    """Нормализация названий игр для единообразия с другими парсерами"""
    game_dict = {
        "CS2": "Counter-Strike",
        "CSGO": "Counter-Strike",
        "Counter-Strike": "Counter-Strike",
        "Counter-Strike 2": "Counter-Strike",
        "DOTA 2": "Dota 2",
        "DOTA": "Dota 2",
        "Dota 2": "Dota 2",
        "League of Legends": "League of Legends",
        "LOL": "League of Legends",
        "Valorant": "Valorant",
        "VLR": "Valorant",
        "Rainbow Six": "Rainbow Six",
        "Overwatch": "Overwatch",
        "Starcraft": "Starcraft",
        "Starcraft 2": "Starcraft 2",
        "Rocket League": "Rocket League",
        "FIFA": "FIFA",
        "EA FC": "FIFA",
        "King of Glory": "King of Glory",
        "KoG": "King of Glory",
        "PUBG": "PUBG",
        "Hearthstone": "Hearthstone",
        "Warcraft": "Warcraft",
    }
    
    # Проверяем, есть ли игра в словаре
    for key, value in game_dict.items():
        if key.lower() in game_name.lower():
            return value
    
    # Если не нашли соответствие, возвращаем исходное название
    return game_name

def extract_odds(market):
    """Извлечение коэффициентов из маркета"""
    if not market or 'runners' not in market:
        return ['', '', '']
    
    odds = ['', '', '']
    for runner in market['runners']:
        if 'c' in runner and 'price' in runner:
            index = runner['c']
            if 0 <= index < 3:
                odds[index] = runner['price']
    
    return odds

def poisk_matchey_leon():
    """Поиск матчей на Leon.ru в формате, совместимом с другими парсерами"""
    sp_matches = []
    
    # Получаем данные из API
    data = parse_leon_api()
    if not data or 'data' not in data:
        print("Не удалось получить данные от API Leon.ru")
        return sp_matches
    
    # Обрабатываем каждое событие
    for event in data['data']:
        try:
            # Проверяем, что событие в статусе OPEN и в лайве
            if event.get('status') != 'OPEN' or event.get('betline') != 'inplay':
                continue
            
            # Получаем ID матча
            match_id = event.get('id', '')
            
            # Получаем название команд
            home_team = ''
            away_team = ''
            for competitor in event.get('competitors', []):
                if competitor.get('homeAway') == 'HOME':
                    home_team = competitor.get('name', '')
                elif competitor.get('homeAway') == 'AWAY':
                    away_team = competitor.get('name', '')
            
            # Если не удалось получить обе команды, пропускаем
            if not home_team or not away_team:
                continue
            
            # Получаем информацию о лиге и игре
            league_info = event.get('league', {})
            sport_info = league_info.get('sport', {})
            region_info = league_info.get('region', {})
            
            # Определяем тип игры
            game_name = region_info.get('name', '')
            if not game_name:
                game_name = region_info.get('family', '')
            
            # Нормализуем название игры
            game_name = normalize_game_name(game_name)
            
            # Получаем URL матча
            match_url = f"https://leon.ru/live/esports/{event.get('url', '')}"
            
            # Получаем время начала матча
            kickoff_timestamp = event.get('kickoff', 0)
            if kickoff_timestamp:
                match_time = datetime.fromtimestamp(kickoff_timestamp / 1000).strftime('%d.%m.%Y %H:%M')
            else:
                match_time = datetime.now().strftime('%d.%m.%Y %H:%M')
            
            # Получаем коэффициенты
            odds = ['', '', '']
            if 'markets' in event and event['markets']:
                # Ищем основной рынок (Победитель)
                for market in event['markets']:
                    if market.get('name') == 'Победитель' and market.get('open') == True:
                        odds = extract_odds(market)
                        break
            
            # Формируем данные о матче в стандартном формате
            match_data = [
                match_time,          # Время начала
                '',                  # Пустое поле (для совместимости)
                game_name,           # Название игры
                home_team,           # Домашняя команда
                away_team,           # Гостевая команда
                odds,                # Коэффициенты
                match_url,           # URL матча
                'leon_ru',           # Источник данных
                match_id             # ID матча
            ]
            
            # Добавляем матч в список
            sp_matches.append(match_data)
            
        except Exception as e:
            print(f"Ошибка при обработке события: {str(e)}")
            continue
    
    return sp_matches

if __name__ == "__main__":
    # Запускаем парсер и выводим результаты
    matches = poisk_matchey_leon()
    print(f'Собрано матчей: {len(matches)}')
    
    # Выводим информацию о каждом матче
    for match in matches:
        print(f"{match[3]} vs {match[4]} | {match[2]} | Коэффициенты: {match[5]}")
    
    # Сохраняем результаты в JSON файл
    try:
        with open('leon_matches.json', 'w', encoding='utf-8') as f:
            json.dump(matches, f, ensure_ascii=False, indent=4)
        print("Данные сохранены в leon_matches.json")
    except Exception as e:
        print(f"Ошибка при сохранении данных: {str(e)}")

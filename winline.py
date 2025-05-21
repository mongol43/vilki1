import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
import random
import re

class CybersportMatch:
    """Класс для представления киберспортивного матча"""
    def __init__(self, team1, team2, odds_p1=None, odds_p2=None, tournament=None, game=None, match_id=None, url=None):
        self.team1 = team1
        self.team2 = team2
        self.odds_p1 = odds_p1
        self.odds_p2 = odds_p2
        self.tournament = tournament
        self.game = game
        self.timestamp = datetime.now()
        self.match_id = match_id or str(int(time.time())) + str(random.randint(1000, 9999))
        self.url = url or f"https://winline.ru/stavki/sport/kibersport/{self.match_id}"
    
    def to_dict(self):
        return {
            "team1": self.team1,
            "team2": self.team2,
            "odds_p1": self.odds_p1,
            "odds_p2": self.odds_p2,
            "tournament": self.tournament,
            "game": self.game,
            "timestamp": self.timestamp.isoformat(),
            "match_id": self.match_id,
            "url": self.url
        }
        
    def to_vilki_format(self):
        """Преобразует данные матча в формат для вилок"""
        # Формат: [дата_время, '', спорт, команда1, команда2, коэффициенты, url, букмекер, match_id]
        data_m = self.timestamp.strftime('%d.%m.%Y %H:%M')
        sport = self.game or "Киберспорт"
        # Коэффициенты: [П1, X, П2] - у Winline нет коэффициента на ничью для киберспорта
        kefs = [self.odds_p1, '', self.odds_p2]
        
        return [data_m, '', sport, self.team1, self.team2, kefs, self.url, 'winline', self.match_id]

def parse_winline_cybersport():
    """Парсер киберспортивных матчей с Winline с использованием requests и BeautifulSoup"""
    matches = []
    
    # Заголовки для имитации браузера
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://winline.ru/',
        'Connection': 'keep-alive',
        'Cache-Control': 'max-age=0',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
    }
    
    try:
        # Получаем данные киберспортивных матчей в лайве
        print("Получение данных киберспортивных матчей Winline...")
        
        # Пробуем разные URL для киберспортивных матчей
        urls = [
            "https://winline.ru/stavki/sport/kibersport/live",
            "https://winline.ru/stavki/sport/kibersport",
            "https://winline.ru/now"
        ]
        
        html_content = ""
        for url in urls:
            try:
                print(f"Пробуем URL: {url}")
                response = requests.get(url, headers=headers, timeout=15)
                if response.status_code == 200:
                    html_content = response.text
                    print(f"Успешно получены данные с {url}")
                    # Сохраняем HTML для отладки
                    with open("winline_debug.html", "w", encoding="utf-8") as f:
                        f.write(html_content)
                    break
                else:
                    print(f"Ошибка при получении данных с {url}: {response.status_code}")
            except Exception as e:
                print(f"Ошибка при запросе к {url}: {e}")
        
        # Проверяем наличие данных в HTML
        if not html_content:
            print("Не удалось получить данные с сайта Winline")
            return []  # Возвращаем пустой список вместо тестовых данных
        
        # Парсим HTML
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Ищем блоки с матчами с разными селекторами
        selectors = [
            '.event-item, .event-card, [class*="match-row"], [class*="event-"]',
            '.line-event, .line-live-event, .event-view',
            '[data-id*="event"], [class*="event"]',
            '[class*="match"], [class*="game"]',
            'div.event, div.match, div.game'
        ]
        
        match_blocks = []
        for selector in selectors:
            blocks = soup.select(selector)
            if blocks:
                match_blocks.extend(blocks)
                print(f"Найдено {len(blocks)} блоков с матчами по селектору {selector}")
        
        # Удаляем дубликаты
        unique_blocks = []
        for block in match_blocks:
            if block not in unique_blocks:
                unique_blocks.append(block)
        
        print(f"Всего найдено {len(unique_blocks)} уникальных блоков с матчами")
        match_blocks = unique_blocks
        
        # Обрабатываем каждый блок
        for block in match_blocks:
            try:
                # Ищем названия команд
                team_elements = block.select('.name, [class*="team"], [class*="command"], .teams-name')
                
                team1 = None
                team2 = None
                
                # Если нашли элементы команд
                if len(team_elements) >= 2:
                    team1 = team_elements[0].text.strip()
                    team2 = team_elements[1].text.strip()
                else:
                    # Альтернативный поиск - ищем текст, который может быть названиями команд
                    # Часто названия команд разделены ' - ' или ' vs '
                    title_elements = block.select('[class*="title"], [class*="name"]')
                    for element in title_elements:
                        text = element.text.strip()
                        if ' - ' in text:
                            parts = text.split(' - ')
                            team1 = parts[0].strip()
                            team2 = parts[1].strip()
                            break
                        elif ' vs ' in text:
                            parts = text.split(' vs ')
                            team1 = parts[0].strip()
                            team2 = parts[1].strip()
                            break
                
                # Если не нашли команды, пропускаем блок
                if not team1 or not team2:
                    continue
                
                # Ищем коэффициенты
                odds_elements = []
                # Ищем элементы с числами, похожими на коэффициенты
                for element in block.select('*'):
                    text = element.text.strip()
                    # Коэффициенты обычно имеют формат X.XX
                    if re.match(r'^\d+\.\d+$', text) and 1.0 <= float(text) <= 10.0:
                        odds_elements.append(text)
                
                odds_p1 = None
                odds_p2 = None
                
                if len(odds_elements) >= 2:
                    odds_p1 = odds_elements[0]
                    odds_p2 = odds_elements[1]
                
                # Определяем игру и турнир
                game = "Киберспорт"  # По умолчанию
                tournament = None
                
                # Ищем название турнира
                tournament_elements = block.select('[class*="tournament"], [class*="league"], [class*="competition"]')
                if tournament_elements:
                    tournament = tournament_elements[0].text.strip()
                
                # Определяем игру по названию турнира или другим признакам
                if tournament:
                    if any(keyword in tournament.lower() for keyword in ['dota', 'дота']):
                        game = 'Dota 2'
                    elif any(keyword in tournament.lower() for keyword in ['cs', 'counter', 'контр']):
                        game = 'Counter-Strike'
                    elif any(keyword in tournament.lower() for keyword in ['lol', 'league of legends']):
                        game = 'League of Legends'
                    elif any(keyword in tournament.lower() for keyword in ['valorant']):
                        game = 'Valorant'
                
                # Создаем объект матча
                match = CybersportMatch(
                    team1=team1,
                    team2=team2,
                    odds_p1=odds_p1,
                    odds_p2=odds_p2,
                    tournament=tournament,
                    game=game
                )
                
                matches.append(match)
                
            except Exception as e:
                print(f"Ошибка при обработке блока матча: {e}")
        
        # Выводим результаты
        print(f"\nНайдено матчей: {len(matches)}")
        for i, match in enumerate(matches, 1):
            print(f"{i}. {match.team1} vs {match.team2}")
            print(f"   Турнир: {match.tournament}")
            print(f"   Игра: {match.game}")
            print(f"   Коэффициенты: П1={match.odds_p1}, П2={match.odds_p2}")
            print()
        
        # Сохраняем данные в JSON
        filename = "winline_matches.json"
        data = {
            "timestamp": datetime.now().isoformat(),
            "matches": [match.to_dict() for match in matches]
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
        print(f"Данные сохранены в файл {filename}")
        
        return matches
        
    except Exception as e:
        print(f"Ошибка при парсинге Winline: {e}")
        return matches

def poisk_matchey_winline():
    """Функция для получения матчей Winline в формате, совместимом с Фонбет и Пари"""
    matches = []
    try:
        # Получаем данные о матчах
        cybersport_matches = parse_winline_cybersport()
        
        # Преобразуем в формат вилок
        for match in cybersport_matches:
            current_time = datetime.now().strftime('%d.%m.%Y %H:%M')
            match_id = str(int(time.time())) + str(random.randint(100, 999))
            match_url = f"https://winline.ru/stavki/sport/kibersport/{match_id}"
            
            # Создаем запись в формате, совместимом с другими букмекерами
            # Убедимся, что коэффициенты преобразованы в строки
            kef1 = str(match.kef1) if hasattr(match, 'kef1') else ''
            kef2 = str(match.kef2) if hasattr(match, 'kef2') else ''
            
            # Если используются атрибуты odds_p1 и odds_p2
            if hasattr(match, 'odds_p1') and not kef1:
                kef1 = str(match.odds_p1) if match.odds_p1 else ''
            if hasattr(match, 'odds_p2') and not kef2:
                kef2 = str(match.odds_p2) if match.odds_p2 else ''
            
            match_data = [
                current_time,  # Дата и время
                '',  # Пустое поле
                match.game,  # Тип игры (CS, Dota 2 и т.д.)
                match.team1,  # Команда 1
                match.team2,  # Команда 2
                [kef1, '', kef2],  # Коэффициенты
                match_url,  # URL матча
                'winline',  # Букмекер
                match_id  # ID матча
            ]
            matches.append(match_data)
    except Exception as e:
        print(f"Ошибка при получении матчей Winline: {e}")
    
    print(f"Собрано матчей {len(matches)}")
    
    # Для отладки выводим все матчи
    for match in matches:
        print(match)
    
    return matches

if __name__ == "__main__":
    # asyncio.run(parse_winline_cybersport())
    sp_matches = poisk_matchey_winline()
    print(f'Собрано матчей {len(sp_matches)}')
    for match in sp_matches:
        print(match)

import requests
import time
import json
import re
import logging
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException, ElementClickInterceptedException, TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

# Настройка логгера
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('MarathonbetEsportsParser')

# Удаляем файл лога, если он существует
import os
if os.path.exists('marathonbet_esports.log'):
    try:
        os.remove('marathonbet_esports.log')
    except:
        pass

class MarathonbetEsportsParser:
    """Класс для парсинга киберспортивных данных с Marathonbet"""
    def __init__(self, headless=True):
        self.setup_driver(headless)
        self.base_url = "https://www.marathonbet.ru/su/esports/live"
        # Словарь соответствия киберспортивных игр
        self.esport_dict = {
            "Counter-Strike": "Counter-Strike",
            "CS": "Counter-Strike",
            "CS2": "Counter-Strike",
            "Counter-Strike 2": "Counter-Strike",
            "Dota": "Dota 2",
            "Dota 2": "Dota 2",
            "League of Legends": "League of Legends",
            "LoL": "League of Legends",
            "Valorant": "Valorant",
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

    def setup_driver(self, headless=False):
        """Настройка драйвера Selenium"""
        try:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-notifications")
            chrome_options.add_argument("--disable-popup-blocking")
            
            # Отключаем загрузку изображений для ускорения
            chrome_prefs = {"profile.default_content_settings": {"images": 2}}
            chrome_options.experimental_options["prefs"] = chrome_prefs
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.implicitly_wait(10)
            logger.info("Драйвер Selenium успешно настроен")
        except Exception as e:
            logger.error(f"Ошибка при настройке драйвера: {str(e)}")
            raise

    def save_page_source(self, filename="marathonbet_esports_page.html"):
        """Сохранение HTML-кода страницы для отладки"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(self.driver.page_source)
            logger.info(f"HTML-код страницы сохранен в файл {filename}")
        except Exception as e:
            logger.error(f"Ошибка при сохранении HTML: {str(e)}")

    def parse_live_events(self):
        """Основной метод для парсинга киберспортивных событий в лайве"""
        events = []
        
        try:
            # Открываем страницу киберспорта в лайве
            logger.info("Открываю страницу киберспорта Marathonbet LIVE...")
            self.driver.get(self.base_url)
            time.sleep(2)  # Ждём загрузки страницы
            
            # Проверяем, есть ли блокировка по региону
            if "недоступны на территории Вашей страны" in self.driver.page_source:
                logger.warning("Обнаружена блокировка по региону. Пробуем альтернативные URL...")
                # Пробуем альтернативные домены
                alternative_urls = [
                    "https://www.marathonbet.com/en/esports/live",
                    "https://www.marathonbet.com/su/esports/live",
                    "https://www.marathon.com/en/esports/live"
                ]
                
                for alt_url in alternative_urls:
                    try:
                        logger.info(f"Пробую URL: {alt_url}")
                        self.driver.get(alt_url)
                        time.sleep(3)
                        
                        # Если на странице нет блокировки, используем этот URL
                        if "недоступны на территории Вашей страны" not in self.driver.page_source:
                            logger.info(f"Успешно загружена страница по URL: {alt_url}")
                            self.base_url = alt_url
                            break
                    except:
                        continue
            
            # Сохраняем исходный код страницы для отладки
            self.save_page_source()
            
            # Не раскрываем категории, так как все нужные данные уже видны на странице
            logger.info("Парсим видимые матчи...")
            time.sleep(1)  # Даем время на загрузку элементов
            
            # Добавляем задержку, чтобы страница полностью загрузилась
            time.sleep(3)
            
            # Используем WebDriverWait для ожидания загрузки элементов
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".coupon-row, .event-row, [class*='event-row'], [class*='coupon-row']"))
                )
            except:
                logger.warning("Не удалось найти элементы с событиями на странице")
            
            # Сохраняем HTML страницы для анализа
            page_html = self.driver.page_source
            with open("marathonbet_page.html", "w", encoding="utf-8") as f:
                f.write(page_html)
            
            # Находим все видимые строки с событиями
            event_rows = self.driver.find_elements(By.CSS_SELECTOR, ".coupon-row, .event-row, [class*='event-row'], [class*='coupon-row']")
            logger.info(f"Найдено {len(event_rows)} видимых строк с событиями")
            
            # Создаем копию списка, чтобы избежать проблем с устаревшими элементами
            event_data = []
            for idx, row in enumerate(event_rows):
                try:
                    # Получаем текст и атрибуты строки до того, как они устареют
                    row_text = row.text.strip()
                    event_id = row.get_attribute("data-event-eventid") or row.get_attribute("data-event-id") or row.get_attribute("data-eventid")
                    if not event_id:
                        event_id = f"esports_{int(time.time())}_{idx}"
                    
                    # Сохраняем данные для дальнейшей обработки
                    event_data.append({
                        "id": event_id,
                        "text": row_text,
                        "html": row.get_attribute("outerHTML")
                    })
                except Exception as e:
                    logger.error(f"Ошибка при сборе данных строки {idx}: {str(e)}")
            
            # Обрабатываем собранные данные
            for idx, data in enumerate(event_data):
                try:
                    row_text = data["text"]
                    event_id = data["id"]
                    
                    # Проверяем, есть ли в строке достаточно текста
                    if not row_text or len(row_text) < 5:
                        continue
                    
                    # Извлекаем имена команд из текста
                    teams = self.extract_teams_from_text(row_text)
                    if not teams or len(teams) < 2:
                        continue
                    
                    home_team, away_team = teams[0], teams[1]
                    
                    # Определяем киберспортивную игру из текста
                    game = self.detect_game_from_text(row_text)
                    
                    # Формируем URL события
                    event_url = f"https://www.marathonbet.ru/su/live/{event_id}"
                    
                    # Извлекаем коэффициенты из текста
                    odds = self.extract_odds_from_text(row_text)
                    
                    # Проверяем, что у нас есть хотя бы один коэффициент
                    if not any(odds):
                        continue
                    
                    # Создаем запись о матче в формате для вилок
                    # [дата_время, '', спорт, команда1, команда2, коэффициенты, url, букмекер, match_id]
                    match_data = [
                        datetime.now().strftime('%d.%m.%Y %H:%M'),  # Дата и время
                        '',  # Пустое поле
                        game,  # Название игры/спорта
                        home_team,  # Команда 1
                        away_team,  # Команда 2
                        odds,  # Коэффициенты [П1, Х, П2]
                        event_url,  # URL матча
                        'marathonbet',  # Название букмекера
                        event_id  # ID матча
                    ]
                    
                    events.append(match_data)
                    logger.info(f"Добавлен матч: {home_team} vs {away_team}, {game}, Коэфф: {odds}")
                    
                except Exception as e:
                    logger.error(f"Ошибка при обработке события {idx}: {str(e)}")
                    continue
            
            # Все нужные события уже собраны
            logger.info(f"Всего найдено {len(events)} киберспортивных событий")
            return events
            
        except Exception as e:
            logger.error(f"Ошибка при парсинге киберспортивных событий: {str(e)}")
            return events
        finally:
            # Возвращаемся на главную страницу
            try:
                self.driver.get(self.base_url)
            except:
                pass

    def expand_collapsed_categories(self):
        """Раскрывает свернутые категории киберспортивных событий"""
        # Эта функция не используется, так как все нужные данные уже видны на странице
        pass
        
    def extract_teams_from_text(self, text):
        """Извлекает имена команд из текста"""
        try:
            # Пробуем разные разделители
            for separator in [" - ", " vs ", " @ ", " — ", " VS ", " против "]:
                if separator in text:
                    parts = text.split(separator, 1)
                    home_team = parts[0].strip()
                    away_team = parts[1].strip()
                    
                    # Если вторая часть содержит еще разделители, берем только первое слово
                    for sep2 in ["\n", "\t", "  ", " | ", " : "]:
                        if sep2 in away_team:
                            away_team = away_team.split(sep2, 1)[0].strip()
                    
                    # Удаляем лишнюю информацию из имен команд
                    for remove_text in ["1.", "2.", "1 ", "2 "]:
                        if home_team.startswith(remove_text):
                            home_team = home_team[len(remove_text):].strip()
                        if away_team.startswith(remove_text):
                            away_team = away_team[len(remove_text):].strip()
                    
                    # Удаляем коэффициенты в конце строки
                    home_team = re.sub(r'\d+\.\d+$', '', home_team).strip()
                    away_team = re.sub(r'\d+\.\d+$', '', away_team).strip()
                    
                    # Проверяем, что названия команд не слишком длинные
                    if len(home_team) > 50:
                        home_team = home_team[:50]
                    if len(away_team) > 50:
                        away_team = away_team[:50]
                    
                    # Проверяем, что названия команд не пустые
                    if home_team and away_team and len(home_team) > 1 and len(away_team) > 1:
                        return [home_team, away_team]
            
            # Если не удалось найти с помощью разделителей, пробуем найти два самых длинных слова
            words = re.findall(r'\b[A-Za-z\u0400-\u04FF][A-Za-z\u0400-\u04FF\s]+\b', text)
            words = [word.strip() for word in words if len(word.strip()) > 3 and not word.strip().isdigit()]
            
            if len(words) >= 2:
                # Сортируем по длине в порядке убывания
                words.sort(key=len, reverse=True)
                home_team = words[0]
                away_team = words[1]
                
                # Проверяем, что это не служебные слова
                if not any(word in home_team.lower() for word in ["live", "лайв", "score", "счет"]) and \
                   not any(word in away_team.lower() for word in ["live", "лайв", "score", "счет"]):
                    return [home_team, away_team]
            
            return []
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении имен команд из текста: {str(e)}")
            return []
            
    def detect_game_from_text(self, text):
        """Определяет киберспортивную игру из текста"""
        try:
            text = text.lower()
            
            # Проверяем полные совпадения
            for game_key, game_value in self.esport_dict.items():
                if game_key.lower() in text:
                    return game_value
            
            # Проверяем по дополнительным признакам
            if any(marker in text for marker in ["cs", "cs2", "counter", "strike", "csgo"]):
                return "Counter-Strike"
            elif any(marker in text for marker in ["dota", "dota2", "dota 2"]):
                return "Dota 2"
            elif any(marker in text for marker in ["lol", "league of legends", "league"]):
                return "League of Legends"
            elif any(marker in text for marker in ["valorant", "val"]):
                return "Valorant"
            elif any(marker in text for marker in ["rainbow", "six", "r6"]):
                return "Rainbow Six"
            elif any(marker in text for marker in ["fifa", "ea fc", "fc 24", "soccer", "football"]):
                return "FIFA"
            elif any(marker in text for marker in ["warcraft", "wc", "wc3"]):
                return "Warcraft"
            elif any(marker in text for marker in ["starcraft", "sc", "sc2"]):
                return "Starcraft"
            elif any(marker in text for marker in ["pubg", "battlegrounds"]):
                return "PUBG"
            elif any(marker in text for marker in ["overwatch", "ow"]):
                return "Overwatch"
            elif any(marker in text for marker in ["rocket", "league"]):
                return "Rocket League"
            
            # Если не удалось определить игру, возвращаем общее название
            return "Киберспорт"
            
        except Exception as e:
            logger.error(f"Ошибка при определении игры из текста: {str(e)}")
            return "Киберспорт"
            
    def extract_odds_from_text(self, text):
        """Извлекает коэффициенты из текста"""
        try:
            # Инициализируем список коэффициентов [П1, Х, П2]
            odds = ["", "", ""]
            
            # Ищем все числа в формате X.XX
            numbers = re.findall(r'\b\d+\.\d+\b', text)
            
            # Фильтруем только числа, которые могут быть коэффициентами (1.01-10.0 типичный диапазон)
            potential_odds = []
            for num in numbers:
                try:
                    value = float(num)
                    if 1.01 <= value <= 10.0:
                        potential_odds.append(num)
                except:
                    pass
            
            # Если нашли потенциальные коэффициенты
            if len(potential_odds) >= 2:
                odds[0] = potential_odds[0]  # П1
                if len(potential_odds) >= 3:
                    odds[1] = potential_odds[1]  # X
                    odds[2] = potential_odds[2]  # П2
                else:
                    odds[2] = potential_odds[1]  # П2 (без ничьи)
            
            return odds
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении коэффициентов из текста: {str(e)}")
            return ["", "", ""]

    def extract_teams_from_row(self, event_row):
        """Извлекает имена команд из строки события"""
        try:
            # Пробуем разные методы для поиска команд
            
            # 1. Пробуем разные селекторы для поиска команд
            selectors = [
                ".member-name span[data-member-link]", 
                ".event-name span", 
                ".member-name a", 
                ".team-name", 
                "a.member-link",
                ".member-name",
                ".event-name",
                "[class*='team-name']",
                "[class*='member-name']",
                "[class*='team']",
                "[class*='command']",
                ".member-link",
                ".event-link"
            ]
            
            for selector in selectors:
                try:
                    team_elements = event_row.find_elements(By.CSS_SELECTOR, selector)
                    if len(team_elements) >= 2:
                        home_team = team_elements[0].text.strip()
                        away_team = team_elements[1].text.strip()
                        
                        # Проверяем, что текст не пустой и не содержит только числа
                        if home_team and away_team and not home_team.isdigit() and not away_team.isdigit():
                            # Удаляем лишние символы и коэффициенты
                            home_team = re.sub(r'\d+\.\d+$', '', home_team).strip()
                            away_team = re.sub(r'\d+\.\d+$', '', away_team).strip()
                            
                            if len(home_team) > 1 and len(away_team) > 1:
                                return [home_team, away_team]
                except:
                    continue
            
            # 2. Пробуем найти все текстовые элементы в строке
            try:
                # Получаем все текстовые элементы
                text_elements = event_row.find_elements(By.XPATH, ".//*[not(self::script) and not(self::style)]") 
                
                # Фильтруем элементы с текстом
                text_elements = [el for el in text_elements if el.text.strip() and not el.text.strip().isdigit() and len(el.text.strip()) > 1]
                
                # Если нашли хотя бы два элемента
                if len(text_elements) >= 2:
                    # Ищем пары элементов, которые могут быть командами
                    for i in range(len(text_elements) - 1):
                        home_team = text_elements[i].text.strip()
                        away_team = text_elements[i+1].text.strip()
                        
                        # Проверяем, что это похоже на названия команд
                        if len(home_team) > 1 and len(away_team) > 1 and not home_team.isdigit() and not away_team.isdigit():
                            # Удаляем лишние символы и коэффициенты
                            home_team = re.sub(r'\d+\.\d+$', '', home_team).strip()
                            away_team = re.sub(r'\d+\.\d+$', '', away_team).strip()
                            
                            # Проверяем, что это не коэффициенты и не служебные слова
                            if not re.match(r'^\d+\.\d+$', home_team) and not re.match(r'^\d+\.\d+$', away_team) and \
                               not any(word in home_team.lower() for word in ["live", "лайв", "score", "счет"]) and \
                               not any(word in away_team.lower() for word in ["live", "лайв", "score", "счет"]):
                                return [home_team, away_team]
            except:
                pass
            
            # 3. Если не удалось найти с помощью селекторов, пробуем извлечь из текста
            row_text = event_row.text
            
            # Пробуем разные разделители
            for separator in [" - ", " vs ", " @ ", " — ", " VS ", " против "]:
                if separator in row_text:
                    parts = row_text.split(separator, 1)
                    home_team = parts[0].strip()
                    away_team = parts[1].strip()
                    
                    # Если вторая часть содержит еще разделители, берем только первое слово
                    for sep2 in ["\n", "\t", "  ", " | ", " : "]:
                        if sep2 in away_team:
                            away_team = away_team.split(sep2, 1)[0].strip()
                    
                    # Удаляем лишнюю информацию из имен команд
                    for remove_text in ["1.", "2.", "1 ", "2 "]:
                        if home_team.startswith(remove_text):
                            home_team = home_team[len(remove_text):].strip()
                        if away_team.startswith(remove_text):
                            away_team = away_team[len(remove_text):].strip()
                    
                    # Удаляем коэффициенты в конце строки
                    home_team = re.sub(r'\d+\.\d+$', '', home_team).strip()
                    away_team = re.sub(r'\d+\.\d+$', '', away_team).strip()
                    
                    # Проверяем, что названия команд не слишком длинные
                    if len(home_team) > 50:
                        home_team = home_team[:50]
                    if len(away_team) > 50:
                        away_team = away_team[:50]
                    
                    # Проверяем, что названия команд не пустые
                    if home_team and away_team and len(home_team) > 1 and len(away_team) > 1:
                        return [home_team, away_team]
            
            # 4. Если ничего не помогло, пробуем найти два самых длинных слова в тексте
            words = re.findall(r'\b[A-Za-z\u0400-\u04FF][A-Za-z\u0400-\u04FF\s]+\b', row_text)
            words = [word.strip() for word in words if len(word.strip()) > 3 and not word.strip().isdigit()]
            
            if len(words) >= 2:
                # Сортируем по длине в порядке убывания
                words.sort(key=len, reverse=True)
                home_team = words[0]
                away_team = words[1]
                
                # Проверяем, что это не служебные слова
                if not any(word in home_team.lower() for word in ["live", "лайв", "score", "счет"]) and \
                   not any(word in away_team.lower() for word in ["live", "лайв", "score", "счет"]):
                    return [home_team, away_team]
            
            return []
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении имен команд: {str(e)}")
            return []

    def detect_game_from_row(self, event_row):
        """Определяет киберспортивную игру из строки события"""
        try:
            # Пробуем разные методы определения игры
            
            # 1. Пытаемся найти игру в родительских элементах
            try:
                # Попробуем найти родительский контейнер с заголовком
                parent_xpath = "./ancestor::*[contains(@class, 'category-container') or contains(@class, 'sport-category-container') or contains(@class, 'event-category')]"                
                parent = event_row.find_element(By.XPATH, parent_xpath)
                
                # Попробуем найти заголовок в родительском элементе
                header_selectors = [
                    ".category-header", 
                    ".sport-category-header", 
                    ".category-label", 
                    "[class*='category-header']", 
                    "[class*='sport-header']", 
                    "[class*='title']"
                ]
                
                for selector in header_selectors:
                    try:
                        headers = parent.find_elements(By.CSS_SELECTOR, selector)
                        if headers:
                            for header in headers:
                                header_text = header.text.strip()
                                # Проверяем, есть ли в тексте заголовка название игры
                                for game_key, game_value in self.esport_dict.items():
                                    if game_key.lower() in header_text.lower():
                                        return game_value
                    except:
                        continue
            except:
                pass
            
            # 2. Проверяем URL страницы на наличие названия игры
            try:
                current_url = self.driver.current_url.lower()
                for game_key, game_value in self.esport_dict.items():
                    if game_key.lower() in current_url:
                        return game_value
            except:
                pass
            
            # 3. Проверяем текст самой строки
            row_text = event_row.text.lower()
            
            # Сначала проверяем полные совпадения
            for game_key, game_value in self.esport_dict.items():
                if game_key.lower() in row_text:
                    return game_value
            
            # 4. Проверяем по дополнительным признакам
            if any(marker in row_text for marker in ["cs", "cs2", "counter", "strike", "csgo"]):
                return "Counter-Strike"
            elif any(marker in row_text for marker in ["dota", "dota2", "dota 2"]):
                return "Dota 2"
            elif any(marker in row_text for marker in ["lol", "league of legends", "league"]):
                return "League of Legends"
            elif any(marker in row_text for marker in ["valorant", "val"]):
                return "Valorant"
            elif any(marker in row_text for marker in ["rainbow", "six", "r6"]):
                return "Rainbow Six"
            elif any(marker in row_text for marker in ["fifa", "ea fc", "fc 24", "soccer", "football"]):
                return "FIFA"
            elif any(marker in row_text for marker in ["warcraft", "wc", "wc3"]):
                return "Warcraft"
            elif any(marker in row_text for marker in ["starcraft", "sc", "sc2"]):
                return "Starcraft"
            elif any(marker in row_text for marker in ["pubg", "battlegrounds"]):
                return "PUBG"
            elif any(marker in row_text for marker in ["overwatch", "ow"]):
                return "Overwatch"
            elif any(marker in row_text for marker in ["rocket", "league"]):
                return "Rocket League"
            
            # 5. Проверяем текст всей страницы
            try:
                page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
                if "counter-strike" in page_text or "cs2" in page_text:
                    return "Counter-Strike"
                elif "dota 2" in page_text or "dota2" in page_text:
                    return "Dota 2"
                elif "league of legends" in page_text or "lol" in page_text:
                    return "League of Legends"
                elif "valorant" in page_text:
                    return "Valorant"
            except:
                pass
            
            # Если не удалось определить игру, возвращаем общее название
            return "Киберспорт"
            
        except Exception as e:
            logger.error(f"Ошибка при определении игры: {str(e)}")
            return "Киберспорт"

    def extract_odds_from_row(self, event_row):
        """Извлекает коэффициенты из строки события"""
        try:
            # Инициализируем список коэффициентов [П1, Х, П2]
            odds = ["", "", ""]
            
            # Сначала пробуем найти коэффициенты по разным селекторам
            selectors = [
                ".selection-link", 
                ".odds-button", 
                "[data-sel]", 
                ".bets.v2 td", 
                "[class*='odds']", 
                "[class*='coeff']",
                ".coeff-value",
                ".coeff-price",
                ".selection-price",
                ".price"
            ]
            
            odds_elements = []
            for selector in selectors:
                elements = event_row.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    odds_elements.extend(elements)
            
            # Если не нашли коэффициенты по селекторам, пробуем найти все числа в тексте
            if not odds_elements:
                row_text = event_row.text
                # Ищем все числа в формате X.XX
                numbers = re.findall(r'\b\d+\.\d+\b', row_text)
                
                # Фильтруем только числа, которые могут быть коэффициентами (1.01-10.0 типичный диапазон)
                potential_odds = []
                for num in numbers:
                    try:
                        value = float(num)
                        if 1.01 <= value <= 10.0:
                            potential_odds.append(num)
                    except:
                        pass
                
                # Если нашли потенциальные коэффициенты
                if len(potential_odds) >= 2:
                    odds[0] = potential_odds[0]  # П1
                    if len(potential_odds) >= 3:
                        odds[1] = potential_odds[1]  # X
                        odds[2] = potential_odds[2]  # П2
                    else:
                        odds[2] = potential_odds[1]  # П2 (без ничьи)
                
                return odds
            
            # Фильтруем только элементы с числами
            valid_odds_elements = []
            for element in odds_elements:
                text = element.text.strip()
                if text and any(char.isdigit() for char in text):
                    # Проверяем, что это похоже на коэффициент
                    if re.search(r'\d+\.\d+', text):
                        valid_odds_elements.append(element)
            
            # Если нашли хотя бы два коэффициента
            if len(valid_odds_elements) >= 2:
                # Извлекаем первый коэффициент (П1)
                odds_text = valid_odds_elements[0].text.strip()
                odds_match = re.search(r'(\d+\.\d+)', odds_text)
                if odds_match:
                    odds[0] = odds_match.group(1)
                
                # Проверяем, есть ли коэффициент на ничью (X)
                if len(valid_odds_elements) >= 3:
                    # Извлекаем второй коэффициент (X)
                    odds_text = valid_odds_elements[1].text.strip()
                    odds_match = re.search(r'(\d+\.\d+)', odds_text)
                    if odds_match:
                        odds[1] = odds_match.group(1)
                    
                    # Извлекаем третий коэффициент (П2)
                    odds_text = valid_odds_elements[2].text.strip()
                    odds_match = re.search(r'(\d+\.\d+)', odds_text)
                    if odds_match:
                        odds[2] = odds_match.group(1)
                else:
                    # Если только два коэффициента, считаем их П1 и П2 (без ничьи)
                    odds_text = valid_odds_elements[1].text.strip()
                    odds_match = re.search(r'(\d+\.\d+)', odds_text)
                    if odds_match:
                        odds[2] = odds_match.group(1)
            
            # Проверяем, что коэффициенты в допустимом диапазоне
            for i in range(3):
                if odds[i]:
                    try:
                        value = float(odds[i])
                        if not (1.01 <= value <= 10.0):
                            odds[i] = ""
                    except:
                        odds[i] = ""
            
            return odds
            
        except Exception as e:
            logger.error(f"Ошибка при извлечении коэффициентов: {str(e)}")
            return ["", "", ""]

    def save_events_to_json(self, events, filename="marathonbet_esports_matches.json"):
        """Сохранение событий в JSON"""
        try:
            # Преобразуем события в формат для JSON
            matches_data = []
            
            for event in events:
                match_data = {
                    "date_time": event[0],
                    "field2": event[1],
                    "sport": event[2],
                    "home_team": event[3],
                    "away_team": event[4],
                    "coefficients": {
                        "home": event[5][0],
                        "draw": event[5][1],
                        "away": event[5][2]
                    },
                    "url": event[6],
                    "source": event[7],
                    "match_id": event[8]
                }
                
                matches_data.append(match_data)
            
            # Сохраняем в файл
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(matches_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"События сохранены в файл {filename}")
            return True
        
        except Exception as e:
            logger.error(f"Ошибка при сохранении в JSON: {str(e)}")
            return False

def poisk_matchey_marathonbet():
    """Функция для получения матчей Marathonbet в формате, совместимом с Фонбет и Пари"""
    sp_matches = []
    try:
        # Создаём и запускаем парсер
        parser = MarathonbetEsportsParser(headless=True)
        events = parser.parse_live_events()
        
        # Сохраняем события в JSON
        if events:
            parser.save_events_to_json(events)
            sp_matches = events  # Данные уже в нужном формате
        
        # Закрываем драйвер
        parser.driver.quit()
        
    except Exception as e:
        logger.error(f"Ошибка при получении матчей Marathonbet: {str(e)}")
    
    return sp_matches

if __name__ == "__main__":
    sp_matches = poisk_matchey_marathonbet()
    print(f'Собрано матчей {len(sp_matches)}')
    for match in sp_matches:
        print(match)

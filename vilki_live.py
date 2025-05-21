import asyncio
import sqlite3
import time


from fuzzywuzzy import fuzz
from fuzzywuzzy import process

# Импортируем все доступные парсеры
from fonbet import poisk_matchey_fonbet
from pari_ru import poisk_matchey_pari
from olimpbet import poisk_matchey_olimpbet
from winline import poisk_matchey_winline
from leon import poisk_matchey_leon
from marathonbet_esports import poisk_matchey_marathonbet

from datetime import timedelta, datetime, date

from openpyxl import load_workbook, Workbook


def zapis_v_file(matches, fname, db: sqlite3.Connection):
    """Запись данных о вилке в базу данных и Excel-файл"""
    # Используем трай-эксепт для обработки всех возможных ошибок
    try:
        sp_header = ['Дата матча', 'Игра', 'команда 1', 'команда 2', 'сайт',
                    'сумма ставки', 'коэффициент', 'выигрыш', 'ссылка']
        
        # Округляем суммы ставок до десятков
        try:
            matches[0][5] = round(matches[0][5] / 10) * 10
            matches[1][5] = round(matches[1][5] / 10) * 10
        except Exception as e:
            print(f"Ошибка при округлении ставок: {e}")

        # Запись в базу данных
        try:
            # Проверяем, есть ли уже такая запись
            cursor = db.cursor()
            cursor.execute("SELECT 1 FROM stavki WHERE p1_link = ? AND p2_link = ?", (matches[0][8], matches[1][8]))
            if cursor.fetchone():
                print("Record already exists. Skipping...")
            else:
                # Используем параметризованный запрос для безопасности
                cursor.execute("""
                INSERT INTO stavki (date, name, p1_name, p2_name, p1_stavka, p2_stavka, p1_kef, p2_kef, p1_link, p2_link, dohod, zatrati, used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """, (matches[0][0], matches[0][1], matches[0][2], matches[0][3], matches[0][5], matches[1][5],
                       matches[0][6], matches[1][6], matches[0][8], matches[1][8], matches[2][3], matches[2][1]))
                db.commit()
                print("Successfully added new record to the database!")
        except sqlite3.IntegrityError as e:
            print(f"Record already exists in DB. Skipping... Error: {e}")
        except Exception as e:
            print(f"Failed to add record to DB: {e}")
            # Не прерываем выполнение функции

        # Запись в Excel-файл
        try:
            import os
            # Создаем директорию, если она не существует
            os.makedirs(os.path.dirname(fname), exist_ok=True)
            
            # Проверяем, существует ли файл
            if os.path.exists(fname):
                # Открываем существующий файл
                wb = load_workbook(fname)
                sp_sheets = wb.sheetnames
                name_sheets = 'сигналы'
                if str(name_sheets) in sp_sheets:
                    ws = wb[str(name_sheets)]
                else:
                    wb.create_sheet(str(name_sheets), 0)
                    ws = wb[str(name_sheets)]
                    ws.column_dimensions['B'].width = 40
                    ws.column_dimensions['C'].width = 30
                    ws.column_dimensions['D'].width = 30
                    ws.append(sp_header)
            else:
                # Создаем новый файл
                wb = Workbook()
                name_sheets = 'сигналы'
                wb.create_sheet(str(name_sheets), 0)
                ws = wb[str(name_sheets)]
                ws.column_dimensions['B'].width = 40
                ws.column_dimensions['C'].width = 30
                ws.column_dimensions['D'].width = 30
                ws.append(sp_header)
            
            # Добавляем данные
            for match in matches:
                ws.append(match)
                
            # Сохраняем файл
            wb.save(fname)
            print(f"Successfully saved data to Excel file: {fname}")
        except Exception as e:
            print(f"Failed to save data to Excel: {e}")
            # Не прерываем выполнение функции
            
    except Exception as e:
        print(f"Unexpected error in zapis_v_file: {e}")
        # Не прерываем выполнение функции
    
    return True  # Всегда возвращаем True, чтобы скрипт продолжал работу





#m1 = ['15.04.2024 23:00', '', 'Dota 2. EPL World Series: America. Bo3', 'Estar backs', 'Lava Esports', [1.25, '', 3.55], 'https://www.pari.ru/sports/esports/84387/46846654/', 'pari_ru', 46846654]
#m2 = ['15.04.2024 23:00', '', 'Dota 2. EPL World Series: America', 'Estar backs', 'Lava', [1.26, '', 3.64], '', '1xbet', 524514964]

def normalize_team_name(team_name):
    """Нормализация названия команды для улучшения сравнения"""
    if not team_name:
        return ""
        
    # Преобразуем в верхний регистр
    name = team_name.upper()
    
    # Удаляем распространенные префиксы
    prefixes = ["TEAM ", "FC ", "GAMING ", "ESPORTS ", "E-SPORTS ", "CLUB "]
    for prefix in prefixes:
        if name.startswith(prefix):
            name = name[len(prefix):]
    
    # Заменяем известные сокращения
    replacements = {
        "NATUS VINCERE": "NAVI",
        "VIRTUS.PRO": "VP",
        "VIRTUS PRO": "VP",
        "EVIL GENIUSES": "EG",
        "TEAM SECRET": "SECRET",
        "TEAM LIQUID": "LIQUID",
        "TEAM SPIRIT": "SPIRIT",
        "PSG.LGD": "LGD",
        "PARIS SAINT-GERMAIN": "PSG",
        "COUNTER-STRIKE": "CS",
        "COUNTER STRIKE": "CS",
        "COUNTER-STRIKE 2": "CS2",
        "COUNTER STRIKE 2": "CS2",
        "CS:GO": "CS",
        "CS: GO": "CS",
        "CS2": "CS",
        "CS 2": "CS"
    }
    
    for old, new in replacements.items():
        name = name.replace(old, new)
    
    # Удаляем специальные символы
    name = ''.join(c for c in name if c.isalnum() or c.isspace())
    
    # Удаляем лишние пробелы
    name = ' '.join(name.split())
    
    return name

def extract_game_name(game_string):
    """Извлекает основное название игры из строки"""
    if not game_string:
        return ""
        
    # Основные игры
    main_games = [
        "COUNTER-STRIKE", "CS", "CS:GO", "CS2", "COUNTER STRIKE",
        "DOTA 2", "DOTA", 
        "LEAGUE OF LEGENDS", "LOL",
        "VALORANT", 
        "RAINBOW SIX", "R6",
        "STARCRAFT", "SC2",
        "OVERWATCH",
        "ROCKET LEAGUE",
        "FIFA", "EA FC"
    ]
    
    # Преобразуем в верхний регистр
    game = game_string.upper()
    
    # Проверяем, есть ли в строке основная игра
    for main_game in main_games:
        if main_game in game:
            return main_game
    
    # Если не нашли основную игру, возвращаем первую часть до точки или скобки
    parts = game.split('.')
    if len(parts) > 1:
        return parts[0].strip()
        
    parts = game.split('(')
    if len(parts) > 1:
        return parts[0].strip()
    
    return game

def analiz1(sp1, sp2):
    """Сравнение матчей между собой с использованием нечеткого сравнения
    
    Args:
        sp1: Первый матч [игра, команда1, команда2]
        sp2: Второй матч [игра, команда1, команда2]
    
    Returns:
        Рейтинг сходства матчей
    """
    # Веса для разных полей
    weights = {
        'game': 0.6,      # Сниженный вес для типа игры
        'team1': 1.2,     # Увеличенный вес для первой команды
        'team2': 1.2      # Увеличенный вес для второй команды
    }
    
    try:
        # Нормализуем названия игр и команд
        game1 = extract_game_name(sp1[0])
        game2 = extract_game_name(sp2[0])
        team1_1 = normalize_team_name(sp1[1])
        team1_2 = normalize_team_name(sp1[2])
        team2_1 = normalize_team_name(sp2[1])
        team2_2 = normalize_team_name(sp2[2])
        
        # Сравниваем тип игры
        game_ratio = fuzz.WRatio(game1, game2) * weights['game']
        
        # Сравниваем названия команд
        # Прямое сравнение
        team1_direct = fuzz.WRatio(team1_1, team2_1) * weights['team1']
        team2_direct = fuzz.WRatio(team1_2, team2_2) * weights['team2']
        
        # Перекрестное сравнение (на случай, если команды указаны в разном порядке)
        team1_cross = fuzz.WRatio(team1_1, team2_2) * weights['team1']
        team2_cross = fuzz.WRatio(team1_2, team2_1) * weights['team2']
        
        # Дополнительная проверка: если обе команды имеют низкое сходство, это разные матчи
        min_direct_team_score = min(team1_direct, team2_direct) / weights['team1']
        min_cross_team_score = min(team1_cross, team2_cross) / weights['team1']
        
        # Если хотя бы одна команда имеет низкое сходство, снижаем общий рейтинг
        if max(min_direct_team_score, min_cross_team_score) < 60:
            team_ratio = 0  # Это разные матчи, если хотя бы одна команда совсем не похожа
        else:
            team_ratio = max(team1_direct + team2_direct, team1_cross + team2_cross)
        
        # Суммируем результаты
        sum_ratio = game_ratio + team_ratio
        
        # Полностью отключаем весь отладочный вывод
        
    except Exception as e:
        # Также не выводим ошибки для уменьшения вывода
        # print(f"Ошибка при сравнении матчей: {e}")
        sum_ratio = 0
    
    return sum_ratio

#analiz1(m1, m2)
#input()


def find_same_matches(sp_matches1, sp_matches2, stavka):    
    """Поиск одинаковых матчей между двумя списками
    
    Args:
        sp_matches1: Список матчей от первого букмекера
        sp_matches2: Список матчей от второго букмекера
        stavka: Сумма ставки для расчета вилок
    
    Returns:
        Количество найденных общих матчей
    """
    global sp_main_same_matches
    
    same_count = 0
    threshold = 180  # Сниженный порог для лучшего поиска совпадений
    
    # Создаем копию второго списка, чтобы не модифицировать оригинал
    sp_matches2_copy = sp_matches2.copy()
    
    # Фильтруем матчи без коэффициентов заранее
    valid_matches1 = [m for m in sp_matches1 if m[5] and (not isinstance(m[5], list) or any(m[5]))]
    valid_matches2 = [m for m in sp_matches2_copy if m[5] and (not isinstance(m[5], list) or any(m[5]))]
    
    # Перебираем все матчи из первого списка
    for m_1 in valid_matches1:        
        # Перебираем все матчи из второго списка
        for m_2 in valid_matches2:
            try:
                # Более гибкое сравнение дат - проверяем только день
                date1 = m_1[0].split(' ')[0] if ' ' in m_1[0] else m_1[0]
                date2 = m_2[0].split(' ')[0] if ' ' in m_2[0] else m_2[0]
                
                # Если даты не совпадают, пропускаем
                if date1 != date2:
                    continue
                    
                # Сравниваем матчи по названию игры и команд
                reit = analiz1(m_1[2:5], m_2[2:5])
                
                # Если рейтинг сходства выше порога, считаем матчи одинаковыми
                if reit > threshold:
                    # Удаляем матч из списка валидных матчей
                    if m_2 in valid_matches2:
                        valid_matches2.remove(m_2)
                    
                    # Рассчитываем вилку
                    raschet_vilok([m_1, m_2], stavka)
                    same_count += 1
                    break
            except Exception as e:
                # Не выводим ошибки сравнения, чтобы не засорять вывод
                continue
    
    return same_count


def find_max_kef(sp, ikef, books):
    # нахождение максимального кэфа    
    sp_kefs = []
    s_p = []
    
    for s in sp:
        try:
            if s[7] in books:
                continue
            
            if float(s[5][ikef]) not in s_p:
                s_p.append(float(s[5][ikef]))
                sp_kefs.append([float(s[5][ikef]), s])                    
        except: pass
    
    sp_kefs.sort(reverse = True)
    #print(sp_kefs)
    
    return sp_kefs[0]


def raschet_vilok(sp, stavka):
    # расчет вилок
    global sp_signals
    global FLAG_SAVE
    
    sp_vilkas = []
    
    try:
        books = []
        sp_k = []
        p1 = find_max_kef(sp, 0, books)    
        books.append(p1[1][7])        
        p2 = find_max_kef(sp, 2, books)
        
        # Проверяем, что это действительно разные команды
        team1_1 = normalize_team_name(p1[1][3])
        team1_2 = normalize_team_name(p1[1][4])
        team2_1 = normalize_team_name(p2[1][3])
        team2_2 = normalize_team_name(p2[1][4])
        
        # Если команды одинаковые, это не вилка
        if (team1_1 == team2_1 and team1_2 == team2_2) or (team1_1 == team2_2 and team1_2 == team2_1):
            print(f"Внимание: Одинаковые команды, это не вилка: {team1_1} vs {team1_2} и {team2_1} vs {team2_2}")
            return []
        
        p = 1/p1[0] + 1/p2[0]
        
        S1, S2, D1, D2, dohod = 0, 0, 0, 0, 0
        if p < 1:
            try:
                # Сумма ставок
                S1 = int(stavka/p1[0]/p)            
                S2 = int(stavka/p2[0]/p)
                
                # доходность
                D1 = int(S1*p1[0])
                D2 = int(S2*p2[0])
                
                sp_dohodn = [D1, D2]
                dohod = int(max(sp_dohodn)-stavka)
            except Exception as e:
                print(f"Ошибка при расчете ставок: {e}")
                return []
            
        sp_vilkas = [[p1[0], S1, D1, p1[1][7], p1[1][0], p1[1][2], p1[1][3], p1[1][4], p1[1][6]],
                    [p2[0], S2, D2, p2[1][7], p2[1][0], p2[1][2], p2[1][3], p2[1][4], p2[1][6]],
                    stavka, dohod]
    except Exception as e:
        print(f"Ошибка при расчете вилки: {e}")
        return []
    
    if len(sp_vilkas) != 0:
        # Создаем уникальный идентификатор для этой вилки
        vilka_id = f"{p1[1][-1]}_{p2[1][-1]}"
        
        # Проверяем, что это настоящая вилка с положительным доходом
        if dohod > 0:  
            if vilka_id not in [x[0] for x in sp_signals]:
                # Звуковой сигнал при вилке
                #winsound.PlaySound("SystemExit", winsound.SND_ALIAS)
                
                print('=== ВИЛКА ===')
                print(f"[{sp_vilkas[0][3]}] Команда 1 [{sp_vilkas[0][4]}] ({sp_vilkas[0][5]}) {sp_vilkas[0][6]} VS {sp_vilkas[0][7]}")
                print(f"[{sp_vilkas[1][3]}] Команда 2 [{sp_vilkas[1][4]}] ({sp_vilkas[1][5]}) {sp_vilkas[1][6]} VS {sp_vilkas[1][7]}")
                print(f'[{sp_vilkas[0][3]}] П1 ставка: {sp_vilkas[0][1]} за кэф {sp_vilkas[0][0]}')
                print(f'[{sp_vilkas[1][3]}] П2 ставка: {sp_vilkas[1][1]} за кэф {sp_vilkas[1][0]}')
                print(f'Минимальный доход при затрате {sp_vilkas[2]} руб. на матч = {sp_vilkas[3]} руб.')
                print('============================================================')
                print()
                
                # Подготовка данных для записи в Excel
                sign1 = [sp_vilkas[0][4], sp_vilkas[0][5], sp_vilkas[0][6], sp_vilkas[0][7], sp_vilkas[0][3], sp_vilkas[0][1], sp_vilkas[0][0], D1, sp_vilkas[0][8]]
                sign2 = [sp_vilkas[1][4], sp_vilkas[1][5], sp_vilkas[1][6], sp_vilkas[1][7], sp_vilkas[1][3], sp_vilkas[1][1], sp_vilkas[1][0], D2, sp_vilkas[1][8]]
                sign3 = ['Затраты', sp_vilkas[2], 'ДОХОД', sp_vilkas[3]]
                
                try:
                    # Создаем директорию, если она не существует
                    import os
                    os.makedirs('Сигналы', exist_ok=True)
                    
                    # Формируем имя файла
                    fname = datetime.now().strftime('%d_%m_%Y')
                    fname = f'Сигналы/Вилки_за_{fname}.xlsx'
                    
                    # Запись в файл без блокировки
                    zapis_v_file([sign1, sign2, sign3, ['']], fname, db)
                    
                    # Добавляем вилку в список найденных
                    sp_signals.append([vilka_id, sp_vilkas])
                except Exception as e:
                    print(f'[ОШИБКА ЗАПИСИ] => {e}')
        else:
            # Это не вилка, так как доход не положительный
            # Не записываем в Excel и не выводим подробную информацию
            pass
    
    return sp_vilkas
    
    

'''
sp = [['14.04.2024 01:00', '', 'Mobile Legends. MPL Latam. Best of 2', 'Vasco eSports', 'DreamMax e-Sports', [2.5, '', 1.9],
       'https://www.fon.bet/sports/football/105804/46793352/', 'fonbet', 46793352],
      ['14.04.2024 01:00', '', 'Mobile Legends. MPL Latam. Bo2', 'Vasco eSports', 'DreamMax e-Sports', [2.5, '', 1.6],
       'https://www.pari.ru/sports/esports/105804/46793352/', 'pari_ru', 46793352],
      ['14.04.2024 01:00', '', 'Mobile Legends. MPL LATAM Season 1', 'Vasco Esports', 'DreamMax e-Sports', [2.3, '', 2.1], '', 'betboom',
       'bWF0Y2gvb2Q6bWF0Y2g6NzY1MjQw']]

stavka = 100
raschet_vilok(sp, stavka)
input()
'''


def get_book(func):
    """Получает данные от букмекера и добавляет их в список
    
    Args:
        func: Результат выполнения функции парсера букмекера
    """
    return func

def get_all_books(bookmaker_functions):
    """Получает данные от всех букмекеров последовательно
    
    Args:
        bookmaker_functions: Список функций парсеров букмекеров
    
    Returns:
        Список результатов работы парсеров
    """
    results = []
    for parser_func in bookmaker_functions:
        try:
            print(f"Получение данных от {parser_func.__name__}...")
            data = parser_func()
            results.append(data)
            print(f"Получено {len(data)} событий от {parser_func.__name__}")
        except Exception as e:
            print(f"Ошибка при получении данных от {parser_func.__name__}: {str(e)}")
            results.append([])
    return results


def main(db: sqlite3.Connection):
    global stavka
    
    # Словарь всех доступных парсеров
    all_parsers = {
        # Закомментированы по запросу пользователя
        # 'fonbet': poisk_matchey_fonbet,
        # 'pari': poisk_matchey_pari,
        # 'olimpbet': poisk_matchey_olimpbet,
        'winline': poisk_matchey_winline,
        'leon': poisk_matchey_leon,
        'marathonbet': poisk_matchey_marathonbet
    }
    
    # Создаем список функций парсеров для всех букмекеров
    bookmaker_functions = []
    bookmaker_names = []
    for bookmaker, parser_func in all_parsers.items():
        bookmaker_functions.append(parser_func)
        bookmaker_names.append(bookmaker)
    
    # Получаем данные от всех букмекеров
    print("Сбор данных от всех букмекеров...")
    all_books_data = get_all_books(bookmaker_functions)
    
    # Создаем словарь с данными от каждого букмекера
    sp_matches_all_books = {}
    for i, bookmaker in enumerate(bookmaker_names):
        if i < len(all_books_data):
            sp_matches_all_books[bookmaker] = all_books_data[i]
    
    # Сравниваем все букмекеры со всеми, кроме пары Фонбет-Париматч
    for i, book1 in enumerate(bookmaker_names):
        for j, book2 in enumerate(bookmaker_names):
            # Пропускаем сравнение букмекера с самим собой
            if i >= j:
                continue
                
            # Пропускаем пару Фонбет-Париматч
            if (book1 == 'fonbet' and book2 == 'pari') or (book1 == 'pari' and book2 == 'fonbet'):
                print(f'Пропускаю пару {book1}-{book2} по запросу пользователя')
                continue
                
            if book1 in sp_matches_all_books and book2 in sp_matches_all_books:
                print(f'Провожу сопоставление между {book1} и {book2}... Ждите...')
                same_count = find_same_matches(sp_matches_all_books[book1], sp_matches_all_books[book2], stavka)
                print(f'Между {book1} и {book2} общих матчей => {same_count}')
            else:
                print(f"Пропускаю пару {book1}-{book2}: данные отсутствуют")

if __name__=="__main__":
    FLAG_SAVE = 0
    sp_signals = []

    print("Connecting to Database...")
    db = sqlite3.connect("stavki_db.sqlite3")
    print("Connection successfull! Trying to set it up...")
    cursor = db.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS stavki 
(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    name TEXT NOT NULL,
    p1_name TEXT NOT NULL,
    p2_name TEXT NOT NULL,
    p1_stavka INTEGER NOT NULL,
    p2_stavka INTEGER NOT NULL, 
    p1_kef REAL NOT NULL,
    p2_kef REAL NOT NULL, 
    p1_link TEXT NOT NULL,
    p2_link TEXT NOT NULL,
    dohod INTEGER NOT NULL,
    zatrati INTEGER NOT NULL,
    used BOOLEAN,
    UNIQUE(p1_link, p2_link)  -- Уникальность по двум полям
);
    """)
    print("Database set up and ready to work!")
    db.commit()

    while True:
        try:
            print('Введите размер банка для одного матча (например, 100): ')
            stavka = int(input('сумма: ').replace(',','.').strip())
            break
        except:
            pass

    print('Мониторинг запущен')
    x1 = 1
    while True:
        main(db)
        print(f'Проход: {x1}\n{"*"*30}')
        time.sleep(5)
        x1 += 1
    
    # чё то мы тут делаем с базой, читаем, удаляем и бла бла бла
    

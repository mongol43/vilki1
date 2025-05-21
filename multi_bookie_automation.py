import asyncio
import os
import json
import time
import sys
from camoufox import AsyncCamoufox
from bet_selectors_fixed import winline_auth, leon_auth, marathon_auth
from dotenv import load_dotenv
from odds_finder import collect_odds, click_by_odds_value, collect_odds_winline, collect_odds_leon, collect_odds_marathon

# Загружаем переменные окружения
load_dotenv()

# Глобальные переменные для хранения браузеров и страниц
browsers = {
    "winline": None,
    "leon": None,
    "marathon": None,
    # Другие букмекеры (закомментированы)
    # "fonbet": None,
    # "1xbet": None,
    # "olimp": None,
}

pages = {
    "winline": None,
    "leon": None,
    "marathon": None,
    # Другие букмекеры (закомментированы)
    # "fonbet": None,
    # "1xbet": None,
    # "olimp": None,
}

# Базовые URL букмекеров
base_urls = {
    "winline": "https://winline.ru/",
    "leon": "https://leon.ru/",
    "marathon": "https://www.marathonbet.ru/",
    # Другие букмекеры (закомментированы)
    # "fonbet": "https://www.fonbet.ru/",
    # "1xbet": "https://1xbet.ru/",
    # "olimp": "https://www.olimp.bet/",
}

# Функции авторизации для каждого букмекера
auth_functions = {
    "winline": winline_auth,
    "leon": leon_auth,
    "marathon": marathon_auth,
    # Другие букмекеры (закомментированы)
    # "fonbet": None,
    # "1xbet": None,
    # "olimp": None,
}

# Глобальная переменная для отслеживания готовности браузеров
browsers_ready = False

async def initialize_browser(bookmaker):
    """Инициализирует браузер для указанного букмекера и выполняет вход"""
    global browsers, pages
    
    print(f"Инициализация браузера для {bookmaker}...")
    
    try:
        # Создаем экземпляр браузера
        browser = AsyncCamoufox(headless=False, humanize=8)
        await browser.start()
        browsers[bookmaker] = browser
        
        # Создаем новую страницу
        page = await browser.new_page()
        pages[bookmaker] = page
        
        # Открываем сайт букмекера
        await page.goto(base_urls[bookmaker], timeout=60000)
        print(f"Сайт {bookmaker} открыт успешно")
        
        # Выполняем авторизацию, если функция авторизации доступна
        if auth_functions.get(bookmaker):
            try:
                print(f"Авторизация на {bookmaker}...")
                success = await auth_functions[bookmaker](page)
                if success:
                    print(f"✅ Авторизация на {bookmaker} успешна")
                else:
                    print(f"❌ Не удалось авторизоваться на {bookmaker}")
            except Exception as e:
                print(f"❌ Ошибка при авторизации на {bookmaker}: {e}")
        
        return True
    except Exception as e:
        print(f"❌ Ошибка при инициализации браузера для {bookmaker}: {e}")
        return False

async def place_bet_on_match(bookmaker, match_url, bet_type, stake_amount, map_number=None):
    """Размещает ставку на указанном матче
    
    Args:
        bookmaker (str): Букмекер (winline, leon, marathon)
        match_url (str): URL матча
        bet_type (str): Тип ставки (П1, П2)
        stake_amount (str): Сумма ставки
        map_number (int, optional): Номер карты (1, 2, 3). None для ставки на матч целиком
    """
    global pages
    
    page = pages.get(bookmaker)
    if not page:
        print(f"❌ Страница для {bookmaker} не инициализирована")
        return False
    
    try:
        # Переходим на страницу матча
        print(f"Переход на страницу матча {bookmaker}: {match_url}")
        await page.goto(match_url, timeout=60000)
        print(f"✅ Перешли на страницу матча {bookmaker}")
        
        # Небольшая задержка для загрузки страницы
        await asyncio.sleep(3)
        
        # Собираем коэффициенты со страницы
        print(f"Сбор коэффициентов для {bookmaker}...")
        odds_data = await collect_odds(page, bookmaker)
        
        # Выводим информацию о доступных ставках
        print(f"\n===== Доступные коэффициенты на {bookmaker} =====")
        if odds_data.get("match"):
            match_odds = odds_data["match"]
            print(f"Матч целиком: П1 = {match_odds.get('П1', 'N/A')}, П2 = {match_odds.get('П2', 'N/A')}")
        
        for map_key in ["map1", "map2", "map3"]:
            if odds_data.get(map_key) and odds_data[map_key]:
                map_odds = odds_data[map_key]
                map_num = map_key[-1]
                print(f"Карта {map_num}: П1 = {map_odds.get('П1', 'N/A')}, П2 = {map_odds.get('П2', 'N/A')}")
        print("=" * 45 + "\n")
        
        # Определяем, какой коэффициент нам нужен
        target_odds = None
        bet_section = "match" if map_number is None else f"map{map_number}"
        
        if bet_section in odds_data and bet_type in odds_data[bet_section]:
            target_odds = odds_data[bet_section][bet_type]
            print(f"Будем искать коэффициент {target_odds} для ставки {bet_type} {'на матч' if map_number is None else f'на карту {map_number}'}")
        else:
            print(f"❌ Не найден коэффициент для {bet_type} {'на матч' if map_number is None else f'на карту {map_number}'}")
            return False
        
        # Кликаем на кнопку с нужным коэффициентом
        print(f"Нажимаем на кнопку с коэффициентом {target_odds}...")
        clicked = await click_by_odds_value(page, bookmaker, target_odds, bet_type, map_number)
        
        if not clicked:
            print(f"❌ Не удалось найти кнопку с коэффициентом {target_odds}")
            return False
        
        # Вводим сумму ставки и подтверждаем
        if bookmaker == "winline":
            success = await complete_bet_winline(page, stake_amount)
        elif bookmaker == "leon":
            success = await complete_bet_leon(page, stake_amount)
        elif bookmaker == "marathon":
            success = await complete_bet_marathon(page, stake_amount)
        else:
            print(f"❌ Неизвестный букмекер: {bookmaker}")
            return False
        
        if success:
            bet_description = f"Ставка {bet_type} {'на матч' if map_number is None else f'на карту {map_number}'}"
            print(f"✅ {bet_description} с коэффициентом {target_odds} на сумму {stake_amount} размещена на {bookmaker}")
            return True
        else:
            print(f"❌ Не удалось завершить размещение ставки на {bookmaker}")
            return False
    except Exception as e:
        print(f"❌ Ошибка при размещении ставки на {bookmaker}: {e}")
        return False

async def complete_bet_winline(page, stake_amount):
    """Размещает ставку на Winline"""
    # Ждем немного для обновления купона после выбора ставки
    await asyncio.sleep(2)
    
    # JavaScript для ввода суммы ставки
    js_input_stake = f'''
        try {{
            // Метод 1: Поиск по селектору
            let input = document.querySelector('input[placeholder="Ставка"]');
            
            // Метод 2: Поиск среди всех input с плейсхолдером
            if (!input) {{
                const inputs = document.querySelectorAll('input');
                for (let i = 0; i < inputs.length; i++) {{
                    const inp = inputs[i];
                    if (inp.placeholder && (inp.placeholder.includes('тавка') || inp.placeholder.includes('умма'))) {{
                        input = inp;
                        break;
                    }}
                }}
            }}
            
            // Метод 3: Поиск любого поля ввода в купоне
            if (!input) {{
                const inputs = document.querySelectorAll('.ww-coupon input, input.ww-coupon__input');
                if (inputs.length > 0) {{
                    input = inputs[0];
                }}
            }}
            
            if (input) {{
                input.value = "{stake_amount}";
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                return true;
            }}
            
            return false;
        }} catch (error) {{
            console.error(`Ошибка при вводе суммы ставки: ${{error.message}}`);
            return false;
        }}
    '''
    
    # Вводим сумму ставки
    stake_input = await page.evaluate(js_input_stake)
    if not stake_input:
        raise Exception(f"Не удалось ввести сумму ставки {stake_amount} на Winline")
    
    await asyncio.sleep(1)
    
    # JavaScript для нажатия кнопки "Заключить пари"
    js_confirm_bet = '''
        try {
            // Метод 1: Поиск по селектору
            let button = document.querySelector('div.ww-btn.ww-btn--green');
            
            // Метод 2: Поиск среди всех кнопок по тексту
            if (!button) {
                const buttons = document.querySelectorAll('button, div.ww-btn');
                for (let i = 0; i < buttons.length; i++) {
                    const btn = buttons[i];
                    const text = btn.textContent.toLowerCase();
                    if (text.includes('сделать ставку') || text.includes('заключить пари') || text.includes('поставить')) {
                        button = btn;
                        break;
                    }
                }
            }
            
            // Метод 3: Поиск любой зеленой кнопки в купоне
            if (!button) {
                const greenButtons = document.querySelectorAll('.ww-coupon [class*="green"], .ww-coupon__controls [class*="btn"]');
                if (greenButtons.length > 0) {
                    button = greenButtons[0];
                }
            }
            
            if (button) {
                button.click();
                return true;
            }
            
            return false;
        } catch (error) {
            console.error(`Ошибка при подтверждении ставки: ${error.message}`);
            return false;
        }
    '''
    
    # Подтверждаем ставку
    bet_confirmed = await page.evaluate(js_confirm_bet)
    if not bet_confirmed:
        raise Exception(f"Не удалось подтвердить ставку на Winline")
    
    # Ждем завершения размещения ставки
    await asyncio.sleep(2)
    
    return True

async def complete_bet_leon(page, stake_amount):
    """Вводит сумму ставки и подтверждает купон на Leon"""
    # Ждем немного для обновления купона после выбора ставки
    await asyncio.sleep(2)
    
    # JavaScript для ввода суммы ставки
    js_input_stake = f'''
        try {{
            // Используем селектор с атрибутом type='tel'
            const input = document.querySelector('input[type="tel"]');
            if (input) {{
                input.value = "{stake_amount}";
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                return true;
            }}
            return false;
        }} catch (error) {{
            console.error(`Ошибка при вводе суммы ставки на Leon: ${{error.message}}`);
            return false;
        }}
    '''
    
    # Вводим сумму ставки
    stake_input = await page.evaluate(js_input_stake)
    if not stake_input:
        raise Exception(f"Не удалось ввести сумму ставки {stake_amount} на Leon")
    
    await asyncio.sleep(1)
    
    # JavaScript для нажатия кнопки "Заключить пари"
    js_confirm_bet = '''
        try {
            // Используем селектор с атрибутами data-test
            const button = document.querySelector('button[data-test-el="bet-slip-button_summary"][data-test-attr-mode="ready_to_place_bet"]');
            if (button) {
                button.click();
                return true;
            }
            return false;
        } catch (error) {
            console.error(`Ошибка при подтверждении ставки на Leon: ${error.message}`);
            return false;
        }
    '''
    
    # Подтверждаем ставку
    bet_confirmed = await page.evaluate(js_confirm_bet)
    if not bet_confirmed:
        raise Exception(f"Не удалось подтвердить ставку на Leon")
    
    await asyncio.sleep(2)
    
    return True

async def complete_bet_marathon(page, stake_amount):
    """Вводит сумму ставки и подтверждает купон на Marathon"""
    # Ждем немного для обновления купона после выбора ставки
    await asyncio.sleep(2)
    
    # JavaScript для ввода суммы ставки
    js_input_stake = f'''
        try {{
            // Используем селектор с атрибутом type="text" и placeholder="Сумма:"
            const input = document.querySelector('input[type="text"][placeholder="Сумма:"]');
            if (input) {{
                input.value = "{stake_amount}";
                input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                return true;
            }}
            return false;
        }} catch (error) {{
            console.error(`Ошибка при вводе суммы ставки на Marathon: ${{error.message}}`);
            return false;
        }}
    '''
    
    # Вводим сумму ставки
    stake_input = await page.evaluate(js_input_stake)
    if not stake_input:
        raise Exception(f"Не удалось ввести сумму ставки {stake_amount} на Marathon")
    
    await asyncio.sleep(1)
    
    # JavaScript для нажатия кнопки "Заключить пари"
    js_confirm_bet = '''
        try {
            // Используем селектор button.betslip-controls__placebet
            const button = document.querySelector('button.betslip-controls__placebet');
            if (button) {
                button.click();
                return true;
            }
            return false;
        } catch (error) {
            console.error(`Ошибка при подтверждении ставки на Marathon: ${error.message}`);
            return false;
        }
    '''
    
    # Подтверждаем ставку
    bet_confirmed = await page.evaluate(js_confirm_bet)
    if not bet_confirmed:
        raise Exception(f"Не удалось подтвердить ставку на Marathon")
    
    await asyncio.sleep(2)
    
    return True

async def initialize_all_browsers():
    """Инициализирует браузеры для всех букмекеров"""
    global browsers_ready
    
    print("Начинаем инициализацию всех браузеров...")
    
    # Создаем задачи для инициализации каждого браузера
    tasks = []
    for bookmaker in browsers.keys():
        tasks.append(initialize_browser(bookmaker))
    
    # Ждем завершения всех задач
    results = await asyncio.gather(*tasks)
    
    # Проверяем результаты
    success_count = sum(1 for r in results if r)
    print(f"Инициализировано {success_count} из {len(browsers)} браузеров")
    
    # Устанавливаем флаг готовности браузеров
    browsers_ready = success_count > 0
    
    return browsers_ready

async def wait_for_fork_signal():
    """Ожидает сигнала от вилки лайв"""
    global browsers_ready
    
    if not browsers_ready:
        print("❌ Браузеры не инициализированы! Запустите инициализацию перед ожиданием сигнала.")
        return
    
    print("\n" + "="*50)
    print("БРАУЗЕРЫ ГОТОВЫ И ОЖИДАЮТ СИГНАЛА ОТ ВИЛКИ ЛАЙВ")
    print("Формат сигнала: {bookmaker: 'winline', match_url: 'https://...', bet_type: 'П1', stake_amount: '100', map_number: 1}")
    print("map_number - опциональный параметр, если не указан, то ставка на матч целиком")
    print("Для тестирования можно ввести 'test' и нажать Enter")
    print("Для выхода введите 'exit' и нажать Enter")
    print("="*50 + "\n")
    
    # Бесконечный цикл ожидания сигнала
    while True:
        # В реальном сценарии здесь будет код для получения сигнала от вилки лайв
        # Например, через API, веб-сокеты, или другой механизм
        
        # Для демонстрации просто запрашиваем ввод пользователя
        signal = input("Ожидание сигнала (введите 'test' для тестирования или 'exit' для выхода): ")
        
        if signal.lower() == 'exit':
            print("Завершение работы...")
            break
        
        if signal.lower() == 'test':
            # Тестовый сигнал для Winline
            fork_data = {
                "bookmaker": "winline",
                "match_url": "https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13517852",
                "bet_type": "П1",
                "stake_amount": "50",
                "map_number": None
            }
            
            print(f"Получен тестовый сигнал: {fork_data}")
            
            # Размещаем ставку на основе тестовых данных
            try:
                result = await place_bet_on_match(
                    fork_data["bookmaker"],
                    fork_data["match_url"],
                    fork_data["bet_type"],
                    fork_data["stake_amount"],
                    fork_data["map_number"]
                )
                
                if result:
                    print(f"✅ Тестовая ставка успешно размещена на {fork_data['bookmaker']}")
                else:
                    print(f"❌ Не удалось разместить тестовую ставку на {fork_data['bookmaker']}")
            except Exception as e:
                print(f"❌ Ошибка при размещении тестовой ставки: {e}")
        
        else:
            try:
                # Попытка распарсить JSON из строки (в реальном сценарии сигнал может приходить в формате JSON)
                fork_data = json.loads(signal)
                
                # Проверяем, содержит ли сигнал все необходимые данные
                required_fields = ["bookmaker", "match_url", "bet_type", "stake_amount"]
                if all(field in fork_data for field in required_fields):
                    bookmaker = fork_data["bookmaker"]
                    match_url = fork_data["match_url"]
                    bet_type = fork_data["bet_type"]
                    stake_amount = fork_data["stake_amount"]
                    map_number = fork_data.get("map_number") # Опциональный параметр
                    
                    # Проверяем, инициализирован ли браузер для указанного букмекера
                    if bookmaker in browsers and browsers[bookmaker] is not None:
                        # Размещаем ставку
                        result = await place_bet_on_match(bookmaker, match_url, bet_type, stake_amount, map_number)
                        
                        if result:
                            print(f"✅ Ставка успешно размещена на {bookmaker}")
                        else:
                            print(f"❌ Не удалось разместить ставку на {bookmaker}")
                    else:
                        print(f"❌ Браузер для {bookmaker} не инициализирован")
                else:
                    print(f"❌ Неверный формат сигнала. Отсутствуют обязательные поля: {', '.join(f for f in required_fields if f not in fork_data)}")
            except json.JSONDecodeError:
                print("❌ Неверный формат JSON в сигнале")
            except Exception as e:
                print(f"❌ Ошибка при обработке сигнала: {e}")
        
        await asyncio.sleep(1)  # Небольшая пауза между проверками сигнала

async def main():
    """Основная функция скрипта"""
    print("Запуск скрипта multi_bookie_automation.py...")
    
    try:
        # Инициализируем все браузеры
        browsers_initialized = await initialize_all_browsers()
        
        if browsers_initialized:
            # Ожидаем сигналы от вилки лайв
            await wait_for_fork_signal()
        else:
            print("❌ Не удалось инициализировать браузеры. Проверьте логи и попробуйте снова.")
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"\nНеобработанное исключение: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nЗавершение работы программы...")
        print("ВНИМАНИЕ: Браузеры остаются открытыми для дальнейшего использования")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"\nКритическая ошибка: {e}")
        import traceback
        traceback.print_exc()
    print("\nПрограмма завершена. Браузеры остаются открытыми.")

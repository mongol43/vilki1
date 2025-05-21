import asyncio
import sys
import os
from camoufox import AsyncCamoufox
from odds_finder import collect_odds, click_by_odds_value
from bet_selectors_fixed import winline_auth
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# URL матча из запроса
TARGET_URL = "https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13522883"
BET_TYPE = "П2"  # Ставим на П2
STAKE_AMOUNT = "100"  # Сумма ставки

async def run_test():
    """Тестовая функция для ставки без подтверждения"""
    print(f"Начинаем тест для {TARGET_URL}")
    print(f"Будем ставить на {BET_TYPE}, сумма: {STAKE_AMOUNT}")
    
    # Создаем браузер
    browser = AsyncCamoufox(headless=False, humanize=8)
    await browser.start()
    
    try:
        # Создаем страницу
        page = await browser.new_page()
        
        # Сначала авторизуемся на сайте
        print("Переходим на главную страницу Winline для авторизации...")
        await page.goto("https://winline.ru/", timeout=60000)
        print("✅ Главная страница открыта")
        
        # Авторизация
        print("Начинаем процесс авторизации...")
        try:
            auth_success = await winline_auth(page)
            if auth_success:
                print("✅ Авторизация успешна")
            else:
                print("⚠️ Авторизация не удалась, но продолжаем работу")
        except Exception as auth_error:
            print(f"⚠️ Ошибка при авторизации: {auth_error}")
            print("Продолжаем без авторизации...")
        
        # После авторизации ждем немного
        await asyncio.sleep(3)
        
        # Переходим на страницу матча
        print(f"Переходим по ссылке матча {TARGET_URL}")
        await page.goto(TARGET_URL, timeout=60000)
        print("✅ Страница матча открыта")
        
        # Ждем загрузки страницы
        await asyncio.sleep(5)
        
        # Собираем коэффициенты
        print("Собираем доступные коэффициенты...")
        odds_data = await collect_odds(page, "winline")
        
        # Выводим информацию о доступных ставках
        print("\n===== Доступные коэффициенты =====")
        if odds_data.get("match"):
            match_odds = odds_data["match"]
            print(f"Матч целиком: П1 = {match_odds.get('П1', 'N/A')}, П2 = {match_odds.get('П2', 'N/A')}")
        
        for map_key in ["map1", "map2", "map3"]:
            if odds_data.get(map_key) and odds_data[map_key]:
                map_odds = odds_data[map_key]
                map_num = map_key[-1]
                print(f"Карта {map_num}: П1 = {map_odds.get('П1', 'N/A')}, П2 = {map_odds.get('П2', 'N/A')}")
        print("=" * 45 + "\n")
        
        # Определяем целевой коэффициент
        target_odds = None
        bet_section = "match"  # Ставим на весь матч
        
        if bet_section in odds_data and BET_TYPE in odds_data[bet_section]:
            target_odds = odds_data[bet_section][BET_TYPE]
            print(f"Будем искать коэффициент {target_odds} для ставки {BET_TYPE}")
        else:
            print(f"❌ Не найден коэффициент для {BET_TYPE}")
            return
        
        # Кликаем на кнопку с коэффициентом
        print(f"Нажимаем на кнопку с коэффициентом {target_odds}...")
        clicked = await click_by_odds_value(page, "winline", target_odds, BET_TYPE)
        
        if not clicked:
            print(f"❌ Не удалось найти кнопку с коэффициентом {target_odds}")
            return
        
        print("✅ Кнопка с коэффициентом успешно нажата")
        
        # Ждем обновления купона
        await asyncio.sleep(2)
        
        # Вводим сумму ставки, но НЕ подтверждаем
        print(f"Вводим сумму ставки: {STAKE_AMOUNT}...")
        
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
                    input.value = "{STAKE_AMOUNT}";
                    input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    return true;
                }}
                
                return false;
            }} catch (error) {{
                console.error(`Ошибка при вводе суммы ставки: ${{error.message}}`);
                return false;
            }}
        '''
        
        stake_input = await page.evaluate(js_input_stake)
        if stake_input:
            print("✅ Сумма ставки успешно введена")
        else:
            print("❌ Не удалось ввести сумму ставки")
        
        # Информируем пользователя о том, что тест завершен
        print("\n====== ТЕСТ ЗАВЕРШЕН ======")
        print(f"✅ Выбрана ставка {BET_TYPE} с коэффициентом {target_odds}")
        print(f"✅ Введена сумма ставки {STAKE_AMOUNT}")
        print("⚠️ Кнопка 'Заключить пари' НЕ НАЖАТА, как и запрашивалось")
        print("Браузер останется открытым для проверки")
        print("=" * 30)
        
        # Ждем, браузер остается открытым
        while True:
            await asyncio.sleep(10)
            
    except Exception as e:
        print(f"❌ Ошибка при выполнении теста: {e}")
        raise e
    finally:
        # Не закрываем браузер, он должен остаться открытым для проверки
        print("Браузер остается открытым...")

if __name__ == "__main__":
    try:
        asyncio.run(run_test())
    except KeyboardInterrupt:
        print("\nТест прерван пользователем")
    except Exception as e:
        print(f"\nКритическая ошибка: {e}")
        import traceback
        traceback.print_exc()
    print("\nДля завершения работы скрипта закройте окно браузера и нажмите Ctrl+C в консоли")

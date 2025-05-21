import asyncio
import sys
import time
from camoufox import AsyncCamoufox

# URL матча из запроса
TARGET_URL = "https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13522883"
BET_TYPE = "П2"  # Ставим на П2
STAKE_AMOUNT = "100"  # Сумма ставки

# Глобальные переменные для сохранения браузера
browser = None
async_fox = None

async def run_test():
    """Функция для тестирования ставки"""
    global browser, async_fox
    
    try:
        print("Запуск браузера для Winline...")
        sys.stdout.flush()  # Принудительный вывод
        
        # Используем контекстный менеджер с перехватом исключений
        async_fox = AsyncCamoufox(headless=False, humanize=8)
        browser = await async_fox.__aenter__()
        
        # Получаем страницу
        page = await browser.newPage()
        
        # Открываем страницу матча
        print(f"Переходим на страницу матча: {TARGET_URL}")
        await page.goto(TARGET_URL, timeout=60000)
        print("✅ Страница матча открыта")
        
        # Ждем загрузки страницы
        await asyncio.sleep(5)
        
        # Собираем доступные коэффициенты
        print("Собираем коэффициенты...")
        odds = await collect_odds(page)
        
        if odds.get("match") and BET_TYPE in odds["match"]:
            target_odds = odds["match"][BET_TYPE]
            print(f"Найден коэффициент {target_odds} для ставки {BET_TYPE}")
        else:
            print(f"❌ Не найден коэффициент для {BET_TYPE}")
            return
        
        # Кликаем на коэффициент
        print(f"Нажимаем на коэффициент {target_odds}...")
        clicked = await click_odds_button(page, target_odds)
        
        if clicked:
            print("✅ Успешно нажали на кнопку с коэффициентом")
        else:
            print("❌ Не удалось нажать на кнопку с коэффициентом")
            return
            
        # Ждем обновления купона
        print("Ждем обновления купона...")
        await asyncio.sleep(2)
        
        # Вводим сумму ставки
        print(f"Вводим сумму ставки: {STAKE_AMOUNT}...")
        entered = await enter_stake_amount(page, STAKE_AMOUNT)
        
        if entered:
            print("✅ Сумма ставки успешно введена")
        else:
            print("❌ Не удалось ввести сумму ставки")
        
        print("\n" + "="*50)
        print("✅ ТЕСТ УСПЕШНО ЗАВЕРШЕН")
        print(f"Выбрана ставка {BET_TYPE} с коэффициентом {target_odds}")
        print(f"Введена сумма ставки {STAKE_AMOUNT}")
        print("⚠️ Кнопка 'Заключить пари' НЕ НАЖАТА, как и требовалось")
        print("Браузер останется открытым для проверки")
        print("="*50)
        
        # Держим браузер открытым бесконечно
        while True:
            await asyncio.sleep(10)
            print("Браузер поддерживается открытым...")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return False

async def collect_odds(page):
    """Собирает коэффициенты со страницы"""
    js_code = '''
    try {
        const result = {
            match: {},
            map1: {},
            map2: {},
            map3: {}
        };
        
        // Основные коэффициенты на матч
        const mainContainer = document.querySelector('.bet-line--1');
        if (mainContainer) {
            const mainOdds = mainContainer.querySelectorAll('div.odd-btn');
            console.log('Найдено ' + mainOdds.length + ' основных коэффициентов');
            
            if (mainOdds.length >= 2) {
                result.match["П1"] = mainOdds[0].textContent.trim();
                result.match["П2"] = mainOdds[1].textContent.trim();
                console.log('П1: ' + result.match["П1"] + ', П2: ' + result.match["П2"]);
            }
        } else {
            console.log('Контейнер .bet-line--1 не найден');
            
            // Альтернативный поиск кнопок
            const oddBtns = document.querySelectorAll('div.odd-btn');
            if (oddBtns.length >= 2) {
                result.match["П1"] = oddBtns[0].textContent.trim();
                result.match["П2"] = oddBtns[1].textContent.trim();
                console.log('Альтернативный поиск - П1: ' + result.match["П1"] + ', П2: ' + result.match["П2"]);
            }
        }
        
        return result;
    } catch (error) {
        console.error("Ошибка при сборе коэффициентов:", error);
        return { match: {}, map1: {}, map2: {}, map3: {} };
    }
    '''
    
    try:
        return await page.evaluate(js_code)
    except Exception as e:
        print(f"Ошибка при сборе коэффициентов: {e}")
        return {"match": {}, "map1": {}, "map2": {}, "map3": {}}

async def click_odds_button(page, target_odds):
    """Кликает на кнопку с указанным коэффициентом"""
    js_code = f'''
    try {{
        console.log('Ищем кнопку с коэффициентом {target_odds}');
        
        // Функция для сравнения коэффициентов
        const compareOdds = (text, target) => {{
            const normalizedText = text.replace(/\\s+/g, '').replace(',', '.');
            const normalizedTarget = String(target).replace(/\\s+/g, '').replace(',', '.');
            
            if (normalizedText === normalizedTarget) return true;
            
            try {{
                const textValue = parseFloat(normalizedText);
                const targetValue = parseFloat(normalizedTarget);
                return Math.abs(textValue - targetValue) < 0.01;
            }} catch (e) {{
                return false;
            }}
        }};
        
        // Ищем кнопки с коэффициентами
        const oddBtns = document.querySelectorAll('div.odd-btn');
        console.log('Найдено ' + oddBtns.length + ' кнопок с коэффициентами');
        
        // Проверяем каждую кнопку
        for (const btn of oddBtns) {{
            const text = btn.textContent.trim();
            console.log('Проверяем кнопку с текстом: ' + text);
            
            if (compareOdds(text, "{target_odds}")) {{
                console.log('Найдена кнопка с коэффициентом: ' + text);
                btn.click();
                return true;
            }}
        }}
        
        return false;
    }} catch (error) {{
        console.error("Ошибка при поиске кнопки с коэффициентом:", error);
        return false;
    }}
    '''
    
    try:
        return await page.evaluate(js_code)
    except Exception as e:
        print(f"Ошибка при нажатии на кнопку с коэффициентом: {e}")
        return False

async def enter_stake_amount(page, amount):
    """Вводит сумму ставки"""
    js_code = f'''
    try {{
        console.log("Ищем поле для ввода суммы ставки...");
        
        // Попытка найти поле по атрибутам
        let input = document.querySelector('input[placeholder="Ставка"]');
        if (!input) {{
            input = document.querySelector('input.ww-coupon__input');
        }}
        
        // Если не нашли, ищем по всем input'ам
        if (!input) {{
            const inputs = document.querySelectorAll('input');
            console.log('Найдено ' + inputs.length + ' полей ввода');
            
            for (const inp of inputs) {{
                console.log('Проверяем поле: placeholder=' + (inp.placeholder || '') + ', type=' + inp.type);
                
                if (inp.placeholder && 
                    (inp.placeholder.includes('тавка') || 
                    inp.placeholder.includes('умма'))) {{
                    input = inp;
                    break;
                }}
            }}
        }}
        
        if (input) {{
            console.log('Найдено поле для ввода суммы: ' + (input.placeholder ? input.placeholder : 'без placeholder'));
            input.value = "{amount}";
            input.dispatchEvent(new Event('input', {{ bubbles: true }}));
            console.log('Введена сумма: {amount}');
            return true;
        }} else {{
            console.log("Поле для ввода суммы не найдено");
            return false;
        }}
    }} catch (error) {{
        console.error("Ошибка при вводе суммы ставки:", error);
        return false;
    }}
    '''
    
    try:
        return await page.evaluate(js_code)
    except Exception as e:
        print(f"Ошибка при вводе суммы ставки: {e}")
        return False

async def main():
    """Основная функция для запуска теста"""
    try:
        print("Запуск скрипта place_bet_p2.py...")
        await run_test()
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"\nКритическая ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nКонец работы скрипта. Браузер остается открытым.")

if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import time
import sys
from camoufox import AsyncCamoufox

# Глобальные переменные, чтобы браузер оставался в памяти
global_browser = None

async def open_winline():
    global global_browser
    
    try:
        print("Запускаем браузер...")
        # Создаем экземпляр, ТОЧНО как в bet_automation.py
        browser = AsyncCamoufox(headless=False, humanize=8)
        # Сохраняем ссылку глобально
        global_browser = browser
        
        print("Инициализируем браузер...")
        await browser.start()
        
        print("Создаем новую страницу...")
        page = await browser.new_page()  # используем new_page с подчеркиванием
        
        print("Открываем Winline...")
        await page.goto("https://winline.ru/", timeout=60000)
        print("Сайт открыт успешно!")
        
        # Бесконечный цикл, чтобы скрипт не завершался
        print("\n" + "=" * 50)
        print("БРАУЗЕР ОСТАНЕТСЯ ОТКРЫТЫМ")
        print("Для завершения нажмите Ctrl+C в консоли")
        print("=" * 50 + "\n")
        
        # Ожидаем вечно, пока пользователь не прервет скрипт
        while True:
            await asyncio.sleep(1)
            
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"Произошла ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("Скрипт завершает работу, но браузер должен остаться открытым")
        # Намеренно НЕ закрываем браузер

# Используем более простой способ запуска
if __name__ == "__main__":
    print("Запуск simple_browser.py...")
    try:
        # Используем run, а не get_event_loop и run_until_complete
        asyncio.run(open_winline())
    except KeyboardInterrupt:
        print("\nПрограмма прервана пользователем")
    except Exception as e:
        print(f"Неожиданная ошибка: {e}")
    print("Программа завершена")

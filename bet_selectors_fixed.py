import asyncio
import os
from camoufox import AsyncCamoufox
from dotenv import load_dotenv

async def slow_type(page, selector, text, delay=0.3):
    """Функция для медленного ввода текста с задержкой между символами"""
    await page.click(selector)  # Сначала кликаем на поле ввода
    for char in text:
        await page.keyboard.press(char)
        await asyncio.sleep(delay)  # Задержка между вводом символов

# Загружаем переменные окружения
load_dotenv()

async def get_credentials(service: str):
    """
    Принимает на вход название сервиса. Выдаёт список [Логин, Пароль]
    Поддерживаемые сервисы:
    * winline
    * leon
    * marathon
    """
    if service == "winline":
        return os.environ.get("WINLINE_LOGIN"), os.environ.get("WINLINE_PASSWORD")
    elif service == "leon":
        return os.environ.get("LEON_LOGIN"), os.environ.get("LEON_PASSWORD")
    elif service == "marathon":
        return os.environ.get("MARATHON_LOGIN"), os.environ.get("MARATHON_PASSWORD")
    else:
        return None, None

async def winline_auth(page):
    """Авторизация на Winline с использованием AsyncCamoufox"""
    print("Начало авторизации на Winline...")
    try:
        login, pwrd = await get_credentials("winline")
        print("Получены учетные данные для Winline")
        
        # Нажимаем кнопку входа
        login_button_selector = "button.ng-star-inserted:nth-child(1)"  # Селектор для кнопки входа на Winline
        print(f"Пытаемся найти и нажать кнопку входа: {login_button_selector}")
        await page.click(login_button_selector)
        print("Кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = ".input-field"  # Селектор для поля логина/телефона
        password_selector = ".ww-field__input"  # Селектор для поля пароля
        submit_selector = ".ww-login__btn"  # Селектор для кнопки входа
        print(f"Селекторы для полей ввода: {login_selector}, {password_selector}, {submit_selector}")
        
        # Ввод логина и пароля
        print(f"Вводим логин в поле: {login_selector}")
        await page.type(login_selector, login)
        print(f"Вводим пароль в поле: {password_selector}")
        await page.type(password_selector, pwrd)
        print(f"Нажимаем кнопку входа: {submit_selector}")
        await page.click(submit_selector)
        
        # Ждем успешной авторизации
        print("Ждем успешной авторизации (3 секунды)...")
        await asyncio.sleep(3)
        
        return True
    except Exception as e:
        print(f"Ошибка при авторизации на Winline: {e}")
        return False

async def leon_auth(page):
    """Авторизация на Leon с использованием AsyncCamoufox"""
    print("Начало авторизации на Leon...")
    try:
        login, pwrd = await get_credentials("leon")
        
        # Нажимаем первую кнопку входа
        login_button_selector = "a.button_ZO4e4:nth-child(1)"  # Селектор для первой кнопки входа на Leon
        print(f"Пытаемся найти и нажать первую кнопку входа: {login_button_selector}")
        await page.click(login_button_selector)
        print("Первая кнопка входа нажата")
        
        # Ждем появления второй кнопки
        print("Ждем появления второй кнопки (1 секунда)...")
        await asyncio.sleep(1)
        
        # Нажимаем вторую кнопку входа
        second_login_button = "div.tabs__slide--full-width_Ijg6L:nth-child(1) > button:nth-child(1)"
        print(f"Пытаемся найти и нажать вторую кнопку входа: {second_login_button}")
        await page.click(second_login_button)
        print("Вторая кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "input.text-flat-input_RHhsT[placeholder='Номер телефона']"  # Селектор для поля логина по классу и placeholder
        password_selector = "input[type='password']"  # Селектор для поля пароля
        submit_selector = "button.login__button_GrffS:nth-child(1)"  # Селектор для кнопки входа
        print(f"Селекторы для полей ввода: {login_selector}, {password_selector}, {submit_selector}")
        
        # Ввод логина и пароля
        print(f"Вводим логин в поле: {login_selector}")
        # Используем функцию slow_type для медленного ввода номера телефона
        await slow_type(page, login_selector, login, delay=0.3)
        print(f"Вводим пароль в поле: {password_selector}")
        await page.type(password_selector, pwrd)
        print(f"Нажимаем кнопку входа: {submit_selector}")
        await page.click(submit_selector)
        
        # Ждем успешной авторизации
        print("Ждем успешной авторизации (3 секунды)...")
        await asyncio.sleep(3)
        
        return True
    except Exception as e:
        print(f"Ошибка при авторизации на Leon: {e}")
        return False

async def marathon_auth(page):
    """Авторизация на Marathon с использованием AsyncCamoufox"""
    print("Начало авторизации на Marathon...")
    try:
        login, pwrd = await get_credentials("marathon")
        print("Получены учетные данные для Marathon")
        
        # Нажимаем кнопку входа
        login_button_selector = ".login-btn > span:nth-child(1)"  # Селектор для кнопки входа на Marathon
        print(f"Пытаемся найти и нажать кнопку входа: {login_button_selector}")
        await page.click(login_button_selector)
        print("Кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "input[type='tel'][autocomplete='tel'][autofocus='autofocus']"  # Селектор для поля логина по атрибутам
        password_selector = "input[type='password']"  # Селектор для поля пароля
        submit_selector = ".v-window-item--active > div:nth-child(1) > div:nth-child(2) > button:nth-child(1) > span:nth-child(1)"  # Селектор для кнопки входа
        print(f"Селекторы для полей ввода: {login_selector}, {password_selector}, {submit_selector}")

        # Ввод логина и пароля
        print(f"Вводим логин в поле: {login_selector}")
        # Используем функцию slow_type для медленного ввода номера телефона
        await slow_type(page, login_selector, login, delay=0.3)
        print(f"Вводим пароль в поле: {password_selector}")
        await page.type(password_selector, pwrd)
        print(f"Нажимаем кнопку входа: {submit_selector}")
        await page.click(submit_selector)
        
        # Ждем успешной авторизации
        print("Ждем успешной авторизации (3 секунды)...")
        await asyncio.sleep(3)
        
        return True
    except Exception as e:
        print(f"Ошибка при авторизации на Marathon: {e}")
        return False

async def open_winline_bet_page():
    """Открывает браузер с сайтом Winline, пытается авторизоваться и переходит на страницу ставок"""
    print("Открываем браузер для Winline...")
    async with AsyncCamoufox(headless=False, humanize=8) as browser:
        page = await browser.new_page()
        
        # Открываем сайт Winline
        await page.goto("https://winline.ru/", timeout=60000)
        print("Сайт Winline открыт")
        
        # Пытаемся авторизоваться
        try:
            await winline_auth(page)
            print("Попытка авторизации на Winline завершена")
        except Exception as e:
            print(f"Ошибка при авторизации на Winline: {e}")
        
        # Переходим на страницу ставок (например, киберспорт)
        try:
            await page.goto("https://winline.ru/stavki/sport/kibersport", timeout=60000)
            print("Перешли на страницу ставок Winline")
        except Exception as e:
            print(f"Ошибка при переходе на страницу ставок Winline: {e}")
        
        print("Теперь вы можете скопировать селекторы для:")
        print("1. Выбора исхода (например, победа команды)")
        print("2. Поля ввода суммы ставки")
        print("3. Кнопки подтверждения ставки")
        
        # Ждем, пока пользователь не закроет браузер
        await asyncio.Future()  # Бесконечное ожидание

async def open_leon_bet_page():
    """Открывает браузер с сайтом Leon, пытается авторизоваться и переходит на страницу ставок"""
    print("Открываем браузер для Leon...")
    async with AsyncCamoufox(headless=False, humanize=8) as browser:
        page = await browser.new_page()
        
        # Открываем сайт Leon
        await page.goto("https://leon.ru/", timeout=60000)
        print("Сайт Leon открыт")
        
        # Пытаемся авторизоваться
        try:
            await leon_auth(page)
            print("Попытка авторизации на Leon завершена")
        except Exception as e:
            print(f"Ошибка при авторизации на Leon: {e}")
        
        # Переходим на страницу ставок (например, киберспорт)
        try:
            await page.goto("https://leon.ru/bets/esports", timeout=60000)
            print("Перешли на страницу ставок Leon")
        except Exception as e:
            print(f"Ошибка при переходе на страницу ставок Leon: {e}")
        
        print("Теперь вы можете скопировать селекторы для:")
        print("1. Выбора исхода (например, победа команды)")
        print("2. Поля ввода суммы ставки")
        print("3. Кнопки подтверждения ставки")
        
        # Ждем, пока пользователь не закроет браузер
        await asyncio.Future()  # Бесконечное ожидание

async def open_marathon_bet_page():
    """Открывает браузер с сайтом Marathon, пытается авторизоваться и переходит на страницу ставок"""
    print("Открываем браузер для Marathon...")
    async with AsyncCamoufox(headless=False, humanize=8) as browser:
        page = await browser.new_page()
        
        # Открываем сайт Marathon
        await page.goto("https://www.marathonbet.ru/su/", timeout=60000)
        print("Сайт Marathon открыт")
        
        # Пытаемся авторизоваться
        try:
            await marathon_auth(page)
            print("Попытка авторизации на Marathon завершена")
        except Exception as e:
            print(f"Ошибка при авторизации на Marathon: {e}")
        
        # Переходим на страницу ставок (например, киберспорт)
        try:
            await page.goto("https://www.marathonbet.ru/su/esports/all", timeout=60000)
            print("Перешли на страницу ставок Marathon")
        except Exception as e:
            print(f"Ошибка при переходе на страницу ставок Marathon: {e}")
        
        print("Теперь вы можете скопировать селекторы для:")
        print("1. Выбора исхода (например, победа команды)")
        print("2. Поля ввода суммы ставки")
        print("3. Кнопки подтверждения ставки")
        
        # Ждем, пока пользователь не закроет браузер
        await asyncio.Future()  # Бесконечное ожидание

async def open_all_bookmakers():
    """Открывает все три букмекерские конторы одновременно в разных браузерах"""
    print("Запускаем все три букмекерские конторы одновременно...")
    
    # Создаем задачи для каждой букмекерской конторы
    tasks = [
        asyncio.create_task(open_winline_bet_page()),
        asyncio.create_task(open_leon_bet_page()),
        asyncio.create_task(open_marathon_bet_page())
    ]
    
    # Ждем завершения всех задач
    await asyncio.gather(*tasks)
    
    # Бесконечное ожидание, чтобы браузеры не закрывались
    print("\nВсе букмекерские конторы открыты. Браузеры останутся открытыми.")
    print("Для завершения программы нажмите Ctrl+C")
    await asyncio.Future()  # Бесконечное ожидание

async def main():
    print("Запуск букмекерских контор:")
    print("1. Только Winline")
    print("2. Только Leon")
    print("3. Только Marathon")
    print("4. Все букмекерские конторы одновременно")
    
    choice = input("Введите номер (1-4): ")
    
    if choice == "1":
        await open_winline_bet_page()
    elif choice == "2":
        await open_leon_bet_page()
    elif choice == "3":
        await open_marathon_bet_page()
    elif choice == "4":
        await open_all_bookmakers()
    else:
        print("Неверный выбор. Пожалуйста, введите число от 1 до 4.")

if __name__ == "__main__":
    asyncio.run(main())

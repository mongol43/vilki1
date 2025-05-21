print("=== Скрипт запускается... ===")
import time
import sqlite3
import asyncio
import os
from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime
from dotenv import dotenv_values
from dotenv import load_dotenv

print("=== Пытаемся импортировать AsyncCamoufox... ===")
try:
    from camoufox import AsyncCamoufox
    print("=== AsyncCamoufox успешно импортирован ===")
except ImportError as e:
    print(f"=== Ошибка при импорте AsyncCamoufox: {e} ===")

# Импортируем селекторы из bet_constants.py
try:
    from bet_constants import get_selectors
    USE_NEW_SELECTORS = True
    print("=== Используются новые селекторы из bet_constants.py ===")
except ImportError as e:
    USE_NEW_SELECTORS = False
    print(f"=== Файл bet_constants.py не найден, используются встроенные селекторы: {e} ===")

# Глобальные переменные для хранения браузеров
browsers = {
    'fonbet': None,
    'pari': None,
    'olimpbet': None,
    'winline': None,
    'leon': None,
    'marathonbet': None
}

async def process_link(p1: str, p1_stavka: int, p1_name: str) -> bool:
    """Обрабатывает ссылку и делает ставку на соответствующем сайте

    Args:
        p1: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды

    Returns:
        bool: Результат операции (успешно/неуспешно)
    """
    print(f"Стартовал. Тест. Ставка {p1_stavka}. Команда {p1_name}")

    if p1.startswith("https://www.fon"):
        print("Fonbet: пропускаем, так как нет аккаунта")
        return False
    elif p1.startswith("https://www.pari"):
        print("Pari: пропускаем, так как нет аккаунта")
        return False
    elif p1.startswith("https://www.olimp"):
        print("Olimpbet: пропускаем, так как нет аккаунта")
        return False
    elif p1.startswith("https://leon.ru"):
        print("Leon:")
        result = await leon_bet(p1, p1_stavka, p1_name)
    elif p1.startswith("https://winline.ru"):
        print("Winline:")
        result = await winline_bet(p1, p1_stavka, p1_name)
    elif p1.startswith("https://www.marathon"):
        print("Marathon:")
        result = await marathon_bet(p1, p1_stavka, p1_name)
    else:
        print(f"Неподдерживаемая ссылка: {p1}")
        return False
    
    return result

def get_credentials(service: str) -> List[str]:
    """
    Принимает на вход название сервиса. Выдаёт список [Логин, Пароль]
    Поддерживаемые сервисы:
    * olimpbet
    * fonbet
    * pari
    """
    config = dotenv_values(".env")
    login = config[f"{service}_login"]
    pwrd = config[f"{service}_password"]
    return [login, pwrd]

async def init_browser(site: str):
    """
    Инициализирует браузер AsyncCamoufox и авторизуется на указанном сайте
    
    Args:
        site: Название сайта (один из: 'fonbet', 'pari', 'olimpbet')
        
    Returns:
        Объект браузера AsyncCamoufox и страницу или None в случае ошибки
    """
    print(f"Начало инициализации браузера для {site}...")
    try:
        # Создаем новый браузер AsyncCamoufox
        print(f"Создание объекта AsyncCamoufox для {site}...")
        fox = AsyncCamoufox(headless=False)
        print(f"Вызываем __aenter__ для {site}...")
        browser = await fox.__aenter__()
        print(f"Браузер для {site} создан")
        
        # Создаем новую страницу
        print(f"Создание новой страницы для {site}...")
        page = await browser.new_page()
        print(f"Страница для {site} создана")
        
        # Переходим на соответствующий сайт
        if site == 'fonbet':
            await page.goto("https://www.fon.bet/authProcess/login/")
            # Авторизуемся на Fonbet
            if not await fonbet_auth(page):
                print("Failed to authorize on FonBet")
                await fox.__aexit__(None, None, None)
                return None
        elif site == 'pari':
            await page.goto("https://www.pari.ru/")
            # Авторизуемся на Pari
            if not await paribet_auth(page):
                print("Failed to authorize on PariBet")
                await fox.__aexit__(None, None, None)
                return None
        elif site == 'olimpbet':
            await page.goto("https://www.olimp.bet/")
            # Авторизуемся на Olimpbet
            if not await olimp_auth(page):
                print("Failed to authorize on OlimpBet")
                await fox.__aexit__(None, None, None)
                return None
        else:
            print(f"Unknown site: {site}")
            await fox.__aexit__(None, None, None)
            return None
            
        print(f"Successfully initialized and authorized on {site}")
        return (fox, page)
    except Exception as e:
        print(f"Error initializing browser for {site}: {e}")
        return None

async def fonbet_auth(page) -> bool:
    """
    Авторизация на Fonbet с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """
    try:
        login, pwrd = get_credentials("fonbet")
        
        # Селекторы для авторизации
        login_selector = "input.input--K8eyY[name='login']"  # Селектор для поля логина
        password_selector = "input[type='password'].input--K8eyY"  # Селектор для поля пароля
        submit_selector = "button.button--cKCx"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        await page.type(login_selector, login)
        await page.type(password_selector, pwrd)
        await page.click(submit_selector)
        
        # Ждем успешной авторизации
        await asyncio.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if await page.query_selector(success_selector):
            print("Авторизация на Fonbet успешна")
            return True
        else:
            print("Авторизация на Fonbet не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Fonbet: {e}")
        return False

async def paribet_auth(page) -> bool:
    """
    Авторизация на Pari с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """
    try:
        login, pwrd = get_credentials("pari")
        
        # Селекторы для авторизации
        login_button_selector = "button.login-button"  # Селектор для кнопки входа
        
        # Нажимаем на кнопку входа
        await page.click(login_button_selector)
        
        # Ждем появления формы авторизации
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "input#login"  # Селектор для поля логина
        password_selector = "input#password"  # Селектор для поля пароля
        submit_selector = "button.auth-button"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        await page.type(login_selector, login)
        await page.type(password_selector, pwrd)
        await page.click(submit_selector)
        
        # Ждем успешной авторизации
        await asyncio.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if await page.query_selector(success_selector):
            print("Авторизация на Pari успешна")
            return True
        else:
            print("Авторизация на Pari не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Pari: {e}")
        return False

async def olimp_auth(page) -> bool:
    """
    Авторизация на Olimpbet с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """

async def winline_auth(page) -> bool:
    """
    Авторизация на Winline с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """
    print("Начало авторизации на Winline...")
    try:
        login, pwrd = get_credentials("winline")
        print(f"Получены учетные данные для Winline: {login[:3]}{'*' * (len(login) - 3) if login else 'None'}")
        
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
        
        # Проверяем успешность авторизации
        success_selector = ".user-profile, .account-info"  # Селектор элемента, который появляется после успешной авторизации
        print(f"Проверяем наличие элемента успешной авторизации: {success_selector}")
        
        if await page.query_selector(success_selector):
            print("Авторизация на Winline успешна")
            return True
        else:
            print("Авторизация на Winline не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Winline: {e}")
        return False

async def marathon_auth(page) -> bool:
    """
    Авторизация на Marathon с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """
    print("Начало авторизации на Marathon...")
    try:
        login, pwrd = get_credentials("marathon")
        print(f"Получены учетные данные для Marathon: {login[:3]}{'*' * (len(login) - 3) if login else 'None'}")
        
        # Нажимаем кнопку входа
        login_button_selector = ".login-btn > span:nth-child(1)"  # Селектор для кнопки входа на Marathon
        print(f"Пытаемся найти и нажать кнопку входа: {login_button_selector}")
        await page.click(login_button_selector)
        print("Кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "#input-574"  # Селектор для поля логина
        password_selector = "#input-577"  # Селектор для поля пароля
        submit_selector = ".v-window-item--active > div:nth-child(1) > div:nth-child(2) > button:nth-child(1) > span:nth-child(1)"  # Селектор для кнопки входа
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
        
        # Проверяем успешность авторизации
        success_selector = ".account, .user-info"  # Селектор элемента, который появляется после успешной авторизации
        print(f"Проверяем наличие элемента успешной авторизации: {success_selector}")
        
        if await page.query_selector(success_selector):
            print("Авторизация на Marathon успешна")
            return True
        else:
            print("Авторизация на Marathon не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Marathon: {e}")
        return False

async def leon_auth(page) -> bool:
    """
    Авторизация на Leon с использованием AsyncCamoufox
    
    Args:
        page: Страница браузера AsyncCamoufox
        
    Returns:
        bool: Результат авторизации
    """
    print("Начало авторизации на Leon...")
    try:
        login, pwrd = get_credentials("leon")
        print(f"Получены учетные данные для Leon: {login[:3]}{'*' * (len(login) - 3) if login else 'None'}")
        
        # Нажимаем кнопку входа
        login_button_selector = "a.button_ZO4e4:nth-child(1), div.tabs__slide--full-width_Ijg6L:nth-child(1) > button:nth-child(1) > span:nth-child(1)"  # Селектор для кнопки входа на Leon
        print(f"Пытаемся найти и нажать кнопку входа: {login_button_selector}")
        await page.click(login_button_selector)
        print("Кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "#login-88311257-fc5c-40e8-aa8e-e4084d65135c"  # Селектор для поля логина
        password_selector = "#password-a993c230-49b9-4721-9e8f-fb32e1dec6f0"  # Селектор для поля пароля
        submit_selector = "button.login__button_GrffS:nth-child(1)"  # Селектор для кнопки входа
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
        
        # Проверяем успешность авторизации (проверяем наличие элемента, который появляется после успешной авторизации)
        success_selector = ".user-account, .user-info"  # Селектор элемента, который появляется после успешной авторизации
        print(f"Проверяем наличие элемента успешной авторизации: {success_selector}")
        
        if await page.query_selector(success_selector):
            print("Авторизация на Leon успешна")
            return True
        else:
            print("Авторизация на Leon не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Leon: {e}")
        return False
    print("Начало авторизации на Olimpbet...")
    try:
        login, pwrd = get_credentials("olimpbet")
        print(f"Получены учетные данные для Olimpbet: {login[:3]}{'*' * (len(login) - 3) if login else 'None'}")
        
        # Селекторы для авторизации
        # Используем атрибут data-qa для более надежного выбора элемента
        login_button_selector = "button[data-qa='loginButton']"  # Селектор для кнопки входа с использованием data-qa
        print(f"Пытаемся найти и нажать кнопку входа: {login_button_selector}")
        
        # Нажимаем на кнопку входа
        await page.click(login_button_selector)
        print("Кнопка входа нажата")
        
        # Ждем появления формы авторизации
        print("Ждем появления формы авторизации (2 секунды)...")
        await asyncio.sleep(2)
        
        # Селекторы для полей ввода (на основе предоставленных CSS-селекторов)
        login_selector = ".form--F03P6 > div:nth-child(1) > div:nth-child(2) > input:nth-child(1)"  # Селектор для поля логина
        password_selector = ".password--JutUe"  # Селектор для поля пароля
        submit_selector = "button[type='submit']"  # Селектор для кнопки входа (обычно кнопки отправки формы имеют атрибут type='submit')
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
        await asyncio.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".user-info, .profile-link"  # Селектор элемента, который появляется после успешной авторизации
        print(f"Проверяем наличие элемента успешной авторизации: {success_selector}")
        
        if await page.query_selector(success_selector):
            print("Авторизация на Olimpbet успешна")
            return True
        else:
            print("Авторизация на Olimpbet не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Olimpbet: {e}")
        return False

async def olimpbet_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Olimpbet с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на олимпбет...")
    try:
        async with AsyncCamoufox(headless=False) as browser:
            page = await browser.new_page()
            await page.goto(p1_link)
            await asyncio.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            await page.click(team_selector, by="xpath")
            await asyncio.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            await page.click(bet_button_selector)
            await asyncio.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            await page.fill(amount_input_selector, str(p1_stavka))
            await asyncio.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            await page.click(confirm_button_selector)
            await asyncio.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if await page.query_selector(success_selector):
                print("Ставка на Olimpbet успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Olimpbet")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Olimpbet: {e}")
        return False

async def pari_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Pari с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на пари...")
    try:
        async with AsyncCamoufox(headless=False) as browser:
            page = await browser.new_page()
            await page.goto(p1_link)
            await asyncio.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            await page.click(team_selector, by="xpath")
            await asyncio.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            await page.click(bet_button_selector)
            await asyncio.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            await page.fill(amount_input_selector, str(p1_stavka))
            await asyncio.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            await page.click(confirm_button_selector)
            await asyncio.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if await page.query_selector(success_selector):
                print("Ставка на Pari успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Pari")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Pari: {e}")
        return False

async def fonbet_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Fonbet с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на фонбет...")
    try:
        async with AsyncCamoufox(headless=False) as browser:
            page = await browser.new_page()
            await page.goto(p1_link)
            await asyncio.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            await page.click(team_selector, by="xpath")
            await asyncio.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            await page.click(bet_button_selector)
            await asyncio.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            await page.fill(amount_input_selector, str(p1_stavka))
            await asyncio.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            await page.click(confirm_button_selector)
            await asyncio.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if await page.query_selector(success_selector):
                print("Ставка на Fonbet успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Fonbet")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Fonbet: {e}")
        return False

async def main():
    print("Начало выполнения функции main()")
    try:
        db = sqlite3.connect("stavki_db.sqlite3")
        print("Connection to the Database established. Reading...")
        print('-'*10)
        cursor = db.cursor()

        # Сразу создаём браузеры и логинимся, ради прибавки к скорости
        print("Скрипт запущен и готов к работе!")
        print("Инициализация браузеров с использованием AsyncCamoufox...")
    except Exception as e:
        print(f"Ошибка при инициализации базы данных: {e}")
        return
    
    # Инициализация браузеров с использованием AsyncCamoufox
    
    while True:
        # Инициализация браузеров с использованием AsyncCamoufox
        # Закомментирован запуск Fonbet, так как для него нет аккаунта
        # fonbet_result = await init_browser('fonbet')
        # if not fonbet_result:
        #     print("Failed to initialize FonBet browser")
        #     continue
        # 
        # fonbet_fox, fonbet_page = fonbet_result
            
        # Закомментирован запуск Pari, так как для него тоже нет аккаунта
        # pari_result = await init_browser('pari')
        # if not pari_result:
        #     print("Failed to initialize PariBet browser")
        #     continue
        # 
        # pari_fox, pari_page = pari_result
            
        # Закомментирован запуск Olimpbet, так как с ним тоже возникают проблемы
        # print("Пытаемся запустить браузер для Olimpbet...")
        # try:
        #     olimp_result = await init_browser('olimpbet')
        #     if not olimp_result:
        #         print("Failed to initialize OlimpBet browser")
        #         # await pari_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Pari
        #         continue
        #     
        #     print("Браузер для Olimpbet успешно запущен")
        #     olimp_fox, olimp_page = olimp_result
        # except Exception as e:
        #     print(f"Ошибка при запуске браузера для Olimpbet: {e}")
        #     continue
        
        # Добавляем пустые переменные для совместимости с остальным кодом
        olimp_fox = None
        olimp_page = None
            
        # Теперь все браузеры инициализированы и авторизованы
        while True:
            cursor.execute("SELECT name, p1_name, p2_name, p1_stavka, p2_stavka, p1_kef, p2_kef, p1_link, p2_link, dohod, zatrati FROM stavki WHERE used = 0 ORDER BY id DESC LIMIT 1 ")
            to_bet = cursor.fetchone()
            if not to_bet:
                print("В БД нет событий. Простаиваю секунду...")
            else:
                cursor.execute(f"UPDATE stavki SET used = 1 WHERE p1_link = '{to_bet[7]}' and p2_link = '{to_bet[8]}'")
                db.commit()
                print(f"Текущее событие: {to_bet[0]}\n{to_bet[1]} VS {to_bet[2]}\nСтавки: {to_bet[3]} | {to_bet[4]}\nКэфы: {to_bet[5]} | {to_bet[6]}\nДоход: {to_bet[9]} при Затратах: {to_bet[10]}")
                print('-'*10)
                p1_link = to_bet[7]
                p2_link = to_bet[8]
                p1_name = to_bet[1]
                p2_name = to_bet[2]
                p1_stavka = to_bet[3]
                p2_stavka = to_bet[4]
                if (p1_stavka >= 30 and p2_stavka >= 30):
                    # Передаем только необходимые параметры в соответствии с определением функции
                    result = await process_link(p1_link, p1_stavka, p1_name)
                else:
                    result = False
                    print("Bets are less than 30 rubles! Aborting!")
                if result:
                    await process_link(p2_link, p2_stavka, p2_name)
                    print("Обновляю браузеры...")
                    # Закрываем браузеры с использованием AsyncCamoufox
                    # await fonbet_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Fonbet
                    # await pari_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Pari
                    # await olimp_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Olimpbet
                    break
                else:
                    print("Первая ставка провалилась. Вторую не делаю!")
                    print("Обновляю браузеры...")
                    # Закрываем браузеры с использованием AsyncCamoufox
                    # await fonbet_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Fonbet
                    # await pari_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Pari
                    # await olimp_fox.__aexit__(None, None, None)  # Закомментировано, так как не используем Olimpbet
                    break
            await asyncio.sleep(1)

async def winline_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Winline с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    try:
        print(f"Начинаю ставку на Winline: {p1_link}")
        
        # Инициализируем браузер
        browser = browsers.get('winline')
        if not browser:
            print("Браузер Winline не инициализирован, создаю новый")
            browser, page = await init_browser('winline')
            if not browser or not page:
                print("Не удалось инициализировать браузер Winline")
                return False
        else:
            page = await browser.new_page()
        
        # Переходим по ссылке
        await page.goto(p1_link, timeout=60000)
        print(f"Перешел по ссылке: {p1_link}")
        
        # Ждем загрузки страницы
        await asyncio.sleep(5)
        
        # Используем новые селекторы из bet_constants.py, если доступны
        if USE_NEW_SELECTORS:
            selectors = get_selectors("winline")
            bet_button_selector = selectors["bet_buttons"]
            stake_input_selector = selectors["stake_input"]
            place_bet_button_selector = selectors["place_bet_button"]
        else:
            # Используем встроенные селекторы
            bet_button_selector = ".ng-star-inserted.bet-line--1.bet-line > .ng-star-inserted.bet-line__coefs-wrapper > div.ng-star-inserted.odd-btn"
            stake_input_selector = "input.ww-field__input--coupon[placeholder='Ставка']"
            place_bet_button_selector = "div.ww-btn.ww-btn--green.ww-btn--medium"
        
        # Находим и нажимаем на кнопку ставки (П1 - первая кнопка)
        print(f"Ищу кнопку ставки по селектору: {bet_button_selector}")
        bet_buttons = await page.query_selector_all(bet_button_selector)
        if not bet_buttons or len(bet_buttons) < 1:
            print("Не удалось найти кнопку ставки")
            return False
        
        # Нажимаем на первую кнопку (П1)
        await bet_buttons[0].click()
        print("Нажал на кнопку ставки")
        await asyncio.sleep(2)
        
        # Вводим сумму ставки
        print(f"Ищу поле ввода суммы по селектору: {stake_input_selector}")
        stake_input = await page.query_selector(stake_input_selector)
        if not stake_input:
            print("Не удалось найти поле ввода суммы ставки")
            return False
        
        # Очищаем поле и вводим сумму
        await stake_input.fill("")
        await stake_input.type(str(p1_stavka))
        print(f"Ввел сумму ставки: {p1_stavka}")
        await asyncio.sleep(1)
        
        # Находим и нажимаем кнопку "Заключить пари"
        print(f"Ищу кнопку 'Заключить пари' по селектору: {place_bet_button_selector}")
        place_bet_button = await page.query_selector(place_bet_button_selector)
        if not place_bet_button:
            print("Не удалось найти кнопку 'Заключить пари'")
            return False
        
        # Размещаем реальную ставку
        await place_bet_button.click()
        print("Кнопка 'Заключить пари' нажата")
        
        print("Ставка на Winline успешно размещена")
        return True
        
    except Exception as e:
        print(f"Ошибка при размещении ставки на Winline: {e}")
        return False

async def leon_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Leon с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    try:
        print(f"Начинаю ставку на Leon: {p1_link}")
        
        # Инициализируем браузер
        browser = browsers.get('leon')
        if not browser:
            print("Браузер Leon не инициализирован, создаю новый")
            browser, page = await init_browser('leon')
            if not browser or not page:
                print("Не удалось инициализировать браузер Leon")
                return False
        else:
            page = await browser.new_page()
        
        # Переходим по ссылке
        await page.goto(p1_link, timeout=60000)
        print(f"Перешел по ссылке: {p1_link}")
        
        # Ждем загрузки страницы
        await asyncio.sleep(5)
        
        # Используем новые селекторы из bet_constants.py, если доступны
        if USE_NEW_SELECTORS:
            selectors = get_selectors("leon")
            bet_button_selector = selectors["bet_buttons"]
            stake_input_selector = selectors["stake_input"]
            place_bet_button_selector = selectors["place_bet_button"]
        else:
            # Используем встроенные селекторы
            bet_button_selector = "button.sportline-group-market-runner_U7Dav.sport-event-details-item__runner_bQQS2"
            stake_input_selector = "input.stake-input__value_8O3Ni"
            place_bet_button_selector = "button.button_ZO4e4.button--full-width_D7IES.button--uppercase_nu7Lo[data-test-el='bet-slip-button_summary']"
        
        # Находим и нажимаем на кнопку ставки (П1 - первая кнопка)
        print(f"Ищу кнопку ставки по селектору: {bet_button_selector}")
        bet_buttons = await page.query_selector_all(bet_button_selector)
        if not bet_buttons or len(bet_buttons) < 1:
            print("Не удалось найти кнопку ставки")
            return False
        
        # Нажимаем на первую кнопку (П1)
        await bet_buttons[0].click()
        print("Нажал на кнопку ставки")
        await asyncio.sleep(2)
        
        # Вводим сумму ставки
        print(f"Ищу поле ввода суммы по селектору: {stake_input_selector}")
        stake_input = await page.query_selector(stake_input_selector)
        if not stake_input:
            print("Не удалось найти поле ввода суммы ставки")
            return False
        
        # Очищаем поле и вводим сумму
        await stake_input.fill("")
        await stake_input.type(str(p1_stavka))
        print(f"Ввел сумму ставки: {p1_stavka}")
        await asyncio.sleep(1)
        
        # Находим и нажимаем кнопку "Заключить пари"
        print(f"Ищу кнопку 'Заключить пари' по селектору: {place_bet_button_selector}")
        place_bet_button = await page.query_selector(place_bet_button_selector)
        if not place_bet_button:
            print("Не удалось найти кнопку 'Заключить пари'")
            return False
        
        # Размещаем реальную ставку
        await place_bet_button.click()
        print("Кнопка 'Заключить пари' нажата")
        
        print("Ставка на Leon успешно размещена")
        return True
        
    except Exception as e:
        print(f"Ошибка при размещении ставки на Leon: {e}")
        return False

async def marathon_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Marathon с использованием AsyncCamoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    try:
        print(f"Начинаю ставку на Marathon: {p1_link}")
        
        # Инициализируем браузер
        browser = browsers.get('marathonbet')
        if not browser:
            print("Браузер Marathon не инициализирован, создаю новый")
            browser, page = await init_browser('marathonbet')
            if not browser or not page:
                print("Не удалось инициализировать браузер Marathon")
                return False
        else:
            page = await browser.new_page()
        
        # Переходим по ссылке
        await page.goto(p1_link, timeout=60000)
        print(f"Перешел по ссылке: {p1_link}")
        
        # Ждем загрузки страницы
        await asyncio.sleep(5)
        
        # Используем новые селекторы из bet_constants.py, если доступны
        if USE_NEW_SELECTORS:
            selectors = get_selectors("marathon")
            bet_button_selector = selectors["bet_buttons"]
            stake_input_selector = selectors["stake_input"]
            place_bet_button_selector = selectors["place_bet_button"]
        else:
            # Используем встроенные селекторы
            bet_button_selector = ".market-table-name"  # Примерный селектор, требуется уточнение
            stake_input_selector = "input[placeholder='Сумма:']"
            place_bet_button_selector = "button.betslip-controls__placebet"
        
        # Находим и нажимаем на кнопку ставки (П1 - первая кнопка)
        print(f"Ищу кнопку ставки по селектору: {bet_button_selector}")
        bet_buttons = await page.query_selector_all(bet_button_selector)
        if not bet_buttons or len(bet_buttons) < 1:
            print("Не удалось найти кнопку ставки")
            return False
        
        # Нажимаем на первую кнопку (П1)
        await bet_buttons[0].click()
        print("Нажал на кнопку ставки")
        await asyncio.sleep(2)
        
        # Вводим сумму ставки
        print(f"Ищу поле ввода суммы по селектору: {stake_input_selector}")
        stake_input = await page.query_selector(stake_input_selector)
        if not stake_input:
            print("Не удалось найти поле ввода суммы ставки")
            return False
        
        # Очищаем поле и вводим сумму
        await stake_input.fill("")
        await stake_input.type(str(p1_stavka))
        print(f"Ввел сумму ставки: {p1_stavka}")
        await asyncio.sleep(1)
        
        # Находим и нажимаем кнопку "Заключить пари"
        print(f"Ищу кнопку 'Заключить пари' по селектору: {place_bet_button_selector}")
        place_bet_button = await page.query_selector(place_bet_button_selector)
        if not place_bet_button:
            print("Не удалось найти кнопку 'Заключить пари'")
            return False
        
        # Размещаем реальную ставку
        await place_bet_button.click()
        print("Кнопка 'Заключить пари' нажата")
        
        print("Ставка на Marathon успешно размещена")
        return True
        
    except Exception as e:
        print(f"Ошибка при размещении ставки на Marathon: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(main())

import time
import sqlite3
import asyncio
import os
from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime
from dotenv import dotenv_values
from camoufox import Camoufox

# Глобальные переменные для хранения браузеров
browsers = {
    'fonbet': None,
    'pari': None,
    'olimpbet': None,
    'winline': None,
    'leon': None,
    'marathonbet': None
}

def process_link(p1: str, p1_stavka: int, p1_name: str) -> bool:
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
        print("Fonbet:")
        result = fonbet_bet(p1, p1_stavka, p1_name)
    elif p1.startswith("https://www.pari"):
        print("Pari:")
        result = pari_bet(p1, p1_stavka, p1_name)
    elif p1.startswith("https://www.olimp"):
        print("Olimpbet:")
        result = olimpbet_bet(p1, p1_stavka, p1_name)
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

def init_browser(site: str):
    """
    Инициализирует браузер Camoufox и авторизуется на указанном сайте
    
    Args:
        site: Название сайта (один из: 'fonbet', 'pari', 'olimpbet')
        
    Returns:
        Объект браузера Camoufox или None в случае ошибки
    """
    try:
        # Создаем новый браузер Camoufox
        fox = Camoufox(headless=False)
        browser = fox.__enter__()
        
        # Создаем новую страницу
        page = browser.new_page()
        
        # Переходим на соответствующий сайт
        if site == 'fonbet':
            page.goto("https://www.fon.bet/authProcess/login/")
            # Авторизуемся на Fonbet
            if not fonbet_auth(page):
                print("Failed to authorize on FonBet")
                fox.__exit__(None, None, None)
                return None
        elif site == 'pari':
            page.goto("https://www.pari.ru/")
            # Авторизуемся на Pari
            if not paribet_auth(page):
                print("Failed to authorize on PariBet")
                fox.__exit__(None, None, None)
                return None
        elif site == 'olimpbet':
            page.goto("https://www.olimp.bet/")
            # Авторизуемся на Olimpbet
            if not olimp_auth(page):
                print("Failed to authorize on OlimpBet")
                fox.__exit__(None, None, None)
                return None
        else:
            print(f"Unknown site: {site}")
            fox.__exit__(None, None, None)
            return None
            
        print(f"Successfully initialized and authorized on {site}")
        return fox
    except Exception as e:
        print(f"Error initializing browser for {site}: {e}")
        return None

def fonbet_auth(page) -> bool:
    """
    Авторизация на Fonbet с использованием Camoufox
    
    Args:
        page: Страница браузера Camoufox
        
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
        page.type(login_selector, login)
        page.type(password_selector, pwrd)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Fonbet успешна")
            return True
        else:
            print("Авторизация на Fonbet не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Fonbet: {e}")
        return False

def paribet_auth(page) -> bool:
    """
    Авторизация на Pari с использованием Camoufox
    
    Args:
        page: Страница браузера Camoufox
        
    Returns:
        bool: Результат авторизации
    """
    try:
        login, pwrd = get_credentials("pari")
        
        # Селекторы для авторизации
        login_button_selector = "button.login-button"  # Селектор для кнопки входа
        
        # Нажимаем на кнопку входа
        page.click(login_button_selector)
        
        # Ждем появления формы авторизации
        time.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "input#login"  # Селектор для поля логина
        password_selector = "input#password"  # Селектор для поля пароля
        submit_selector = "button.auth-button"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, pwrd)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Pari успешна")
            return True
        else:
            print("Авторизация на Pari не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Pari: {e}")
        return False

def olimp_auth(page) -> bool:
    """
    Авторизация на Olimpbet с использованием Camoufox
    
    Args:
        page: Страница браузера Camoufox
        
    Returns:
        bool: Результат авторизации
    """
    try:
        login, pwrd = get_credentials("olimpbet")
        
        # Селекторы для авторизации
        login_button_selector = "button.login-button"  # Селектор для кнопки входа
        
        # Нажимаем на кнопку входа
        page.click(login_button_selector)
        
        # Ждем появления формы авторизации
        time.sleep(2)
        
        # Селекторы для полей ввода
        login_selector = "input#auth_id_email"  # Селектор для поля логина
        password_selector = "input#auth_id_password"  # Селектор для поля пароля
        submit_selector = "button.auth-button"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, pwrd)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".user-info, .profile-link"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Olimpbet успешна")
            return True
        else:
            print("Авторизация на Olimpbet не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Olimpbet: {e}")
        return False

def olimpbet_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Olimpbet с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на олимпбет...")
    try:
        with Camoufox(headless=False) as browser:
            page = browser.new_page()
            page.goto(p1_link)
            time.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            page.click(team_selector, by="xpath")
            time.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            page.click(bet_button_selector)
            time.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            page.fill(amount_input_selector, str(p1_stavka))
            time.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            page.click(confirm_button_selector)
            time.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if page.query_selector(success_selector):
                print("Ставка на Olimpbet успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Olimpbet")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Olimpbet: {e}")
        return False

def pari_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Pari с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на пари...")
    try:
        with Camoufox(headless=False) as browser:
            page = browser.new_page()
            page.goto(p1_link)
            time.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            page.click(team_selector, by="xpath")
            time.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            page.click(bet_button_selector)
            time.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            page.fill(amount_input_selector, str(p1_stavka))
            time.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            page.click(confirm_button_selector)
            time.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if page.query_selector(success_selector):
                print("Ставка на Pari успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Pari")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Pari: {e}")
        return False

def fonbet_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Fonbet с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на фонбет...")
    try:
        with Camoufox(headless=False) as browser:
            page = browser.new_page()
            page.goto(p1_link)
            time.sleep(3)  # Даем время на загрузку страницы
            
            # Находим нужную команду и кликаем на нее
            team_selector = f"//div[contains(text(), '{p1_name}')]"
            page.click(team_selector, by="xpath")
            time.sleep(1)
            
            # Открываем купон ставки
            bet_button_selector = ".bet-button"
            page.click(bet_button_selector)
            time.sleep(1)
            
            # Вводим сумму ставки
            amount_input_selector = "input.amount-input"
            page.fill(amount_input_selector, str(p1_stavka))
            time.sleep(1)
            
            # Подтверждаем ставку
            confirm_button_selector = "button.confirm-button"
            page.click(confirm_button_selector)
            time.sleep(3)
            
            # Проверяем успешность ставки
            success_selector = ".bet-success-message"
            if page.query_selector(success_selector):
                print("Ставка на Fonbet успешно сделана")
                return True
            else:
                print("Не удалось сделать ставку на Fonbet")
                return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на Fonbet: {e}")
        return False

async def main():
    db = sqlite3.connect("stavki_db.sqlite3")
    print("Connection to the Database established. Reading...")
    print('-'*10)
    cursor = db.cursor()

    # Сразу создаём браузеры и логинимся, ради прибавки к скорости
    print("Скрипт запущен и готов к работе!")
    print("Инициализация браузеров с использованием Camoufox...")
    
    # Инициализация браузеров с использованием Camoufox
    while True:
        # Инициализация браузеров с использованием Camoufox
        fonbet_fox = init_browser('fonbet')
        if not fonbet_fox:
            print("Failed to initialize FonBet browser")
            continue
            
        pari_fox = init_browser('pari')
        if not pari_fox:
            print("Failed to initialize PariBet browser")
            fonbet_fox.__exit__(None, None, None)
            continue
            
        olimp_fox = init_browser('olimpbet')
        if not olimp_fox:
            print("Failed to initialize OlimpBet browser")
            fonbet_fox.__exit__(None, None, None)
            pari_fox.__exit__(None, None, None)
            continue
            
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
                    result = process_link(p1_link, p1_stavka, p1_name)
                else:
                    result = False
                    print("Bets are less than 30 rubles! Aborting!")
                if result:
                    process_link(p2_link, p2_stavka, p2_name)
                    print("Обновляю браузеры...")
                    # Закрываем браузеры с использованием Camoufox
                    fonbet_fox.__exit__(None, None, None)
                    pari_fox.__exit__(None, None, None)
                    olimp_fox.__exit__(None, None, None)
                    break
                else:
                    print("Первая ставка провалилась. Вторую не делаю!")
                    print("Обновляю браузеры...")
                    # Закрываем браузеры с использованием Camoufox
                    fonbet_fox.__exit__(None, None, None)
                    pari_fox.__exit__(None, None, None)
                    olimp_fox.__exit__(None, None, None)
                    break
            time.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())

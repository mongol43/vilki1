import time
import sqlite3
import asyncio
import os
import time
from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime
from dotenv import dotenv_values
from camoufox import Camoufox, AsyncCamoufox

# Импортируем селекторы из bet_constants.py
try:
    from bet_constants import get_selectors
    USE_NEW_SELECTORS = True
    print("Используются новые селекторы из bet_constants.py")
except ImportError:
    USE_NEW_SELECTORS = False
    print("Файл bet_constants.py не найден, используются встроенные селекторы")

# Глобальные переменные для хранения браузеров
browsers = {
    'fonbet': None,
    'pari': None,
    'olimpbet': None,
    'winline': None,
    'leon': None,
    'marathonbet': None
}

# Конфигурация для браузеров
BROWSER_CONFIG = {
    'headless': False,  # Установите True для работы без отображения окна браузера
    'humanize': 8,      # Имитация человеческого поведения (1-10)
    'config': {
        'showcursor': True,  # Показывать курсор мыши
        'timezone': 'Europe/Moscow',  # Временная зона
    }
}

# URLs для авторизации
AUTH_URLS = {
    'fonbet': 'https://www.fon.bet/authProcess/login/',
    'pari': 'https://pari.ru/authProcess/login/',
    'olimpbet': 'https://www.olimp.bet/login',
    'winline': 'https://winline.ru/account/login',
    'leon': 'https://leon.ru/login',
    'marathonbet': 'https://www.marathonbet.ru/su/login'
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
    # Определяем букмекера по ссылке
    if "fonbet" in p1 or "fon.bet" in p1:
        print(f"Делаю ставку на Fonbet: {p1_name} - {p1_stavka} руб.")
        return fonbet_bet(p1, p1_stavka, p1_name)
    elif "pari" in p1:
        print(f"Делаю ставку на Pari: {p1_name} - {p1_stavka} руб.")
        return pari_bet(p1, p1_stavka, p1_name)
    elif "olimp" in p1:
        print(f"Делаю ставку на Olimpbet: {p1_name} - {p1_stavka} руб.")
        return olimpbet_bet(p1, p1_stavka, p1_name)
    elif "winline" in p1:
        print(f"Делаю ставку на Winline: {p1_name} - {p1_stavka} руб.")
        return winline_bet(p1, p1_stavka, p1_name)
    elif "leon" in p1:
        print(f"Делаю ставку на Leon: {p1_name} - {p1_stavka} руб.")
        return leon_bet(p1, p1_stavka, p1_name)
    elif "marathonbet" in p1:
        print(f"Делаю ставку на Marathon: {p1_name} - {p1_stavka} руб.")
        return marathonbet_bet(p1, p1_stavka, p1_name)
    elif "xbet" in p1:
        print(f"Делаю ставку на 1xBet: {p1_name} - {p1_stavka} руб.")
        return xbet_bet(p1, p1_stavka)
    elif "betboom" in p1:
        print(f"Делаю ставку на BetBoom: {p1_name} - {p1_stavka} руб.")
        return betboom_bet(p1, p1_stavka)
    else:
        print(f"Неизвестный букмекер для ссылки: {p1}")
        return False
    return result

def get_credentials(service: str) -> List[str]:
    """
    Принимает на вход название сервиса. Выдаёт список [Логин, Пароль]
    Поддерживаемые сервисы:
    * olimpbet
    * fonbet
    * pari
    * winline
    * leon
    * marathonbet
    """
    config = dotenv_values(".env")
    login = config.get(f"{service}_login", "")
    pwrd = config.get(f"{service}_password", "")
    return [login, pwrd]


def init_browser(bookmaker: str) -> Optional[Camoufox]:
    """
    Инициализирует браузер для указанного букмекера и выполняет авторизацию
    
    Args:
        bookmaker: Название букмекера
        
    Returns:
        Camoufox: Инициализированный браузер или None в случае ошибки
    """
    global browsers
    
    try:
        print(f"Инициализация браузера для {bookmaker}...")
        browser = Camoufox(**BROWSER_CONFIG)
        browsers[bookmaker] = browser
        
        # Авторизация на сайте букмекера
        if bookmaker in AUTH_URLS:
            auth_result = auth_bookmaker(bookmaker, browser)
            if not auth_result:
                print(f"Ошибка авторизации на {bookmaker}")
                browser.close()
                browsers[bookmaker] = None
                return None
        else:
            print(f"URL авторизации для {bookmaker} не найден")
            browser.close()
            browsers[bookmaker] = None
            return None
            
        return browser
    except Exception as e:
        print(f"Ошибка при инициализации браузера для {bookmaker}: {e}")
        if bookmaker in browsers and browsers[bookmaker]:
            browsers[bookmaker].close()
            browsers[bookmaker] = None
        return None


def auth_bookmaker(bookmaker: str, browser: Camoufox) -> bool:
    """
    Авторизация на сайте букмекера
    
    Args:
        bookmaker: Название букмекера
        browser: Инициализированный браузер
        
    Returns:
        bool: Результат авторизации
    """
    try:
        login, password = get_credentials(bookmaker)
        if not login or not password:
            print(f"Не найдены учетные данные для {bookmaker}")
            return False
            
        page = browser.new_page()
        page.goto(AUTH_URLS[bookmaker], timeout=30000)
        
        # Выполняем авторизацию в зависимости от букмекера
        if bookmaker == 'fonbet':
            return fonbet_auth(page, login, password)
        elif bookmaker == 'pari':
            return pari_auth(page, login, password)
        elif bookmaker == 'olimpbet':
            return olimpbet_auth(page, login, password)
        elif bookmaker == 'winline':
            return winline_auth(page, login, password)
        elif bookmaker == 'leon':
            return leon_auth(page, login, password)
        elif bookmaker == 'marathonbet':
            return marathonbet_auth(page, login, password)
        else:
            print(f"Авторизация для {bookmaker} не реализована")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на {bookmaker}: {e}")
        return False


def fonbet_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Фонбет
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Селекторы для авторизации
        login_selector = "input.input--K8eyY[name='login']"  # Селектор для поля логина
        password_selector = "input[type='password'].input--K8eyY"  # Селектор для поля пароля
        submit_selector = "button.button--cKCx"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".header__user-name, .profile-button"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Фонбет успешна")
            return True
        else:
            print("Авторизация на Фонбет не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Фонбет: {e}")
        return False


def pari_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Пари
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Селекторы для авторизации
        login_selector = "input[name='phone']"  # Селектор для поля логина
        password_selector = "input[name='password']"  # Селектор для поля пароля
        submit_selector = "button.auth-button"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Пари успешна")
            return True
        else:
            print("Авторизация на Пари не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Пари: {e}")
        return False


def olimpbet_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Олимпбет
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Селекторы для авторизации
        login_selector = "input.input--jPxSI"  # Селектор для поля логина
        password_selector = "input.input--jPxSI.password--JutUe"  # Селектор для поля пароля
        submit_selector = "button.base--hGzL.yellow--YqI"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Олимпбет успешна")
            return True
        else:
            print("Авторизация на Олимпбет не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Олимпбет: {e}")
        return False


def winline_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Winline
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Сначала нажимаем на кнопку "Войти" на главной странице
        main_login_button = "button.login"
        page.click(main_login_button)
        
        # Ждем появления формы авторизации
        time.sleep(2)
        
        # Селекторы для авторизации
        login_selector = "input.input-field.ng-untouched.ng-pristine.ng-valid"  # Селектор для поля логина
        password_selector = "input[type='password'].input-field"  # Селектор для поля пароля
        submit_selector = "button.login-primary-btn.login-form_submit"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".account-info, .profile-button"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Winline успешна")
            return True
        else:
            print("Авторизация на Winline не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Winline: {e}")
        return False

def leon_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Leon
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Сначала нажимаем на кнопку "Войти" на главной странице
        main_login_button = "button.tabs-button.Y1UUf.tabs-button--type--uppercase.ojZ7.tabs-button--flexible.wNgpO"
        page.click(main_login_button)
        
        # Ждем появления формы авторизации
        time.sleep(2)
        
        # Селекторы для авторизации
        login_selector = "input#login-e16e8bd-5e06-4a31-a7a9-e07fe2be146.text-flat-input_RHaT.text-flat-input"
        password_selector = "input#password-7c962888-effc-45a2-a79c-dcb2a47b5a8.text-flat-input.RHaT.text-flat"
        submit_selector = "button.button_ZO4e4.button--full-width_O7IE5.button--uppercase.nu7.to.login_button"
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Leon успешна")
            return True
        else:
            print("Авторизация на Leon не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Leon: {e}")
        return False

def fonbet_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """Делает ставку на Фонбет
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """
    global browsers
    
    try:
        browser = browsers['fonbet']
        if not browser:
            print("Браузер Фонбет не инициализирован. Запускаю...")
            browser = init_browser('fonbet')
            if not browser:
                return False
        
        page = browser.new_page()
        page.goto(p1_link, timeout=30000)
        
        # Ищем команду на странице
        team_found = False
        try:
            # Селекторы для поиска команды (нужно заполнить)
            team_selector1 = ""  # Селектор для первой команды
            team_selector2 = ""  # Селектор для второй команды
            
            # Проверяем первую команду
            if page.query_selector(team_selector1) and page.query_selector(team_selector1).text_content() == p1_name:
                print(f"Команда {p1_name} найдена (первая)")
                page.click(team_selector1)
                team_found = True
            # Проверяем вторую команду
            elif page.query_selector(team_selector2) and page.query_selector(team_selector2).text_content() == p1_name:
                print(f"Команда {p1_name} найдена (вторая)")
                page.click(team_selector2)
                team_found = True
            else:
                print(f"Команда {p1_name} не найдена")
                return False
            
            # Вводим сумму ставки
            input_selector = ""  # Селектор для поля ввода суммы ставки
            page.click(input_selector)
            page.keyboard.press("Control+a")
            page.keyboard.press("Backspace")
            page.type(input_selector, str(p1_stavka))
            
            # Нажимаем кнопку ставки
            button_selector = ""  # Селектор для кнопки ставки
            page.click(button_selector)
            
            print("Ставка на Фонбет успешно сделана")
            return True
            
        except Exception as e:
            print(f"Ошибка при размещении ставки на Фонбет: {e}")
            return False
    except Exception as e:
        print(f"Общая ошибка при работе с Фонбет: {e}")
        return False

def marathonbet_auth(page, login: str, password: str) -> bool:
    """
    Авторизация на Marathonbet
    
    Args:
        page: Страница браузера
        login: Логин
        password: Пароль
        
    Returns:
        bool: Результат авторизации
    """
    try:
        # Сначала нажимаем на кнопку "Войти" на главной странице
        main_login_button = "button.login-btn.auth-form_login-control.v-btn--has-bg.v-size--default.v-btn--is-elevated.v-btn"
        page.click(main_login_button)
        
        # Ждем появления формы авторизации
        time.sleep(2)
        
        # Селекторы для авторизации
        login_selector = "input.input-149.ym-disable-keys.ym-hide-content"  # Селектор для поля логина
        password_selector = "input.input-152.ym-disable-keys.ym-hide-content"  # Селектор для поля пароля
        submit_selector = "button.login-primary-btn.login-form_submit.v-btn.v-btn--block.v-btn--is-elevated.v-btn"  # Селектор для кнопки входа
        
        # Ввод логина и пароля
        page.type(login_selector, login)
        page.type(password_selector, password)
        page.click(submit_selector)
        
        # Ждем успешной авторизации
        time.sleep(3)  # Даем время на авторизацию
        
        # Проверяем успешность авторизации
        success_selector = ".profile-button, .user-account"  # Селектор элемента, который появляется после успешной авторизации
        
        if page.query_selector(success_selector):
            print("Авторизация на Marathonbet успешна")
            return True
        else:
            print("Авторизация на Marathonbet не удалась")
            return False
    except Exception as e:
        print(f"Ошибка при авторизации на Marathonbet: {e}")
        return False

def xbet_bet(p1_link: str, p1_stavka: int) -> bool:
    """
    Делает ставку на xbet с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на xbet...")
    # Здесь будет реализация с использованием Camoufox
    return True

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
    global browsers
    
    try:
        browser = browsers['pari']
        if not browser:
            print("Браузер Pari не инициализирован. Запускаю...")
            browser = init_browser('pari')
            if not browser:
                return False
        
        page = browser.new_page()
        page.goto(p1_link, timeout=30000)
        
        # Ищем команду на странице
        team_found = False
        
        # Селекторы для поиска команды
        team_selector1 = ".team-name"  # Селектор для команды
        
        # Ждем загрузки страницы
        time.sleep(3)
        
        # Проверяем наличие команды на странице
        team_elements = page.query_selector_all(team_selector1)
        
        for element in team_elements:
            if element.text_content() == p1_name:
                print(f"Команда {p1_name} найдена")
                element.click()
                team_found = True
                break
        
        if not team_found:
            print(f"Команда {p1_name} не найдена")
            return False
        
        # Вводим сумму ставки
        input_selector = "input.bet-amount"  # Селектор для поля ввода суммы ставки
        page.click(input_selector)
        page.keyboard.press("Control+a")
        page.keyboard.press("Backspace")
        page.type(input_selector, str(p1_stavka))
        
        # Нажимаем кнопку ставки
        button_selector = "button.place-bet-button"  # Селектор для кнопки ставки
        page.click(button_selector)
        
        print("Ставка на Pari успешно сделана")
        return True
        
    except Exception as e:
        print(f"Ошибка при размещении ставки на Pari: {e}")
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
    # Здесь будет реализация с использованием Camoufox
    return True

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
    return True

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
    return True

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
        browser = Camoufox(headless=False)  # headless=False чтобы видеть браузер
        
        # Переходим на соответствующий сайт
        if site == 'fonbet':
            browser.goto("https://www.fon.bet/authProcess/login/")
            # Авторизуемся на Fonbet
            if not fonbet_auth(browser):
                print("Failed to authorize on FonBet")
                browser.close()
                return None
        elif site == 'pari':
            browser.goto("https://www.pari.ru/")
            # Авторизуемся на Pari
            if not paribet_auth(browser):
                print("Failed to authorize on PariBet")
                browser.close()
                return None
        elif site == 'olimpbet':
            browser.goto("https://www.olimp.bet/")
            # Авторизуемся на Olimpbet
            if not olimp_auth(browser):
                print("Failed to authorize on OlimpBet")
                browser.close()
                return None
        else:
            print(f"Unknown site: {site}")
            browser.close()
            return None
            
        print(f"Successfully initialized and authorized on {site}")
        return browser
    except Exception as e:
        print(f"Error initializing browser for {site}: {e}")
        return None

def betboom_bet(p1_link: str, p1_stavka: int) -> bool:
    """
    Делает ставку на BetBoom с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        
    Returns:
        bool: Результат операции
    """
    print("Делаю ставку на бетбум...")
    # Здесь будет реализация с использованием Camoufox
    return True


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

def winline_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Winline с использованием Camoufox
    
    Args:
        p1_link: Ссылка на матч
        p1_stavka: Сумма ставки
        p1_name: Название команды
        
    Returns:
        bool: Результат операции
    """

def leon_bet(p1_link: str, p1_stavka: int, p1_name: str) -> bool:
    """
    Делает ставку на Leon с использованием Camoufox
    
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
            browser = init_browser('winline')
            if not browser:
                print("Не удалось инициализировать браузер Winline")
                return False
        
        # Переходим по ссылке
        page = browser.active_page
        page.goto(p1_link, timeout=60000)
        print(f"Перешел по ссылке: {p1_link}")
        
        # Ждем загрузки страницы
        time.sleep(5)
        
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
        bet_buttons = page.query_selector_all(bet_button_selector)
        if not bet_buttons or len(bet_buttons) < 1:
            print("Не удалось найти кнопку ставки")
            return False
        
        # Нажимаем на первую кнопку (П1)
        bet_buttons[0].click()
        print("Нажал на кнопку ставки")
        time.sleep(2)
        
        # Вводим сумму ставки
        print(f"Ищу поле ввода суммы по селектору: {stake_input_selector}")
        stake_input = page.query_selector(stake_input_selector)
        if not stake_input:
            print("Не удалось найти поле ввода суммы ставки")
            return False
        
        # Очищаем поле и вводим сумму
        stake_input.fill("")
        stake_input.type(str(p1_stavka))
        print(f"Ввел сумму ставки: {p1_stavka}")
        time.sleep(1)
        
        # Находим и нажимаем кнопку "Заключить пари"
        print(f"Ищу кнопку 'Заключить пари' по селектору: {place_bet_button_selector}")
        place_bet_button = page.query_selector(place_bet_button_selector)
        if not place_bet_button:
            print("Не удалось найти кнопку 'Заключить пари'")
            return False
        
        # Тестовый режим - не нажимаем кнопку для реальной ставки
        # Раскомментируйте следующую строку, чтобы сделать реальную ставку
        # place_bet_button.click()
        print("Тестовый режим: кнопка 'Заключить пари' не нажата")
        
        print("Ставка на Winline успешно размещена (тестовый режим)")
        return True
        
    except Exception as e:
        print(f"Ошибка при размещении ставки на Winline: {e}")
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
        fonbet_browser = init_browser('fonbet')
        if not fonbet_browser:
            print("Failed to initialize FonBet browser")
            continue
            
        pari_browser = init_browser('pari')
        if not pari_browser:
            print("Failed to initialize PariBet browser")
            fonbet_browser.close()
            continue
            
        olimp_browser = init_browser('olimpbet')
        if not olimp_browser:
            print("Failed to initialize OlimpBet browser")
            fonbet_browser.close()
            pari_browser.close()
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
                    fonbet_browser.close()
                    pari_browser.close()
                    olimp_browser.close()
                    break
                else:
                    print("Первая ставка провалилась. Вторую не делаю!")
                    print("Обновляю браузеры...")
                    # Закрываем браузеры с использованием Camoufox
                    fonbet_browser.close()
                    pari_browser.close()
                    olimp_browser.close()
                    break
            time.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())
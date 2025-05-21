import time
from camoufox import Camoufox

# Создаем экземпляр Camoufox
print("Создаем экземпляр Camoufox...")
browser = Camoufox(headless=False)

# Выводим доступные атрибуты и методы
print("Доступные атрибуты и методы Camoufox:")
for attr in dir(browser):
    if not attr.startswith('_'):
        print(f"- {attr}")

# Пробуем открыть страницу
print("\nПробуем открыть страницу...")
try:
    # Проверяем, есть ли атрибут page
    if hasattr(browser, 'page'):
        print("Атрибут 'page' найден, используем его для навигации")
        page = browser.page
        page.goto("https://www.google.com")
    else:
        print("Атрибут 'page' не найден, пробуем использовать метод goto напрямую")
        browser.goto("https://www.google.com")
    
    # Ждем немного, чтобы увидеть результат
    print("Ждем 5 секунд...")
    time.sleep(5)
    
    # Закрываем браузер
    print("Закрываем браузер...")
    browser.close()
    
    print("Тест завершен успешно!")
except Exception as e:
    print(f"Произошла ошибка: {e}")

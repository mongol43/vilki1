import time
from camoufox import Camoufox

# Пример использования Camoufox с менеджером контекста
print("Пример использования Camoufox с менеджером контекста")
try:
    with Camoufox(headless=False) as browser:
        print("Браузер успешно запущен")
        
        # Создаем новую страницу
        page = browser.new_page()
        print("Страница успешно создана")
        
        # Переходим на Google
        page.goto("https://www.google.com")
        print("Переход на Google выполнен успешно")
        
        # Ждем немного, чтобы увидеть результат
        time.sleep(3)
        
        # Вводим текст в поисковую строку
        search_selector = "input[name='q']"
        page.type(search_selector, "Camoufox Python library")
        print("Текст введен успешно")
        
        # Нажимаем Enter для поиска
        page.press(search_selector, "Enter")
        print("Поиск выполнен")
        
        # Ждем результатов поиска
        time.sleep(3)
        
        # Получаем заголовок страницы
        title = page.title()
        print(f"Заголовок страницы: {title}")
        
        # Делаем скриншот
        page.screenshot(path="google_search.png")
        print("Скриншот сохранен как google_search.png")
        
        print("Закрытие браузера...")
    
    print("Браузер успешно закрыт")
except Exception as e:
    print(f"Произошла ошибка: {e}")

print("\nТест завершен!")

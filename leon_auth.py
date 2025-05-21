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

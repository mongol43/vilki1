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

import asyncio
import os
from camoufox import AsyncCamoufox
from bet_constants import get_selectors
from bet_selectors_fixed import winline_auth, leon_auth, marathon_auth
from dotenv import load_dotenv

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

async def slow_type(page, selector, text, delay=0.3):
    """
    Функция для медленного ввода текста с задержкой между символами
    """
    await page.click(selector)  # Сначала кликаем на поле ввода
    for char in text:
        await page.keyboard.press(char)
        await asyncio.sleep(delay)  # Задержка между вводом символов

async def place_bet(page, bookmaker, bet_type, bet_amount):
    """
    Размещает ставку на указанном букмекерском сайте
    
    Args:
        page: Объект страницы AsyncCamoufox
        bookmaker (str): Название букмекера ('winline', 'leon', 'marathon')
        bet_type (str): Тип ставки ('П1' или 'П2')
        bet_amount (str): Сумма ставки
        
    Returns:
        bool: True если ставка успешно размещена, False в противном случае
    """
    print(f"Размещение ставки {bet_type} на {bookmaker} с суммой {bet_amount}")
    
    try:
        # Получаем селекторы для указанного букмекера
        selectors = get_selectors(bookmaker)
        if not selectors:
            print(f"Неизвестный букмекер: {bookmaker}")
            return False
        
        # Выбираем кнопку ставки (П1 или П2)
        if bookmaker.lower() == "winline":
            print(f"Поиск кнопок ставок на {bookmaker}...")
            
            # Используем JavaScript для поиска и нажатия на кнопку ставки
            button_index = 0 if bet_type == "П1" else 1
            # Определяем order в Python-коде, а не в JS
            target_order = "1" if bet_type == "П1" else "3"
            
            js_code = f'''
                // Используем target_order из Python кода
                const targetOrder = "{target_order}";
                console.log(`Ищем кнопку с order: ${{targetOrder}} для ставки {bet_type}`);
                
                // Метод 1: Поиск по точному селектору из данных пользователя
                // Первый метод: Наиболее точный селектор
                const exactSelector = `div.odd-btn.ng-star-inserted[style*="order: ${{targetOrder}}"]`;
                console.log(`Поиск по точному селектору: ${{exactSelector}}`);
                
                let buttons = document.querySelectorAll(exactSelector);
                if (buttons.length > 0) {{
                    console.log(`Найдено ${{buttons.length}} кнопок по точному селектору. Кликаем по первой!`);
                    buttons[0].click();
                    return true;
                }}
                
                // Метод 2: Поиск по вложенной структуре из HTML
                const nestedSelector = `div.fast-bets__wrapper div.bet-line div.bet-line__coefs-wrapper div.odd-btn[style*="order: ${{targetOrder}}"]`;
                console.log(`Поиск по вложенному селектору: ${{nestedSelector}}`);
                
                let nestedButtons = document.querySelectorAll(nestedSelector);
                if (nestedButtons.length > 0) {{
                    console.log(`Найдено ${{nestedButtons.length}} кнопок по вложенному селектору. Кликаем по первой!`);
                    nestedButtons[0].click();
                    return true;
                }}
                
                // Метод 3: Поиск по точному XPath из данных пользователя
                try {{
                    // Заменяем индекс в XPath в зависимости от типа ставки
                    // Для упрощения сначала ищем div.odd-btn с правильным order
                    console.log(`Поиск по XPath...`);
                    const xpathQuery = `//div[contains(@class, 'odd-btn') and contains(@style, 'order: ${{targetOrder}}')]`;
                    const xpathResult = document.evaluate(xpathQuery, document, null, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
                    
                    if (xpathResult.snapshotLength > 0) {{
                        console.log(`Найдено ${{xpathResult.snapshotLength}} кнопок по XPath. Кликаем по первой!`);
                        xpathResult.snapshotItem(0).click();
                        return true;
                    }}
                }} catch (e) {{
                    console.log(`Ошибка при поиске по XPath: ${{e.message}}`);
                }}
                
                // Метод 4: Более общий поиск по атрибуту style, содержащему order: 1 или order: 3
                console.log(`Переходим к общему поиску по атрибуту style...`);
                let buttonsByOrder = [];
                let allPossibleButtons = document.querySelectorAll('div.odd-btn, div[class*="odd"], div[class*="bet"], div[class*="coef"]');
                
                for (let i = 0; i < allPossibleButtons.length; i++) {{
                    let btn = allPossibleButtons[i];
                    // Проверяем свойство style 
                    let style = btn.getAttribute('style');
                    if (style && style.includes(`order: ${{targetOrder}}`)) {{
                        buttonsByOrder.push(btn);
                        console.log(`Найдена кнопка с order: ${{targetOrder}} в общем поиске`);
                    }}
                }}
                
                // Если нашли кнопки с нужным order, кликаем по первой
                if (buttonsByOrder.length > 0) {{
                    buttonsByOrder[0].click();
                    console.log(`Клик по кнопке с order: ${{targetOrder}} выполнен!`);
                    return true;
                }}
                
                // Метод 2: Если не нашли по order, пробуем поиск по computed style с getComputedStyle
                console.log("Поиск по computed style...");
                for (let i = 0; i < allPossibleButtons.length; i++) {{
                    let btn = allPossibleButtons[i];
                    let computedStyle = window.getComputedStyle(btn);
                    if (computedStyle.order === targetOrder || computedStyle.getPropertyValue('order') === targetOrder) {{
                        btn.click();
                        console.log(`Клик по кнопке с computed style order: ${{targetOrder}} выполнен!`);
                        return true;
                    }}
                }}
                
                // Метод 3: Резервный метод - ищем по тексту и позиции
                console.log("Резервный поиск по тексту и индексу...");
                let p1p2Btns = [];
                let allEls = document.querySelectorAll('div, button, a, span');
                
                for (let i = 0; i < allEls.length; i++) {{
                    let el = allEls[i];
                    let text = el.textContent.trim();
                    // Используем bet_type из Python
                    if (("{bet_type}" === "П1" && (text === "П1" || text === "1" || text.includes("W1"))) ||
                        ("{bet_type}" === "П2" && (text === "П2" || text === "2" || text.includes("W2")))) {{
                        // Дополнительно проверяем, что элемент видимый и кликабельный
                        let rect = el.getBoundingClientRect();
                        if (rect.width > 0 && rect.height > 0) {{
                            p1p2Btns.push(el);
                        }}
                    }}
                }}
                
                if (p1p2Btns.length > 0) {{
                    p1p2Btns[0].click();
                    console.log("Клик по кнопке, найденной по тексту");
                    return true;
                }}
                
                console.log("Не удалось найти кнопку для ставки {bet_type} ни одним из методов");
                return false;
            '''
            
            clicked = await page.evaluate(js_code)
            if not clicked:
                print(f"Не удалось найти и нажать на кнопку {bet_type} на {bookmaker}")
                return False
                
            print(f"Выбрана ставка {bet_type} на {bookmaker}")
            await asyncio.sleep(3)  # Ждем появления купона
            
            # Ввод суммы ставки
            js_input_code = f'''
                // Поиск поля ввода суммы ставки
                var inputs = document.querySelectorAll('input');
                var betInput = null;
                
                // Перебираем все поля ввода
                for (var i = 0; i < inputs.length; i++) {{
                    var input = inputs[i];
                    if (input.classList.contains('ww-coupon__input') || 
                        (input.placeholder && input.placeholder.includes('Сумма'))) {{
                        betInput = input;
                        break;
                    }}
                }}
                
                // Если нашли поле ввода, заполняем его
                if (betInput) {{
                    betInput.value = "{bet_amount}";
                    betInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    return true;
                }}
                return false;
            '''
            
            input_filled = await page.evaluate(js_input_code)
            if not input_filled:
                print(f"Не удалось ввести сумму ставки на {bookmaker}")
                return False
                
            print(f"Введена сумма ставки: {bet_amount}")
            await asyncio.sleep(2)  # Ждем обработки ввода
            
            # Нажатие на кнопку "Сделать ставку"
            js_bet_code = '''
                // Поиск кнопки "Сделать ставку"
                var buttons = document.querySelectorAll('button');
                var betButton = null;
                
                // Перебираем все кнопки
                for (var i = 0; i < buttons.length; i++) {
                    var btn = buttons[i];
                    if (btn.classList.contains('ww-coupon__button') || 
                        btn.textContent.includes('Сделать ставку') ||
                        btn.textContent.includes('Поставить')) {
                        betButton = btn;
                        break;
                    }
                }
                
                // Если нашли кнопку, нажимаем на нее
                if (betButton) {
                    betButton.click();
                    return true;
                }
                return false;
            '''
            
            bet_button_clicked = await page.evaluate(js_bet_code)
            if not bet_button_clicked:
                print(f"Не найдена кнопка 'Сделать ставку' на {bookmaker}")
                return False
                
            print(f"Нажата кнопка 'Сделать ставку' на {bookmaker}")
            print(f"Ставка {bet_type} на сумму {bet_amount} успешно размещена на {bookmaker}")
            return True
                
        elif bookmaker.lower() == "leon" or bookmaker.lower() == "marathon":
            print(f"Обработка ставки для {bookmaker.capitalize()}...")
            # 1. Click Bet Type Button (П1/П2)
            button_index = 0 if bet_type == "П1" else 1
            js_click_bet_button_code = f'''
                const primarySelector = "{selectors.get("bet_buttons")}";
                let buttons = document.querySelectorAll(primarySelector);
                let clicked_successfully = false;

                // Heuristic to check if primarySelector returned a container
                if (buttons.length === 1 && buttons[0].children.length > 0 && !buttons[0].matches('button, a, input[type="button"]')) {{
                    console.log(`{bookmaker.capitalize()}: Primary selector likely a container. Searching for odds within '${{primarySelector}}'.`);
                    let oddsButtons = Array.from(buttons[0].querySelectorAll('div[class*="coeff"], button[class*="coeff"], a[class*="coeff"], div[class*="odd"], button[class*="odd"], a[class*="odd"], span[class*="price"], div[data-test-el="sportline-runner"]'));
                    let targetButtonsText = [];
                    let targetButtonsIndex = [];

                    if (oddsButtons.some(b => b.textContent.match(/П1|П2|W1|W2|ПОБЕДА 1|ПОБЕДА 2/i))) {{
                        targetButtonsText = oddsButtons.filter(b => {{
                            const text = b.textContent.trim().toUpperCase();
                            return ({button_index} === 0 && (text.includes('П1') || text.includes('W1') || text.includes('ПОБЕДА 1'))) ||
                                   ({button_index} === 1 && (text.includes('П2') || text.includes('W2') || text.includes('ПОБЕДА 2')));
                        }});
                        if (targetButtonsText.length > 0) {{
                            targetButtonsText[0].click();
                            clicked_successfully = true;
                            console.log(`{bookmaker.capitalize()}: Clicked {bet_type} by text within container.`);
                        }}
                    }} 
                    if (!clicked_successfully && oddsButtons.length > {button_index}) {{ // Fallback to index within container
                        oddsButtons[{button_index}].click();
                        clicked_successfully = true;
                        console.log(`{bookmaker.capitalize()}: Clicked {bet_type} by index within container.`);
                    }}
                }} else if (buttons.length > {button_index}) {{
                    buttons[{button_index}].click();
                    clicked_successfully = true;
                    console.log(`{bookmaker.capitalize()}: Clicked {bet_type} by index using primary selector.`);
                }}

                if (!clicked_successfully) {{
                    console.warn(`{bookmaker.capitalize()}: Primary selector '${{primarySelector}}' failed for {bet_type}, attempting fallback text search.`);
                    const allPotentialOdds = document.querySelectorAll('div[class*="coeff"], button[class*="coeff"], a[class*="coeff"], div[class*="odd"], button[class*="odd"], a[class*="odd"], span[class*="price"], div[data-test-el="sportline-runner"]');
                    let p1p2Btns = [];
                    for (let i = 0; i < allPotentialOdds.length; i++) {{
                        let btn = allPotentialOdds[i];
                        let text = btn.textContent.trim().toUpperCase();
                        if (({button_index} === 0 && (text === 'П1' || text === '1' || text === 'W1' || text.match(/ПОБЕДА 1\\b/))) ||
                            ({button_index} === 1 && (text === 'П2' || text === '2' || text === 'W2' || text.match(/ПОБЕДА 2\\b/)))) {{
                            p1p2Btns.push(btn);
                        }}
                    }}
                    if (p1p2Btns.length > 0) {{
                        p1p2Btns[0].click(); // Might need to be more specific if multiple elements match
                        clicked_successfully = true;
                        console.log(`{bookmaker.capitalize()}: Clicked {bet_type} by fallback text search.`);
                    }}
                }}
                return clicked_successfully;
            '''
            clicked = await page.evaluate(js_click_bet_button_code)
            if not clicked:
                print(f"Не удалось найти и нажать на кнопку {bet_type} на {bookmaker.capitalize()}")
                return False
            print(f"Выбрана ставка {bet_type} на {bookmaker.capitalize()}")
            await asyncio.sleep(3)  # Wait for coupon to appear/update

            # 2. Input Stake Amount
            js_input_stake_code = f'''
                const inputField = document.querySelector("{selectors.get('stake_input')}");
                if (inputField) {{
                    inputField.value = "{bet_amount}";
                    inputField.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    return true;
                }}
                console.error(`{bookmaker.capitalize()}: Stake input field not found with selector "{selectors.get('stake_input')}".`);
                return false;
            '''
            input_filled = await page.evaluate(js_input_stake_code)
            if not input_filled:
                print(f"Не удалось ввести сумму ставки {bet_amount} на {bookmaker.capitalize()}")
                return False
            print(f"Введена сумма ставки: {bet_amount} на {bookmaker.capitalize()}")
            await asyncio.sleep(2)  # Wait for input processing

            # 3. Click Place Bet Button
            js_confirm_bet_code = f'''
                const confirmButton = document.querySelector("{selectors.get('place_bet_button')}");
                if (confirmButton) {{
                    confirmButton.click();
                    return true;
                }}
                console.warn(`{bookmaker.capitalize()}: Primary confirm button not found with selector "{selectors.get('place_bet_button')}". Attempting fallback text search.`);
                const commonTexts = ['ПОДТВЕРДИТЬ', 'СДЕЛАТЬ СТАВКУ', 'ЗАКЛЮЧИТЬ ПАРИ', 'PLACE BET', 'CONFIRM', 'РАЗМЕСТИТЬ СТАВКУ'];
                const allButtons = document.querySelectorAll('button, div[role="button"], a[role="button"], input[type="submit"], input[type="button"]');
                for (let i = 0; i < allButtons.length; i++) {{
                    const btnText = (allButtons[i].textContent || allButtons[i].value || '').trim().toUpperCase();
                    if (commonTexts.some(text => btnText.includes(text))) {{
                        allButtons[i].click();
                        console.log(`{bookmaker.capitalize()}: Clicked confirm button by fallback text: '${{btnText}}'.`);
                        return true;
                    }}
                }}
                console.error(`{bookmaker.capitalize()}: Confirm button not found by primary selector or fallback text.`);
                return false;
            '''
            bet_button_clicked = await page.evaluate(js_confirm_bet_code)
            if not bet_button_clicked:
                print(f"Не найдена кнопка 'Сделать ставку' на {bookmaker.capitalize()}")
                return False

            print(f"Нажата кнопка 'Сделать ставку' на {bookmaker.capitalize()}")
            print(f"Ставка {bet_type} на сумму {bet_amount} успешно размещена на {bookmaker.capitalize()}")
            return True
        
        return False
    except Exception as e:
        print(f"Ошибка при размещении ставки на {bookmaker}: {e}")
        return False

async def auto_bet_winline(bet_type, stake_amount):
    """
    Автоматически размещает ставку на Winline
    
    Args:
        bet_type (str): Тип ставки ('П1' или 'П2')
        stake_amount (str): Сумма ставки
        
    Returns:
        bool: True если ставка успешно размещена, False в противном случае
    """
    print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Winline...")
    async with AsyncCamoufox(headless=False, humanize=8) as browser:
        page = await browser.new_page()
        
        # Открываем сайт Winline
        await page.goto("https://winline.ru/", timeout=60000)
        print("Сайт Winline открыт")
        
        # Авторизуемся - используем проверенный метод из bet_selectors_fixed.py
        try:
            print("Начинаем авторизацию на Winline...")
            
            # Даем странице полностью загрузиться
            await asyncio.sleep(3)
            
            # Вызываем функцию авторизации из bet_selectors_fixed.py
            success = await winline_auth(page)
            
            if success:
                print("Авторизация на Winline успешно выполнена")
                # Дополнительное ожидание после успешной авторизации
                await asyncio.sleep(2)
            else:
                print("Не удалось авторизоваться на Winline")
                return False
        except Exception as e:
            print(f"Ошибка при авторизации на Winline: {e}")
            return False
        
        # Переходим на страницу конкретного матча
        try:
            await page.goto("https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13517852", timeout=60000)
            print("Перешли на страницу конкретного матча Winline")
        except Exception as e:
            print(f"Ошибка при переходе на страницу матча Winline: {e}")
            return False
        
        # Размещаем ставку
        result = await place_bet(page, "winline", bet_type, stake_amount)
        
        # Ждем, чтобы пользователь мог увидеть результат
        await asyncio.sleep(10)
        
        return result

async def auto_bet_leon(bet_type, stake_amount):
    """
    Автоматически размещает ставку на Leon
    
    Args:
        bet_type (str): Тип ставки ('П1' или 'П2')
        stake_amount (str): Сумма ставки
        
    Returns:
        bool: True если ставка успешно размещена, False в противном случае
    """
    print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Leon...")
    # Используем переменную browser за пределами контекстного менеджера, чтобы он не закрывался автоматически
    browser = AsyncCamoufox(headless=False, humanize=8)
    try:
        await browser.start()
        page = await browser.new_page()
        
        # Открываем сайт Leon
        await page.goto("https://leon.ru/", timeout=60000)
        print("Сайт Leon открыт")
        
        # Авторизуемся
        try:
            success_leon = await leon_auth(page)
            if success_leon:
                print("Авторизация на Leon выполнена")
                await asyncio.sleep(2) # Consistent delay
            else:
                print("Не удалось авторизоваться на Leon")
                return False
        except Exception as e:
            print(f"Ошибка при авторизации на Leon: {e}")
            return False
        
        # Переходим на страницу конкретного матча
        try:
            await page.goto("https://leon.ru/bets/esports/cs2/iem-dallas/1970324846703817-g2-esports-lynn-vision", timeout=60000)
            print("Перешли на страницу конкретного матча Leon")
        except Exception as e:
            print(f"Ошибка при переходе на страницу матча Leon: {e}")
            return False
        
        # Размещаем ставку
        result = await place_bet(page, "leon", bet_type, stake_amount)
        
        print("\n\n" + "=" * 50)
        print("Операция завершена. Браузер останется открытым до нажатия Enter.")
        print("Нажмите Enter для закрытия браузера и завершения программы...")
        print("=" * 50 + "\n")
        
        # Не закрываем браузер автоматически
        # Ждём бесконечно (до завершения программы)
        await asyncio.sleep(100000000)  # Очень долгое ожидание
        
        return result
    except Exception as e:
        print(f"Ошибка при выполнении операции: {e}")
        return False

async def auto_bet_marathon(bet_type, stake_amount):
    """
    Автоматически размещает ставку на Marathon
    
    Args:
        bet_type (str): Тип ставки ('П1' или 'П2')
        stake_amount (str): Сумма ставки
        
    Returns:
        bool: True если ставка успешно размещена, False в противном случае
    """
    print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Marathon...")
    # Используем переменную browser за пределами контекстного менеджера, чтобы он не закрывался автоматически
    browser = AsyncCamoufox(headless=False, humanize=8)
    try:
        await browser.start()
        page = await browser.new_page()
        
        # Открываем сайт Marathon
        await page.goto("https://www.marathonbet.ru/su/", timeout=60000)
        print("Сайт Marathon открыт")
        
        # Авторизуемся
        try:
            success_marathon = await marathon_auth(page)
            if success_marathon:
                print("Авторизация на Marathon выполнена")
                await asyncio.sleep(2) # Consistent delay
            else:
                print("Не удалось авторизоваться на Marathon")
                return False
        except Exception as e:
            print(f"Ошибка при авторизации на Marathon: {e}")
            return False
        
        # Переходим на страницу конкретного матча
        try:
            await page.goto("https://www.marathonbet.ru/su/esports/live/22733611", timeout=60000)
            print("Перешли на страницу конкретного матча Marathon")
        except Exception as e:
            print(f"Ошибка при переходе на страницу матча Marathon: {e}")
            return False
        
        # Размещаем ставку
        result = await place_bet(page, "marathon", bet_type, stake_amount)
        
        print("\n\n" + "=" * 50)
        print("Операция завершена. Браузер останется открытым до нажатия Enter.")
        print("Нажмите Enter для закрытия браузера и завершения программы...")
        print("=" * 50 + "\n")
        
        # Не закрываем браузер автоматически
        # Ждём бесконечно (до завершения программы)
        await asyncio.sleep(100000000)  # Очень долгое ожидание
        
        return result
    except Exception as e:
        print(f"Ошибка при выполнении операции: {e}")
        return False

async def main():
    print("Автоматизация ставок на букмекерских сайтах")
    print("1. Ставка на Winline (https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13517852)")
    print("2. Ставка на Leon (https://leon.ru/bets/esports/cs2/iem-dallas/1970324846703817-g2-esports-lynn-vision)")
    print("3. Ставка на Marathon (https://www.marathonbet.ru/su/esports/live/22733611)")
    print("4. Автоматические ставки на все букмекеры")
    
    choice = input("Выберите букмекера (1-4): ")
    bet_type = input("Выберите тип ставки (П1 или П2): ")
    stake_amount = input("Введите сумму ставки: ") if choice != "4" else "50"
    
    try:
        if choice == "1":
            result = await auto_bet_winline(bet_type, stake_amount)
            if result:
                print("Ставка на Winline успешно размещена")
            else:
                print("Не удалось разместить ставку на Winline")
        elif choice == "2":
            result = await auto_bet_leon(bet_type, stake_amount)
            if result:
                print("Ставка на Leon успешно размещена")
            else:
                print("Не удалось разместить ставку на Leon")
        elif choice == "3":
            result = await auto_bet_marathon(bet_type, stake_amount)
            if result:
                print("Ставка на Marathon успешно размещена")
            else:
                print("Не удалось разместить ставку на Marathon")
        elif choice == "4":
            # Для опции 4 используем старое поведение, так как иначе браузеры будут накладываться
            print("ВНИМАНИЕ: При выборе всех букмекеров браузеры будут закрываться автоматически")
            print("Если хотите оставить браузер открытым, выберите конкретного букмекера (1-3)")
            
            # Запуск всех букмекеров по очереди с оригинальными функциями
            # Здесь мы не используем модифицированные функции, так как нам нужно, чтобы браузеры закрывались
            # между запусками букмекеров
            async def original_auto_bet_winline(bet_type, stake_amount):
                print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Winline...")
                async with AsyncCamoufox(headless=False, humanize=8) as browser:
                    page = await browser.new_page()
                    await page.goto("https://winline.ru/", timeout=60000)
                    print("Сайт Winline открыт")
                    try:
                        success = await winline_auth(page)
                        if success:
                            print("Авторизация на Winline успешно выполнена")
                            await asyncio.sleep(2)
                        else:
                            print("Не удалось авторизоваться на Winline")
                            return False
                    except Exception as e:
                        print(f"Ошибка при авторизации на Winline: {e}")
                        return False
                    try:
                        await page.goto("https://winline.ru/stavki/sport/kibersport/counter-strike/iem_dallas/13517852", timeout=60000)
                        print("Перешли на страницу конкретного матча Winline")
                    except Exception as e:
                        print(f"Ошибка при переходе на страницу матча Winline: {e}")
                        return False
                    result = await place_bet(page, "winline", bet_type, stake_amount)
                    await asyncio.sleep(5)
                    return result
                
            async def original_auto_bet_leon(bet_type, stake_amount):
                print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Leon...")
                async with AsyncCamoufox(headless=False, humanize=8) as browser:
                    page = await browser.new_page()
                    await page.goto("https://leon.ru/", timeout=60000)
                    print("Сайт Leon открыт")
                    try:
                        success_leon = await leon_auth(page)
                        if success_leon:
                            print("Авторизация на Leon выполнена")
                            await asyncio.sleep(2)
                        else:
                            print("Не удалось авторизоваться на Leon")
                            return False
                    except Exception as e:
                        print(f"Ошибка при авторизации на Leon: {e}")
                        return False
                    try:
                        await page.goto("https://leon.ru/bets/esports/cs2/iem-dallas/1970324846703817-g2-esports-lynn-vision", timeout=60000)
                        print("Перешли на страницу конкретного матча Leon")
                    except Exception as e:
                        print(f"Ошибка при переходе на страницу матча Leon: {e}")
                        return False
                    result = await place_bet(page, "leon", bet_type, stake_amount)
                    await asyncio.sleep(5)
                    return result
                
            async def original_auto_bet_marathon(bet_type, stake_amount):
                print(f"Начинаем автоматическое размещение ставки {bet_type} на сумму {stake_amount} на Marathon...")
                async with AsyncCamoufox(headless=False, humanize=8) as browser:
                    page = await browser.new_page()
                    await page.goto("https://www.marathonbet.ru/", timeout=60000)
                    print("Сайт Marathon открыт")
                    try:
                        success_marathon = await marathon_auth(page)
                        if success_marathon:
                            print("Авторизация на Marathon выполнена")
                            await asyncio.sleep(2)
                        else:
                            print("Не удалось авторизоваться на Marathon")
                            return False
                    except Exception as e:
                        print(f"Ошибка при авторизации на Marathon: {e}")
                        return False
                    try:
                        await page.goto("https://www.marathonbet.ru/su/esports/live/22733611", timeout=60000)
                        print("Перешли на страницу конкретного матча Marathon")
                    except Exception as e:
                        print(f"Ошибка при переходе на страницу матча Marathon: {e}")
                        return False
                    result = await place_bet(page, "marathon", bet_type, stake_amount)
                    await asyncio.sleep(5)
                    return result
            
            # Запуск всех букмекеров по очереди с оригинальными функциями
            results = []
            results.append(await original_auto_bet_winline(bet_type, stake_amount))
            results.append(await original_auto_bet_leon(bet_type, stake_amount))
            results.append(await original_auto_bet_marathon(bet_type, stake_amount))
            
            if all(results):
                print("Ставки на всех букмекерах успешно размещены")
            else:
                print("Не удалось разместить ставки на всех букмекерах")
                for i, r in enumerate(results):
                    bk_name = ["Winline", "Leon", "Marathon"][i]
                    status = "успешно" if r else "не удалось"
                    print(f"Ставка на {bk_name}: {status}")
        else:
            print("Некорректный выбор")
    except KeyboardInterrupt:
        print("\nПрограмма была прервана пользователем.")
    except Exception as e:
        print(f"\nПроизошла ошибка: {e}")
    
    # Ждём ввода Enter для подтверждения завершения программы
    if choice != "4":
        input("\nНажмите Enter для завершения программы (браузер останется открытым)...")


if __name__ == "__main__":
    print("Запуск скрипта bet_automation.py...")
    try:
        print("Начало выполнения основного кода...")
        # Убедимся, что вывод не буферизуется
        import sys
        sys.stdout.flush()
        
        # Запускаем основную функцию
        asyncio.run(main())
        
    except KeyboardInterrupt:
        print("\nПрограмма была прервана пользователем.")
    except Exception as e:
        print(f"\nПроизошла ошибка: {e}")
        import traceback
        traceback.print_exc()  # Печатаем полный стек вызовов для отладки
    
    print("\nПрограмма завершена.")
    sys.stdout.flush()  # Убедимся, что все данные были выведены

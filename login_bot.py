# ============================================================

#  KIA FINANCE - END-TO-END FLOW (FAST VEHICLE SEARCH + FIXED OCCUPATION)

# ============================================================



import os

import sys

import time

import traceback

import datetime as dt



from selenium import webdriver

from selenium.webdriver.common.by import By

from selenium.webdriver.chrome.service import Service as ChromeService

from selenium.webdriver.chrome.options import Options as ChromeOptions

from selenium.webdriver.support.ui import WebDriverWait

from selenium.webdriver.support import expected_conditions as EC

from selenium.webdriver.common.action_chains import ActionChains

from selenium.common.exceptions import (

    TimeoutException,

    StaleElementReferenceException,

    ElementClickInterceptedException,

)

from selenium.webdriver.common.keys import Keys



# =========================

# CONFIG

# =========================

LOGIN_URL = "https://fiona.kiafinance.eu"

USERNAME  = "fab.calcagno@gmail.com"

PASSWORD  = "SantanderPlatz1!"



TIMEOUT    = 30

OUTPUT_DIR = "./output"

LOG_LEVEL  = "DEBUG"



FAHRZEUGTYP       = "Neuwagen"

DOWNPAYMENT_VALUE = "283"

GEBURTSDATUM      = "01.01.1986"

BERUFSGRUPPE      = "Angestellter"



# FAST vehicle search (wie Screenshot):

# 1) Neuwagen

# 2) Kategorie: Hersteller Modellcode

# 3) Modellcode eingeben

SEARCH_CATEGORY = "Hersteller Modellcode"

MODELLCODE      = "ASW5YDZ7ZHH50404"


# Kundendaten
ANREDE = "Herr"
VORNAME = "Max"
NACHNAME = "Mustermann"



# ============================================================
# DUMMY-KUNDENDATEN (bitte anpassen)
# ============================================================

# Persönliche Kundendaten
APPL_BIRTH_NAME = "Mustermann"
APPL_PLACE_OF_BIRTH = "Berlin"
APPL_NATIONALITY = "deutsch"          # Dropdown: id="nationality" :contentReference[oaicite:5]{index=5}

# Adresse
APPL_STREET = "Musterstraße 12"
APPL_ZIP = "10115"
APPL_CITY = "Berlin"                 # id="customerCity" :contentReference[oaicite:6]{index=6}

# Kontaktdaten
APPL_PHONE = "0301234567"            # id="landlineNumber" :contentReference[oaicite:7]{index=7}
APPL_EMAIL = "max.mustermann@example.com"  # id="email" :contentReference[oaicite:8]{index=8}

# Einkommensverhältnisse
APPL_NET_INCOME = "3200"             # id="netIncome" :contentReference[oaicite:9]{index=9}
APPL_RESIDENCE_TYPE = "Miete"        # Dropdown: id="residenceType" :contentReference[oaicite:10]{index=10}
APPL_ACCOMMODATION_COST = "950"      # id="accommodationCost" (im Dump vorhanden) :contentReference[oaicite:11]{index=11}

#Kontaktdaten
IBAN = "DE89 3704 0044 0532 0130 00"


# Legitimierung
APPL_LEGITIMATION_TYPE = "Personalausweis"  # Dropdown: id="legitimationType" :contentReference[oaicite:12]{index=12}
APPL_AUTHORITY = "MG"
APPL_ID_NUMBER = "L01X00ABC1"               # id="identityCardNumber" :contentReference[oaicite:13]{index=13}
APPL_ISSUED_DATE = "01.02.2022"             # id="issuedDate" :contentReference[oaicite:14]{index=14}
APPL_ISSUED_UNTIL = "01.02.2032"            # id="issuedDateUntil" :contentReference[oaicite:15]{index=15}

# Adresse
APPL_COUNTRY = "Deutschland"

# Wohnart: immer erster Eintrag (True = 1. Option)
APPL_RESIDENCE_TYPE_FIRST = True

# Wohnhaft seit: dynamisch berechnet (aktueller Monat, Jahr -5)

def calc_residing_since_years_back(years_back=5):
    now = dt.datetime.now()
    return f"{now.month:02d}.{now.year - years_back}"

APPL_RESIDING_SINCE = calc_residing_since_years_back(5)   # Format MM.JJJJ


# Familienstand / Kinder
APPL_MARITAL_STATUS = "ledig"   # Optionen: geschieden/getrennt/ledig/verheiratet/verwitwet
APPL_CHILDREN_COUNT = "0"       # Dropdown 0..99 :contentReference[oaicite:3]{index=3}

# Arbeitsverhältnis
EMP_OCCUPATION = "Angestellter"          # Dropdown id="occupation" :contentReference[oaicite:4]{index=4}
EMP_EMPLOYER_NAME = "Muster GmbH"
EMP_EMPLOYED_SINCE = calc_residing_since_years_back(5)    # reuse: MM.JJJJ
EMP_EMPLOYED_UNTIL = ""                  # optional: leer lassen
EMP_COUNTRY = "Deutschland"              # Dropdown id="employerCountry" :contentReference[oaicite:5]{index=5}
EMP_STREET = "Industriestr. 1"
EMP_ZIP = "10115"
EMP_CITY = "Berlin"




# =========================

# LOGGING

# =========================

_step_start = {}



def log(level, msg):

    levels = {"DEBUG": 10, "INFO": 20, "WARN": 30, "ERROR": 40}

    if levels[level] >= levels.get(LOG_LEVEL, 20):

        ts = dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]

        print(f"[{ts}] [{level}] {msg}")



def log_step_start(label):

    _step_start[label] = time.time()

    log("INFO", f">>> START: {label}")



def log_step_end(label):

    elapsed = round(time.time() - _step_start.get(label, time.time()), 2)

    log("INFO", f"<<< END:   {label} ({elapsed}s)")



def ensure_out_dir():

    os.makedirs(OUTPUT_DIR, exist_ok=True)



def screenshot(driver, name):

    ensure_out_dir()

    path = os.path.join(OUTPUT_DIR, name)

    try:

        driver.save_screenshot(path)

        log("INFO", f"SCREENSHOT: {os.path.abspath(path)}")

    except Exception as e:

        log("WARN", f"Screenshot fehlgeschlagen: {e}")



def dump_state(driver, label):

    try:

        log("DEBUG", f"{label} | url={driver.current_url}")

        log("DEBUG", f"{label} | title={driver.title}")

    except Exception as e:

        log("WARN", f"{label} | dump_state failed: {e}")





# =========================

# DRIVER

# =========================

def get_driver():
    opts = ChromeOptions()

    # ✅ Chrome offen lassen, auch wenn Python beendet wird
    opts.add_experimental_option("detach", True)

    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")

    drv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chromedriver.exe")
    if not os.path.exists(drv):
        raise FileNotFoundError(f"chromedriver.exe fehlt: {drv}")

    return webdriver.Chrome(service=ChromeService(drv), options=opts)

    # opts = ChromeOptions()

    # opts.add_argument("--start-maximized")

    # opts.add_argument("--disable-notifications")

    # opts.add_argument("--no-sandbox")

    # opts.add_argument("--disable-dev-shm-usage")

    # drv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chromedriver.exe")

    # if not os.path.exists(drv):

        # raise FileNotFoundError(f"chromedriver.exe fehlt: {drv}")

    # return webdriver.Chrome(service=ChromeService(drv), options=opts)





# =========================

# HELPERS

# =========================

def wait_save_customer_enabled(driver, timeout=90):
    xp_label = "//*[contains(@class,'action-button-label') and normalize-space()='Kundendaten speichern']"

    def is_visible(el):
        try:
            return el.is_displayed()
        except Exception:
            return False

    def ready(d):
        try:
            lab = d.find_element(By.XPATH, xp_label)
            if not is_visible(lab):
                return False

            wrapper = lab.find_element(By.XPATH, "./ancestor::div[contains(@class,'action-button-wrapper')][1]")
            if not is_visible(wrapper):
                return False

            spinner = wrapper.find_elements(By.CSS_SELECTOR, "div.lottie.spinner")
            arrow   = wrapper.find_elements(By.CSS_SELECTOR, "div.lottie.arrow-lottie")

            spinner_visible = any(is_visible(s) for s in spinner)
            arrow_visible   = any(is_visible(a) for a in arrow)

            # Enabled-Heuristik:
            # - Spinner weg
            # - Arrow da (oder zumindest kein disabled Marker)
            if spinner_visible:
                return False

            cls = (wrapper.get_attribute("class") or "").lower()
            aria = (wrapper.get_attribute("aria-disabled") or "").lower()
            if "disabled" in cls or aria == "true":
                return False

            # Wenn arrow vorhanden ist, verlangen wir sichtbar -> sehr zuverlässig
            if arrow:
                return wrapper if arrow_visible else False

            # Falls es kein arrow gibt: reicht spinner weg + nicht disabled
            return wrapper
        except Exception:
            return False

    return w(driver, timeout).until(ready)


def force_form_commit(driver):
    """
    Erzwingt Commit/Validation:
    - blur auf activeElement
    - TAB/ESC als Fallback
    - click in freie Fläche (body), wie du es manuell machst
    """
    try:
        driver.execute_script("""
            const el = document.activeElement;
            if (el) {
                try { el.blur(); } catch(e) {}
                el.dispatchEvent(new Event('change', {bubbles:true}));
                el.dispatchEvent(new FocusEvent('blur', {bubbles:true}));
            }
        """)
    except Exception:
        pass

    # Tastatur-Fallback
    try:
        driver.switch_to.active_element.send_keys(Keys.TAB)
        driver.switch_to.active_element.send_keys(Keys.ESCAPE)
    except Exception:
        pass

    # Maus-Fallback: Klick in "leere" Fläche (body oben links)
    try:
        ActionChains(driver).move_by_offset(5, 5).click().perform()
    except Exception:
        try:
            driver.execute_script("document.body.click();")
        except Exception:
            pass

    time.sleep(0.2)



def wait_back_to_antragsdaten(driver, timeout=60):
    """
    Wartet bis nach dem Speichern wieder die vorige Seite/Step 2 aktiv ist:
    <div class="step clickable active"> ... <div class="step-name step-1">Antragsdaten</div>
    """
    xp = ("//div[contains(@class,'step') and contains(@class,'clickable') and contains(@class,'active')]"
          "[.//div[contains(@class,'step-name') and normalize-space()='Antragsdaten']]")
    w(driver, timeout).until(EC.presence_of_element_located((By.XPATH, xp)))
    # zusätzlich sichtbar werden lassen
    w(driver, timeout).until(EC.visibility_of_element_located((By.XPATH, xp)))


def wait_save_customer_enabled(driver, timeout=60):
    """
    Wartet bis 'Kundendaten speichern' aktiv ist:
    - action-button-wrapper mit Label vorhanden
    - Spinner (div.lottie.spinner) ist NICHT sichtbar
    - optional: disabled/aria-disabled/class disabled am Wrapper/Parent nicht gesetzt
    Gibt das klickbare Element (Wrapper oder Parent) zurück.
    """
    xp_label = "//*[contains(@class,'action-button-label') and normalize-space()='Kundendaten speichern']"

    def ready(d):
        try:
            lab = d.find_element(By.XPATH, xp_label)
            if not lab.is_displayed():
                return False

            wrapper = lab.find_element(By.XPATH, "./ancestor::div[contains(@class,'action-button-wrapper')][1]")
            if not wrapper.is_displayed():
                return False

            # Spinner sichtbar?
            spinners = wrapper.find_elements(By.CSS_SELECTOR, "div.lottie.spinner")
            if any(s.is_displayed() for s in spinners):
                return False

            # Disabled Marker am Wrapper/Parent prüfen
            cls = (wrapper.get_attribute("class") or "").lower()
            if "disabled" in cls:
                return False

            aria = wrapper.get_attribute("aria-disabled")
            if aria in ("true", "1"):
                return False

            dis = wrapper.get_attribute("disabled")
            if dis is not None:
                return False

            # Klick-Target: oft ist wrapper selbst klickbar, sonst parent (button/div clickable)
            try:
                parent = lab.find_element(By.XPATH, "./ancestor::button[1]")
                if parent.is_displayed():
                    return parent
            except Exception:
                pass

            return wrapper
        except Exception:
            return False

    return w(driver, timeout).until(ready)


def set_input_js(driver, el, value):
    scroll_into_view(driver, el)
    driver.execute_script(
        """
        const el = arguments[0], val = arguments[1];
        el.focus();
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
        setter.call(el, val);
        el.dispatchEvent(new Event('input', {bubbles:true}));
        el.dispatchEvent(new Event('change',{bubbles:true}));
        el.dispatchEvent(new FocusEvent('blur',{bubbles:true}));
        """,
        el, value
    )
    time.sleep(0.15)


def dropdown_select_by_header(driver, header_text, option_text=None, pick_first=False, timeout=20):
    """
    Findet einen base-dropdown über seinen Header-Text (z.B. 'Land', 'Wohnart')
    und wählt entweder:
      - option_text (exakter Text in span.option-label)
      - oder pick_first=True => erste Option
    """
    # Dropdown root über Header finden
    root = w(driver, timeout).until(EC.presence_of_element_located((
        By.XPATH,
        f"//div[contains(@class,'base-dropdown')][.//div[contains(@class,'header') and normalize-space()='{header_text}']]"
    )))
    scroll_into_view(driver, root)

    # öffnen
    opener = root.find_element(By.CSS_SELECTOR, ".selected-value-container")
    robust_click(driver, opener, label=f"dropdown-open-{header_text}")
    time.sleep(0.2)

    if pick_first:
        first_opt = w(driver, timeout).until(EC.element_to_be_clickable((
            By.XPATH,
            f"//div[contains(@class,'options-container') and (contains(@class,'is-open') or contains(@style,'display'))]"
            f"//div[contains(@class,'options')][1]"
        )))
        robust_click(driver, first_opt, label=f"dropdown-first-{header_text}")
        time.sleep(0.2)
        return

    # option by text
    opt = w(driver, timeout).until(EC.element_to_be_clickable((
        By.XPATH,
        f"//div[contains(@class,'options-container') and (contains(@class,'is-open') or contains(@style,'display'))]"
        f"//span[contains(@class,'option-label') and normalize-space()='{option_text}']/ancestor::div[contains(@class,'options')][1]"
    )))
    robust_click(driver, opt, label=f"dropdown-{header_text}-{option_text}")
    time.sleep(0.2)


def close_ocr_overlay_if_present(driver, timeout=10):
    """
    Schließt das OCR-Overlay ('Antragsdaten auslesen') wenn es auftaucht.
    Laut Log: <div class="overlay ocr-modal" title="Antragsdaten auslesen">...</div>
    """
    # Overlay vorhanden und sichtbar?
    def overlay_visible(d):
        els = d.find_elements(By.CSS_SELECTOR, "div.overlay.ocr-modal")
        return any(e.is_displayed() for e in els)

    try:
        w(driver, 2).until(overlay_visible)
    except TimeoutException:
        return  # kein overlay -> ok

    log("INFO", "OCR-Overlay erkannt -> schließe ...")

    overlay = driver.find_element(By.CSS_SELECTOR, "div.overlay.ocr-modal")
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", overlay)

    # 1) Versuch: Close-Button / X innerhalb Overlay klicken
    close_candidates = [
        # häufige Patterns
        "div.overlay.ocr-modal .close",
        "div.overlay.ocr-modal .close-icon",
        "div.overlay.ocr-modal .modal-close",
        "div.overlay.ocr-modal [aria-label='close']",
        "div.overlay.ocr-modal [aria-label='Close']",
        "div.overlay.ocr-modal button",
        "div.overlay.ocr-modal [role='button']",
        "div.overlay.ocr-modal .clickable",
    ]

    clicked = False
    for sel in close_candidates:
        try:
            btns = driver.find_elements(By.CSS_SELECTOR, sel)
            for b in btns:
                if b.is_displayed():
                    try:
                        robust_click(driver, b, label=f"close-ocr-overlay ({sel})")
                    except Exception:
                        driver.execute_script("arguments[0].click();", b)
                    clicked = True
                    break
            if clicked:
                break
        except Exception:
            pass

    # 2) Fallback: ESC (oft schließt Modals/Overlays)
    if not clicked:
        try:
            from selenium.webdriver.common.keys import Keys
            driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            clicked = True
        except Exception:
            pass

    # 3) Warten bis Overlay wirklich weg ist
    try:
        w(driver, timeout).until(lambda d: not overlay_visible(d))
        log("INFO", "OCR-Overlay geschlossen ✅")
    except TimeoutException:
        screenshot(driver, "ocr_overlay_not_closed.png")
        raise RuntimeError("OCR-Overlay konnte nicht geschlossen werden (blockiert Eingaben).")


def wait_visible(driver, by, sel, timeout=15, label=""):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((by, sel)),
        message=f"Timeout wait_visible: {label or sel}"
    )

def wait_clickable(driver, by, sel, timeout=15, label=""):
    return WebDriverWait(driver, timeout).until(
        EC.element_to_be_clickable((by, sel)),
        message=f"Timeout wait_clickable: {label or sel}"
    )

def is_disabled(el):
    cls = (el.get_attribute("class") or "").lower()
    aria = (el.get_attribute("aria-disabled") or "").lower()
    dis = el.get_attribute("disabled")
    return ("disabled" in cls) or (aria == "true") or (dis is not None)

def fill_id(driver, element_id, value, timeout=12, label=""):
    el = wait_visible(driver, By.ID, element_id, timeout=timeout, label=label or element_id)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
    try:
        el.click()
    except ElementClickInterceptedException:
        close_ocr_overlay_if_present(driver)
        el.click()

    el.clear()
    el.send_keys(value)
    return el

def select_dropdown_option(driver, dropdown_id, option_text, timeout=15, label=""):
    """
    base-dropdown hat Struktur:
      <div id="X" class="base-dropdown"> ... <div class="options-container"> <div class="options"> ... </div>
    """
    root = wait_visible(driver, By.ID, dropdown_id, timeout=timeout, label=label or dropdown_id)
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", root)

    # öffnen (klicke in selected-value-container)
    opener = root.find_element(By.CSS_SELECTOR, ".selected-value-container")
    opener.click()

    # option suchen (erst span.option-label, fallback normalize-space Text)
    xp = (
        f".//div[contains(@class,'options')][.//span[contains(@class,'option-label') "
        f"and normalize-space()='{option_text}'] "
        f"or normalize-space()='{option_text}']"
    )
    opt = WebDriverWait(root, timeout).until(
        lambda r: r.find_element(By.XPATH, xp),
        message=f"Dropdown option not found: {dropdown_id} -> {option_text}"
    )
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", opt)
    opt.click()

def close_any_modal_with_x_svg(driver, timeout=6):
    """
    Du hast als Close-Icon dieses X-SVG geliefert (zwei Linien).
    Wir klicken den nächst-klickbaren Container drumherum.
    """
    try:
        x_svg = WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((
                By.XPATH,
                # SVG mit den 2 Line-Elementen (X)
                "//svg[.//line and count(.//line)=2]"
            ))
        )
        # nächster klickbarer ancestor (div/button/label mit clickable/link oder role=button)
        btn = x_svg.find_element(By.XPATH, "./ancestor::*[self::button or self::div or self::span][contains(@class,'clickable') or contains(@class,'link') or @role='button'][1]")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        btn.click()
    except Exception:
        # wenn kein modal offen -> ignorieren
        return





def js_set_value_and_events(driver, el, value):
    scroll_into_view(driver, el)
    driver.execute_script(
        """
        const el = arguments[0], val = arguments[1];
        el.focus();
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
        setter.call(el, val);   
        el.dispatchEvent(new Event('input', {bubbles:true}));
        el.dispatchEvent(new Event('change',{bubbles:true}));
        el.dispatchEvent(new FocusEvent('blur',{bubbles:true}));
        """,
        el, value
    )
    time.sleep(0.15)


def select_dropdown_option_by_text(driver, root_css, option_text, timeout=15):
    # Dropdown öffnen
    root = w(driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, root_css)))
    opener = root.find_element(By.CSS_SELECTOR, ".selected-value-container")
    scroll_into_view(driver, opener)
    robust_click(driver, opener, label=f"open-dropdown {root_css}")
    time.sleep(0.2)

    # Option klicken
    xp = f"//div[@id='{root.get_attribute('id')}']//div[contains(@class,'options') and normalize-space()='{option_text}']"
    opt = w(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))
    robust_click(driver, opt, label=f"select {option_text}")
    time.sleep(0.2)
    
def select_dropdown_first_option_by_id(driver, dropdown_id, timeout=20):
    root = w(driver, timeout).until(EC.presence_of_element_located((By.ID, dropdown_id)))
    scroll_into_view(driver, root)

    opener = root.find_element(By.CSS_SELECTOR, ".selected-value-container")
    robust_click(driver, opener, label=f"open-{dropdown_id}")
    time.sleep(0.2)

    opt = w(driver, timeout).until(EC.element_to_be_clickable((
        By.XPATH,
        f"//div[@id='{dropdown_id}']//div[contains(@class,'options')][1]"
    )))
    robust_click(driver, opt, label=f"pick-first-{dropdown_id}")
    time.sleep(0.2)
    
def select_dropdown_option_by_id(driver, dropdown_id, option_text, timeout=25):

    # Dropdown öffnen
    root = w(driver, timeout).until(
        EC.presence_of_element_located((By.ID, dropdown_id))
    )
    scroll_into_view(driver, root)

    opener = root.find_element(By.CSS_SELECTOR, ".selected-value-container")
    robust_click(driver, opener, label=f"open-{dropdown_id}")
    time.sleep(0.4)

    # 🔥 GLOBAL suchen (nicht innerhalb #occupation!)
    xp = (
        f"//div[contains(@class,'options-container') and contains(@class,'is-open')]"
        f"//div[contains(@class,'options') and normalize-space()='{option_text}']"
    )

    opt = w(driver, timeout).until(
        EC.element_to_be_clickable((By.XPATH, xp))
    )

    scroll_into_view(driver, opt)
    robust_click(driver, opt, label=f"pick-{dropdown_id}-{option_text}")
    time.sleep(0.2)

def click_action_button_label(driver, text, timeout=25, label=None):
    xp = f"//*[contains(@class,'action-button-label') and normalize-space()='{text}']"
    lab = w(driver, timeout).until(EC.presence_of_element_located((By.XPATH, xp)))
    scroll_into_view(driver, lab)

    # Klickbaren Parent finden (button/div) – Label selbst ist oft nur Text
    targets = []
    try:
        targets.append(lab.find_element(By.XPATH, "./ancestor::button[1]"))
    except Exception:
        pass
    try:
        targets.append(lab.find_element(By.XPATH, "./ancestor::*[contains(@class,'clickable') or contains(@class,'action-button') or contains(@class,'button')][1]"))
    except Exception:
        pass
    targets.append(lab)

    last = None
    for t in targets:
        try:
            if t.is_displayed():
                robust_click(driver, t, label=label or f"action-{text}")
                return
        except Exception as ex:
            last = ex

    screenshot(driver, f"click_action_button_failed_{text}.png")
    raise RuntimeError(f"Konnte Button '{text}' nicht klicken (last_err={type(last).__name__ if last else 'n/a'})")
    
    
def wait_all_products_calculated(driver, timeout=120):
    """
    Wartet, bis 'Antrag erstellen' (Save Icon) verfügbar/klickbar ist.
    Primär: #product-card-0-save-icon-btn
    Fallback: SVG title 'Antrag erstellen'
    """
    end = time.time() + timeout
    last_state = None

    while time.time() < end:
        try:
            # Primär: stabiler ID aus deinem outerHTML
            els = driver.find_elements(By.CSS_SELECTOR, "#product-card-0-save-icon-btn")
            for el in els:
                if not el.is_displayed():
                    continue

                cls = (el.get_attribute("class") or "").lower()
                disabled = el.get_attribute("disabled")
                aria = el.get_attribute("aria-disabled")

                # "disabled" heuristics
                if disabled is not None:
                    last_state = "disabled-attr"
                    continue
                if aria in ("true", "1"):
                    last_state = "aria-disabled"
                    continue
                if "disabled" in cls:
                    last_state = "class-disabled"
                    continue

                # click interception vermeiden: element_to_be_clickable ist zu streng für divs,
                # daher nehmen wir is_enabled + displayed + heuristics
                if el.is_enabled():
                    log("INFO", "Alle Produkte berechnet: Save-Icon ist aktiv ✅")
                    return el
        except Exception as ex:
            last_state = type(ex).__name__

        time.sleep(0.5)

    screenshot(driver, "products_not_calculated_timeout.png")
    raise TimeoutException(f"Produkte nicht fertig berechnet (timeout). last_state={last_state}")
    
    
    

def wait_create_application_modal(driver, timeout=30):
    def modal_ready(d):
        try:
            cb = d.find_elements(By.CSS_SELECTOR, "input[name='dataPrivacy']")
            if any(e.is_displayed() for e in cb):
                return True
        except Exception:
            pass
        try:
            btn = d.find_elements(By.CSS_SELECTOR, "button#createApplicationSubmit")
            if any(e.is_displayed() for e in btn):
                return True
        except Exception:
            pass
        try:
            els = d.find_elements(By.XPATH, "//button[contains(normalize-space(.),'Antrag erstellen')]")
            if any(e.is_displayed() for e in els):
                return True
        except Exception:
            pass
        return False

    w(driver, timeout).until(modal_ready)
    

def wait_customer_data_page(driver, timeout=30):
    """
    Kundendaten-Seite sicher erkennen, sonst Abbruch.
    Verhindert, dass Inputs in falsche Seite (Fahrzeugsuche) geschrieben werden.
    """
    def ok(d):
        # Geburtstag-Input wie im Originalscript
        birth = d.find_elements(By.CSS_SELECTOR, "div.form-field-birth-date input")
        occ   = d.find_elements(By.CSS_SELECTOR, "#occupation")
        # Mindestens Geburtstag sichtbar (Berufsgruppe kann lazy sein, aber meist da)
        if any(e.is_displayed() for e in birth):
            return True
        return False

    w(driver, timeout).until(ok)


def find_input_by_label(driver, label_text, timeout=TIMEOUT):
    """
    Sucht ein <input> anhand des sichtbaren Label-Texts (z.B. 'Geburtstag').
    Funktioniert stabiler als CSS-Klassen bei React-Forms.
    """
    xp = (
        f"//*[normalize-space()='{label_text}']"
        "/following::input[1]"
    )
    return w(driver, timeout).until(EC.presence_of_element_located((By.XPATH, xp)))


def set_masked_input_value(driver, el, value):
    """
    Setzt Wert in maskierten Inputs stabil:
    - click/focus
    - CTRL+A + Backspace
    - tippen
    - JS events (input/change/blur)
    - TAB/blur am Ende
    """
    scroll_into_view(driver, el)
    try:
        el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", el)

    time.sleep(0.05)

    # robust löschen
    try:
        el.send_keys("\uE009" + "a")  # CTRL+A
        el.send_keys("\uE003")        # Backspace
    except Exception:
        try:
            el.clear()
        except Exception:
            pass

    # tippen
    el.send_keys(value)
    time.sleep(0.15)

    # React zuverlässig triggern
    driver.execute_script(
        """
        const el = arguments[0], val = arguments[1];
        el.focus();
        el.value = val;
        ['input','change'].forEach(t => el.dispatchEvent(new Event(t,{bubbles:true})));
        el.dispatchEvent(new FocusEvent('blur',{bubbles:true}));
        """,
        el, value
    )
    time.sleep(0.15)

    # extra blur via TAB
    try:
        el.send_keys("\t")
    except Exception:
        pass


def open_dropdown_by_label(driver, label_text, timeout=TIMEOUT):
    """
    Öffnet ein Dropdown anhand Label-Text (z.B. 'Berufsgruppe').
    Klickt bevorzugt auf den Pfeil/Wrapper in der gleichen Zeile.
    """
    # Container in der Nähe des Labels finden
    label = w(driver, timeout).until(
        EC.presence_of_element_located((By.XPATH, f"//*[normalize-space()='{label_text}']"))
    )
    scroll_into_view(driver, label)

    # Versuche: in der Nähe einen klickbaren Pfeil / wrapper anzuklicken
    candidates = driver.find_elements(
        By.XPATH,
        f"//*[normalize-space()='{label_text}']/following::*[1]//*[self::button or self::div or self::span]"
        f"[contains(@class,'icon') or contains(@class,'arrow') or contains(@class,'dropdown') or @role='button']"
    )
    # Fallback: klick in die Zeile nach dem Label
    if not candidates:
        candidates = driver.find_elements(
            By.XPATH,
            f"//*[normalize-space()='{label_text}']/following::*[1]"
        )

    last = None
    end = time.time() + timeout
    while time.time() < end:
        for c in candidates:
            try:
                if c.is_displayed():
                    robust_click(driver, c, label=f"open-dropdown-{label_text}")
                    time.sleep(0.2)
                    # Overlay/Optionen sichtbar?
                    if any(e.is_displayed() for e in driver.find_elements(By.CSS_SELECTOR, "div.dropdown-elements-wrapper, .options-container")):
                        return
            except Exception as ex:
                last = ex
        time.sleep(0.2)

    screenshot(driver, f"{label_text}_dropdown_not_open.png")
    raise TimeoutException(f"Dropdown '{label_text}' öffnet nicht (last_err={type(last).__name__ if last else 'n/a'})")


def select_dropdown_option_global(driver, option_text, timeout=TIMEOUT):
    """
    Wählt eine Option aus einem global gerenderten Dropdown/Overlay anhand sichtbarem Text.
    """
    xp = (
        "//*[contains(@class,'dropdown-elements-wrapper') or contains(@class,'options-container')]"
        f"//*[normalize-space()='{option_text}']"
    )
    el = w(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))
    robust_click(driver, el, label=f"select-option-{option_text}")
    time.sleep(0.2)
    

def w(driver, timeout=TIMEOUT):

    return WebDriverWait(driver, timeout)



def wait_ready(driver, extra_sleep=0.2):

    try:

        w(driver, TIMEOUT).until(lambda d: d.execute_script("return document.readyState") == "complete")

    except Exception:

        pass

    time.sleep(extra_sleep)



def scroll_into_view(driver, el):

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)

    time.sleep(0.05)



def robust_click(driver, el, label="element"):

    scroll_into_view(driver, el)

    for method, fn in [

        ("normal",      lambda: el.click()),

        ("actionchain", lambda: ActionChains(driver).move_to_element(el).pause(0.05).click(el).perform()),

        ("js",          lambda: driver.execute_script("arguments[0].click();", el)),

        ("js_events",   lambda: driver.execute_script("""

            const e=arguments[0], r=e.getBoundingClientRect(), cx=r.left+r.width/2, cy=r.top+r.height/2;

            ['mouseover','mousedown','mouseup','click'].forEach(t=>e.dispatchEvent(

                new MouseEvent(t,{view:window,bubbles:true,cancelable:true,clientX:cx,clientY:cy})));

        """, el)),

    ]:

        try:

            fn()

            log("DEBUG", f"robust_click({label}): {method} OK")

            return

        except Exception as ex:

            log("DEBUG", f"robust_click({label}): {method} failed: {type(ex).__name__}")

    raise RuntimeError(f"robust_click({label}): alle Methoden fehlgeschlagen")



def click_css(driver, css, timeout=TIMEOUT, label=None):

    el = w(driver, timeout).until(EC.element_to_be_clickable((By.CSS_SELECTOR, css)))

    robust_click(driver, el, label=label or css)

    return el



def click_xpath(driver, xp, timeout=TIMEOUT, label=None):

    el = w(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))

    robust_click(driver, el, label=label or xp)

    return el



def try_click_xpath(driver, xp, timeout=6, label=None):

    try:

        click_xpath(driver, xp, timeout=timeout, label=label)

        return True

    except TimeoutException:

        return False



def fill_css(driver, css, value, timeout=TIMEOUT, label=None):

    el = w(driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, css)))

    scroll_into_view(driver, el)

    try:

        el.clear()

    except Exception:

        pass

    el.send_keys(value)

    log("DEBUG", f"fill({label or css})='{value}'")

    return el



def set_input_value(driver, el, value):

    scroll_into_view(driver, el)

    try:

        el.click()

    except Exception:

        driver.execute_script("arguments[0].click();", el)

    time.sleep(0.05)

    # CTRL+A, Backspace (stabiler als clear() in React)

    try:

        el.send_keys("\uE009" + "a")  # CTRL+A

        el.send_keys("\uE003")        # Backspace

    except Exception:

        try:

            el.clear()

        except Exception:

            pass

    el.send_keys(value)

    time.sleep(0.15)

    current = (el.get_attribute("value") or "").strip()

    if current != value:

        driver.execute_script("""

            const el=arguments[0], val=arguments[1];

            el.focus(); el.value=val;

            ['input','change','blur'].forEach(t=>el.dispatchEvent(new Event(t,{bubbles:true})));

        """, el, value)

        time.sleep(0.15)



def _visible_nonempty(elements):

    out = []

    for e in elements:

        try:

            if e.is_displayed():

                t = (e.text or "").strip()

                if t:

                    out.append((e, t))

        except Exception:

            pass

    return out



def select_from_dropdown(driver, label, prefer_text=None, timeout=20):

    """

    Wählt aus einer geöffneten Dropdown-Liste (erste oder bevorzugte Option).

    Für Fahrzeugtyp/Hersteller/Modell/Variante etc., wo dropdown-element(-wrapper) genutzt wird.

    """

    log("INFO", f"{label}: warte auf Listeneinträge ...")

    fast_wait = WebDriverWait(driver, timeout, poll_frequency=0.2)



    for xp in [

        "//div[contains(@class,'dropdown-element-wrapper')]",

        "//div[contains(@class,'dropdown-element')]",

    ]:

        try:

            fast_wait.until(EC.presence_of_element_located((By.XPATH, xp)))

            els = driver.find_elements(By.XPATH, xp)

            vis = _visible_nonempty(els)

            log("DEBUG", f"{label}: {len(vis)} sichtbare Einträge via {xp}")

            if not vis:

                continue



            chosen_el, chosen_text = None, None

            single_items = [(el, t) for el, t in vis if "\n" not in t]

            all_items = single_items if single_items else vis



            if prefer_text:

                for el, t in all_items:

                    if t.strip().lower() == prefer_text.strip().lower():

                        chosen_el, chosen_text = el, t

                        break



            if not chosen_el:

                chosen_el, chosen_text = all_items[0]



            log("INFO", f"{label}: wähle -> '{chosen_text[:80]}'")

            robust_click(driver, chosen_el, label=f"{label}-option")

            wait_ready(driver, extra_sleep=0.15)

            return chosen_text

        except TimeoutException:

            continue



    screenshot(driver, f"{label}_no_options.png")

    raise TimeoutException(f"{label}: Keine Listeneinträge gefunden")



# ---------- FAST vehicle search like screenshot ----------

def open_search_category_dropdown(driver, timeout=15):

    """

    Öffnet Kategorien-Dropdown links im Suchfeld.

    Klickt bewusst auf den Wrapper (nicht auf span.chip-category), weil span oft nicht klickbar gerendert ist.

    """

    wrapper = w(driver, timeout).until(

        EC.element_to_be_clickable((By.CSS_SELECTOR, "div.vehicle-search-input-text-wrapper"))

    )

    robust_click(driver, wrapper, label="search-category-open")

    return wrapper



def select_search_category(driver, category_text, timeout=20):

    open_search_category_dropdown(driver, timeout=timeout)



    w(driver, timeout).until(

        lambda d: any(e.is_displayed() for e in d.find_elements(By.CSS_SELECTOR, "div.dropdown-elements-wrapper"))

    )



    xp = (

        "//div[contains(@class,'dropdown-elements-wrapper')]"

        "//*[contains(@class,'dropdown-element') or contains(@class,'dropdown-element-wrapper')]"

        f"[normalize-space()='{category_text}']"

    )

    el = w(driver, timeout).until(EC.element_to_be_clickable((By.XPATH, xp)))

    robust_click(driver, el, label=f"search-category-{category_text}")



def enter_modelcode(driver, modelcode, timeout=20):

    inp = w(driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, "#vehicle-search-input-field")))

    set_input_value(driver, inp, modelcode)

    # ENTER hilft manchmal beim Triggern

    try:

        inp.send_keys("\n")

    except Exception:

        pass

    log("INFO", f"Modellcode eingegeben: {modelcode}")



def wait_vehicle_table_rows(driver, timeout=60):

    w(driver, timeout).until(

        lambda d: len([r for r in d.find_elements(By.CSS_SELECTOR, "div[id^='vehicle-right-']") if r.is_displayed()]) > 0

    )



def click_first_vehicle_arrow(driver, timeout=45):

    wait_vehicle_table_rows(driver, timeout=timeout)

    rows = [r for r in driver.find_elements(By.CSS_SELECTOR, "div[id^='vehicle-right-']") if r.is_displayed()]

    if not rows:

        screenshot(driver, "vehicle_rows_none.png")

        raise TimeoutException("Keine sichtbaren vehicle-right Zeilen gefunden")



    row = rows[0]

    arrow_selectors = [

        "div.select-variant-btn.icon-small.icon.primary.link.clickable",

        "div.select-variant-btn",

        "div[class*='select-variant']",

        "div[class*='select-variant-btn']",

        "div.icon.primary.link.clickable",

    ]

    arrow = None

    for sel in arrow_selectors:

        cand = [c for c in row.find_elements(By.CSS_SELECTOR, sel) if c.is_displayed()]

        if cand:

            arrow = cand[0]

            break



    if not arrow:

        screenshot(driver, "vehicle_arrow_not_found.png")

        raise RuntimeError("Arrow in erster Tabellenzeile nicht gefunden")



    robust_click(driver, arrow, label="vehicle-first-row-arrow")



# ---------- OCCUPATION (Berufsgruppe) robust open/select ----------

def open_occupation_dropdown(driver, timeout=12):

    root = w(driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, "#occupation")))

    scroll_into_view(driver, root)



    click_targets = [

        "#occupation .selected-value-container",

        "#occupation .selected-value-wrapper",

        "#occupation .icon-container",

        "#occupation",

    ]



    def is_open(d):

        try:

            r = d.find_element(By.CSS_SELECTOR, "#occupation")

            if "is-open" in ((r.get_attribute("class") or "").lower()):

                return True

            opts = r.find_elements(By.CSS_SELECTOR, ".options-container")

            return any(o.is_displayed() for o in opts)

        except Exception:

            return False



    end = time.time() + timeout

    last_err = None



    # optional: ESC schließt Overlays

    try:

        driver.switch_to.active_element.send_keys("\uE00C")  # ESC

    except Exception:

        pass



    while time.time() < end:

        if is_open(driver):

            return



        for sel in click_targets:

            try:

                el = driver.find_element(By.CSS_SELECTOR, sel)

                if el.is_displayed():

                    robust_click(driver, el, label=f"occupation-open({sel})")

                    time.sleep(0.2)

                    if is_open(driver):

                        return

            except Exception as ex:

                last_err = ex

                continue



    screenshot(driver, "occupation_not_open.png")

    raise TimeoutException(f"Berufsgruppe Dropdown öffnet nicht (last_err={type(last_err).__name__ if last_err else 'n/a'})")



def pick_occupation(driver, text, timeout=12):

    root = driver.find_element(By.CSS_SELECTOR, "#occupation")



    def visible_options():

        opts = root.find_elements(By.CSS_SELECTOR, ".options-container .dropdown-element-wrapper")

        if not opts:

            opts = root.find_elements(By.CSS_SELECTOR, ".options-container .dropdown-element")

        out = []

        for o in opts:

            try:

                t = (o.text or "").strip()

                if o.is_displayed() and t:

                    out.append((o, t))

            except Exception:

                pass

        return out



    end = time.time() + timeout

    items = []

    while time.time() < end:

        items = visible_options()

        if items:

            break

        time.sleep(0.2)



    if not items:

        screenshot(driver, "occupation_no_options.png")

        raise TimeoutException("Berufsgruppe: keine sichtbaren Optionen gefunden")



    chosen = None

    for el, t in items:

        if t.strip().lower() == text.strip().lower():

            chosen = el

            break

    if not chosen:

        for el, t in items:

            if text.strip().lower() in t.strip().lower():

                chosen = el

                break



    if not chosen:

        screenshot(driver, "occupation_value_not_found.png")

        raise RuntimeError(f"Berufsgruppe '{text}' nicht gefunden. Erste Optionen: {[t for _, t in items[:5]]}")



    log("INFO", f"Berufsgruppe wähle: '{(chosen.text or '').strip()}'")

    robust_click(driver, chosen, label="occupation-option")



    # warten bis dropdown schließt

    w(driver, 10).until(lambda d: not any(

        o.is_displayed() for o in d.find_element(By.CSS_SELECTOR, "#occupation")

        .find_elements(By.CSS_SELECTOR, ".options-container")

    ))



# =========================

# STEPS

# =========================

def step_1_login(driver):

    log("INFO", "[1] Login")

    driver.get(LOGIN_URL)

    wait_ready(driver)

    dump_state(driver, "login-page")



    email = w(driver).until(EC.presence_of_element_located(

        (By.CSS_SELECTOR, "input[name='logonIdentification'], input[type='email']")))

    set_input_value(driver, email, USERNAME)



    pw = w(driver).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']")))

    set_input_value(driver, pw, PASSWORD)



    click_css(driver, "button[type='submit']", label="login-submit")

    wait_ready(driver, extra_sleep=1.0)

    dump_state(driver, "after-login")



def step_2_select_branch_if_needed(driver):

    log("INFO", "[2] Standortauswahl (falls vorhanden)")

    wait_ready(driver)



    try:

        w(driver, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.branch-selector-header")))

    except TimeoutException:

        log("INFO", "Keine Standortseite -> weiter")

        return



    log("INFO", "Standortseite erkannt")



    w(driver, 30).until(lambda d: len([c for c in d.find_elements(By.CSS_SELECTOR, "div.branch-card-wrapper.branch-card") if c.is_displayed()]) >= 1)



    for attempt in range(1, 6):

        try:

            cards = [c for c in driver.find_elements(By.CSS_SELECTOR, "div.branch-card-wrapper.branch-card") if c.is_displayed()]

            log("INFO", f"Klicke ersten Standort (attempt {attempt}/5)")

            robust_click(driver, cards[0], label="branch-first-card")

            break

        except (StaleElementReferenceException, ElementClickInterceptedException):

            time.sleep(0.5)



    def confirm_enabled(d):

        try:

            btn = d.find_element(By.XPATH, "//button[contains(normalize-space(.), 'Standort auswählen')]")

            ok = btn.get_attribute("disabled") is None and btn.is_enabled()

            return btn if ok else False

        except Exception:

            return False



    btn = w(driver, 40).until(confirm_enabled)

    log("INFO", "Klicke 'Standort auswählen'")

    robust_click(driver, btn, label="branch-confirm")

    wait_ready(driver, extra_sleep=1.0)

    dump_state(driver, "after-branch")



def step_3_open_finanzierungsrechner(driver):

    log("INFO", "[3] Dashboard -> Finanzierungsrechner")

    wait_ready(driver)



    w(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.cardbox")))



    tile_xpath = (

        "//div[contains(@class,'cardbox') and "

        ".//div[contains(@class,'cardbox-title') and "

        "contains(.,'Finanzierungs') and contains(.,'rechner')]]"

    )

    tile = w(driver, 30).until(EC.presence_of_element_located((By.XPATH, tile_xpath)))

    log("INFO", "Finanzierungsrechner-Kachel gefunden")



    def get_arrow(t):

        for sel in ["div.add-button.circled-button", "div.circled-button"]:

            els = t.find_elements(By.CSS_SELECTOR, sel)

            if els:

                return els[0]

        return None



    arrow = get_arrow(tile)

    if not arrow:

        screenshot(driver, "no_arrow.png")

        raise RuntimeError("Pfeil-Button nicht gefunden")



    for attempt in range(1, 6):

        try:

            log("INFO", f"Klicke Pfeil (attempt {attempt}/5)")

            robust_click(driver, arrow, label="finanzierungsrechner-arrow")

            w(driver, 25).until(lambda d: "vehicle-search" in d.current_url.lower())

            log("INFO", "Fahrzeugsuche erreicht")

            break

        except TimeoutException:

            screenshot(driver, f"dashboard_attempt_{attempt}.png")

            time.sleep(0.7)

        except (StaleElementReferenceException, ElementClickInterceptedException):

            time.sleep(0.7)



    wait_ready(driver, extra_sleep=0.4)

    dump_state(driver, "after-finanzierungsrechner")



def step_4_vehicle_search(driver):

    log("INFO", "[4] Fahrzeugsuche -> Neuwagen -> Kategorie Hersteller Modellcode -> Modellcode -> Fahrzeug")

    wait_ready(driver)

    w(driver, 25).until(lambda d: "vehicle-search" in d.current_url.lower())



    # PKW Tab

    try:

        pkw = w(driver, 6).until(EC.presence_of_element_located((By.XPATH, "//*[normalize-space()='PKW']")))

        robust_click(driver, pkw, label="tab-PKW")

    except TimeoutException:

        pass



    # Neuwagen (Fahrzeugtyp)

    field = w(driver, 20).until(EC.presence_of_element_located(

        (By.XPATH, "//input[@placeholder='Fahrzeugtyp' or contains(@placeholder,'Fahrzeugtyp')]")))

    scroll_into_view(driver, field)

    field.click()

    time.sleep(0.05)

    try:

        field.clear()

    except Exception:

        pass

    field.send_keys(FAHRZEUGTYP)

    time.sleep(0.15)

    select_from_dropdown(driver, "Fahrzeugtyp", prefer_text=FAHRZEUGTYP, timeout=12)



    # Kategorie wählen (Hersteller Modellcode)

    select_search_category(driver, SEARCH_CATEGORY, timeout=20)



    # Modellcode eingeben

    enter_modelcode(driver, MODELLCODE, timeout=20)



    # Tabelle -> erstes Fahrzeug auswählen

    click_first_vehicle_arrow(driver, timeout=60)



    # Warte auf vehicle-details

    w(driver, 25).until(lambda d:

        "vehicle-details" in d.current_url.lower() or

        len(d.find_elements(By.CSS_SELECTOR, "#downPayment")) > 0 or

        len(d.find_elements(By.CSS_SELECTOR, "div.vehicle-details-footer")) > 0

    )

    wait_ready(driver, extra_sleep=0.3)

    dump_state(driver, "after-vehicle-search")



def step_5_vehicle_details(driver):

    log("INFO", "[5] Fahrzeugdetails -> Weiter")
    wait_ready(driver)

    # -------------------------------------------------
    # Downpayment (optional)
    # -------------------------------------------------
    try:
        fill_css(driver, "#downPayment", DOWNPAYMENT_VALUE, timeout=6, label="downPayment")
    except TimeoutException:
        log("WARN", "#downPayment nicht gefunden -> übersprungen")

    # -------------------------------------------------
    # Weiter-Button holen
    # -------------------------------------------------
    btn_xpath = "//div[contains(@class,'vehicle-details-footer')]//button[normalize-space()='Weiter']"
    btn = w(driver, 20).until(EC.presence_of_element_located((By.XPATH, btn_xpath)))

    scroll_into_view(driver, btn)

    # -------------------------------------------------
    # Robust klicken (normal + JS Fallback)
    # -------------------------------------------------
    try:
        robust_click(driver, btn, label="vehicle-details-weiter")
    except Exception:
        log("WARN", "Normaler Klick fehlgeschlagen -> JS-Klick")
        driver.execute_script("arguments[0].click();", btn)

    # -------------------------------------------------
    # WARTEN BIS KUNDENDATEN SEITE WIRKLICH DA IST
    # -------------------------------------------------
    log("INFO", "Warte auf Kundendaten-Seite ...")

    def on_customer_page(d):
        # Geburtstag-Feld eindeutig für Kundendaten
        fields = d.find_elements(By.CSS_SELECTOR, "div.form-field-birth-date input")
        return any(f.is_displayed() for f in fields)

    try:
        w(driver, 30).until(on_customer_page)
        log("INFO", "Kundendaten-Seite erkannt ✅")
    except TimeoutException:
        log("ERROR", "Navigation zu Kundendaten fehlgeschlagen!")
        screenshot(driver, "vehicle_details_navigation_failed.png")
        dump_state(driver, "after-vehicle-details-timeout")
        raise

    wait_ready(driver, extra_sleep=0.3)
    dump_state(driver, "after-vehicle-details")



def step_6_customer_data(driver):
    log("INFO", "[6] Kundendaten -> Privatkunde + Geburtstag + Berufsgruppe -> Weiter")
    wait_ready(driver)

    # -------------------------------------------------
    # Guard: Wir sind wirklich auf Kundendaten (sichtbares DOB Input existiert)
    # -------------------------------------------------
    def customer_page_ready(d):
        try:
            el = d.find_element(By.CSS_SELECTOR, "input#dateOfBirth")
            return el.is_displayed() and el.is_enabled()
        except Exception:
            return False

    try:
        w(driver, 30).until(customer_page_ready)
    except TimeoutException:
        screenshot(driver, "customer_data_not_loaded.png")
        dump_state(driver, "customer_data_not_loaded")
        raise RuntimeError("Kundendaten-Seite nicht erkannt (input#dateOfBirth nicht sichtbar).")

    # -------------------------------------------------
    # Privatkunde auswählen (robust & idempotent)
    # -------------------------------------------------
    try:
        privat = w(driver, 10).until(EC.element_to_be_clickable((
            By.XPATH,
            "//div[contains(@class,'radio-wrapper') and .//*[contains(normalize-space(.),'Privatkunde')]]"
        )))
        scroll_into_view(driver, privat)
        robust_click(driver, privat, label="privatkunde-radio-wrapper")
        log("INFO", "Privatkunde ausgewählt/aktiviert")
    except TimeoutException:
        log("WARN", "Privatkunde-Wrapper nicht gefunden (evtl. bereits aktiv / UI geändert)")

    wait_ready(driver, extra_sleep=0.2)

    # -------------------------------------------------
    # Geburtstag setzen (WICHTIG: NUR #dateOfBirth, nicht das hidden input)
    # React-sicher: nativer Setter + Events
    # -------------------------------------------------
    log("INFO", "Setze Geburtstag ...")
    dob = driver.find_element(By.CSS_SELECTOR, "input#dateOfBirth")
    scroll_into_view(driver, dob)

    # klick/fokus (falls Input erst durch Fokus editierbar wird)
    try:
        robust_click(driver, dob, label="dateOfBirth-click")
    except Exception:
        try:
            driver.execute_script("arguments[0].focus();", dob)
        except Exception:
            pass

    # per JS setzen (umgeht ElementNotInteractable + triggert React)
    driver.execute_script(
        """
        const el = arguments[0];
        const val = arguments[1];

        el.focus();

        // nativer value-setter (React)
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, val);

        el.dispatchEvent(new Event('input',  { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        el.dispatchEvent(new FocusEvent('blur', { bubbles: true }));
        """,
        dob, GEBURTSDATUM
    )

    time.sleep(0.2)
    dob_val = (dob.get_attribute("value") or "").strip()
    log("INFO", f"Geburtstag Feldwert: '{dob_val}'")
    if dob_val != GEBURTSDATUM:
        screenshot(driver, "birthdate_not_set.png")
        raise RuntimeError(f"Geburtstag nicht gesetzt (ist '{dob_val}', erwartet '{GEBURTSDATUM}').")

    wait_ready(driver, extra_sleep=0.2)

    # -------------------------------------------------
    # Berufsgruppe setzen (dein DOM: #occupation + .selected-value-container + div.options)
    # -------------------------------------------------
    log("INFO", "Setze Berufsgruppe ...")

    # Dropdown öffnen (nur der korrekte Klickbereich)
    occ_open = w(driver, 15).until(EC.element_to_be_clickable(
        (By.CSS_SELECTOR, "#occupation .selected-value-container")
    ))
    scroll_into_view(driver, occ_open)
    robust_click(driver, occ_open, label="occupation-open")
    time.sleep(0.2)

    # Option auswählen (exakter Textmatch; fallback: contains)
    def option_clickable_exact(d):
        xp = f"//div[@id='occupation']//div[contains(@class,'options') and normalize-space()='{BERUFSGRUPPE}']"
        els = d.find_elements(By.XPATH, xp)
        for e in els:
            if e.is_displayed():
                return e
        return False

    def option_clickable_contains(d):
        xp = f"//div[@id='occupation']//div[contains(@class,'options') and contains(normalize-space(.), '{BERUFSGRUPPE}')]"
        els = d.find_elements(By.XPATH, xp)
        for e in els:
            if e.is_displayed():
                return e
        return False

    try:
        opt = w(driver, 10).until(option_clickable_exact)
    except TimeoutException:
        opt = w(driver, 10).until(option_clickable_contains)

    robust_click(driver, opt, label=f"occupation-option-{BERUFSGRUPPE}")
    time.sleep(0.2)

    # Validierung: Header sollte nicht mehr "no-default-value" sein und Auswahl sichtbar werden
    try:
        occ_root = driver.find_element(By.CSS_SELECTOR, "#occupation")
        cls = (occ_root.get_attribute("class") or "")
        # in eurem HTML sitzt die Auswahl oft im .selected-value-wrapper statt root.text
        sel_wrap = driver.find_element(By.CSS_SELECTOR, "#occupation .selected-value-wrapper")
        sel_txt = (sel_wrap.text or "").strip()
        log("INFO", f"Berufsgruppe Auswahltext: '{sel_txt}'")
        if BERUFSGRUPPE.lower() not in sel_txt.lower():
            screenshot(driver, "occupation_not_set.png")
            raise RuntimeError(f"Berufsgruppe nicht gesetzt (sichtbar: '{sel_txt}').")
    except Exception as ex:
        # Wenn Validation-Elemente anders gerendert werden, lieber Screenshot + hard fail,
        # damit wir nicht später in falsche Seiten laufen.
        screenshot(driver, "occupation_validation_failed.png")
        raise

    wait_ready(driver, extra_sleep=0.2)

    # -------------------------------------------------
    # Weiter Button: warten bis enabled, dann klicken
    # -------------------------------------------------
    log("INFO", "Warte auf 'Weiter'-Button ...")

    def weiter_enabled(d):
        for sel in [
            "button#continue-to-pzp-btn",
            "div.customer-data-footer button",
            "div.add-vehicle-cta button#continue-to-pzp-btn",
        ]:
            try:
                btns = d.find_elements(By.CSS_SELECTOR, sel)
                for btn in btns:
                    if not btn.is_displayed():
                        continue
                    disabled = btn.get_attribute("disabled")
                    aria     = btn.get_attribute("aria-disabled")
                    cls      = btn.get_attribute("class") or ""
                    ok = (disabled is None and aria in (None, "false") and "disabled" not in cls.lower() and btn.is_enabled())
                    if ok:
                        return btn
            except Exception:
                pass
        return False

    try:
        btn = w(driver, 30).until(weiter_enabled)
    except TimeoutException:
        screenshot(driver, "customer_weiter_not_enabled.png")
        dump_state(driver, "customer_weiter_not_enabled")
        raise RuntimeError("Weiter-Button wurde nicht enabled (Pflichtfelder evtl. nicht akzeptiert).")

    log("INFO", "Weiter-Button enabled -> klicken")
    scroll_into_view(driver, btn)
    robust_click(driver, btn, label="customer-weiter")

    # -------------------------------------------------
    # Nach Klick: warten bis Produktvergleich erkennbar
    # -------------------------------------------------
    wait_ready(driver, extra_sleep=0.5)
    try:
        w(driver, 25).until(lambda d: (
            "product" in d.current_url.lower() or
            len(d.find_elements(By.CSS_SELECTOR, "#product-card-0")) > 0
        ))
        log("INFO", "Navigation nach Kundendaten erfolgreich ✅")
    except TimeoutException:
        screenshot(driver, "after_customer_data_no_next_page.png")
        dump_state(driver, "after_customer_data_no_next_page")
        raise RuntimeError("Nach 'Weiter' keine nächste Seite erkannt (Produktvergleich nicht geladen).")

    dump_state(driver, "after-customer-data")


def step_7_product_select_first(driver):
    log("INFO", "[7] Produktvergleich -> warten bis 'Jetzt berechnen' aktiv -> klicken")
    wait_ready(driver)

    # 1) Warten bis CTA existiert (Label im DOM)
    label_xp = "//*[contains(@class,'action-button-label') and normalize-space()='Jetzt berechnen']"
    label_el = w(driver, 40).until(EC.presence_of_element_located((By.XPATH, label_xp)))
    scroll_into_view(driver, label_el)

    # 2) Den echten klickbaren Button/Wrapper ermitteln (Parent button oder clickable div)
    def get_click_target():
        # Priorität: echtes <button>
        try:
            return label_el.find_element(By.XPATH, "./ancestor::button[1]")
        except Exception:
            pass
        # Fallback: clickable wrapper
        try:
            return label_el.find_element(
                By.XPATH,
                "./ancestor::*[contains(@class,'clickable') or contains(@class,'action-button') or contains(@class,'button')][1]"
            )
        except Exception:
            pass
        # Notfalls Label selbst
        return label_el

    # 3) Warten bis Target wirklich enabled / nicht-disabled ist
    log("INFO", "Warte bis 'Jetzt berechnen' aktiv ist ...")

    def jetzt_berechnen_enabled(d):
        try:
            tgt = get_click_target()
            if not tgt.is_displayed():
                return False

            # klassische disabled Marker
            disabled_attr = tgt.get_attribute("disabled")
            aria_disabled = tgt.get_attribute("aria-disabled")
            cls = (tgt.get_attribute("class") or "").lower()

            if disabled_attr is not None:
                return False
            if aria_disabled in ("true", "1"):
                return False
            if "disabled" in cls:
                return False

            # Selenium-clickable Check
            # (wenn ein Overlay drüber ist, schlägt element_to_be_clickable oft fehl)
            # Wir testen hier auch is_enabled.
            if not tgt.is_enabled():
                return False

            return tgt
        except Exception:
            return False

    target = w(driver, 90).until(jetzt_berechnen_enabled)

    # 4) Klick
    scroll_into_view(driver, target)
    robust_click(driver, target, label="jetzt-berechnen")

    log("INFO", "'Jetzt berechnen' geklickt")
    wait_ready(driver, extra_sleep=0.6)
    dump_state(driver, "after-product-select")

def step_8_create_application(driver):
    log("INFO", "[8] Antrag erstellen: Warten bis berechnet -> Save-Icon -> Modal -> Pflichtfelder -> Checkbox -> Antrag erstellen")
    wait_ready(driver)

    # -------------------------------------------------
    # 1) Warten bis Berechnung fertig: Save-Icon aktiv/klickbar
    # -------------------------------------------------
    log("INFO", "Warte bis alle Produkte berechnet sind (Save-Icon aktiv) ...")

    def save_icon_enabled(d):
        try:
            el = d.find_element(By.CSS_SELECTOR, "#product-card-0-save-icon-btn")
            if not el.is_displayed():
                return False

            disabled = el.get_attribute("disabled")
            aria     = el.get_attribute("aria-disabled")
            cls      = (el.get_attribute("class") or "").lower()

            if disabled is not None:
                return False
            if aria in ("true", "1"):
                return False
            if "disabled" in cls:
                return False

            return el
        except Exception:
            return False

    try:
        save_icon = w(driver, 180).until(save_icon_enabled)  # Berechnung kann dauern
    except TimeoutException:
        screenshot(driver, "save_icon_not_enabled_timeout.png")
        dump_state(driver, "save_icon_not_enabled_timeout")
        raise RuntimeError("Save-Icon (Antrag erstellen) wurde nicht aktiv. Berechnung evtl. nicht fertig.")

    # -------------------------------------------------
    # 2) Save-Icon klicken -> Modal öffnen
    # -------------------------------------------------
    log("INFO", "Klicke Save-Icon (Antrag erstellen) ...")
    scroll_into_view(driver, save_icon)
    try:
        robust_click(driver, save_icon, label="product-card-0-save-icon-btn")
    except Exception:
        driver.execute_script("arguments[0].click();", save_icon)

    wait_ready(driver, extra_sleep=0.4)

    # -------------------------------------------------
    # 3) Modal sichtbar warten
    # -------------------------------------------------
    modal_css = "div.data-gathering.modal-popup-body"
    try:
        modal = w(driver, 40).until(EC.visibility_of_element_located((By.CSS_SELECTOR, modal_css)))
    except TimeoutException:
        screenshot(driver, "modal_not_opened.png")
        dump_state(driver, "modal_not_opened")
        raise RuntimeError("Modal wurde nach Klick auf Save-Icon nicht geöffnet.")

    log("INFO", "Modal ist offen ✅")

    # -------------------------------------------------
    # 4) Pflichtfelder im Modal: Anrede / Vorname / Nachname
    # -------------------------------------------------
    def js_set_value(el, val):
        driver.execute_script(
            """
            const el = arguments[0], val = arguments[1];
            el.focus();
            const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
            setter.call(el, val);
            el.dispatchEvent(new Event('input',  {bubbles:true}));
            el.dispatchEvent(new Event('change', {bubbles:true}));
            el.dispatchEvent(new FocusEvent('blur', {bubbles:true}));
            """,
            el, val
        )
        time.sleep(0.15)

    # Anrede Dropdown öffnen + Option wählen
    log("INFO", f"Setze Anrede: {ANREDE}")
    sal_open = w(driver, 20).until(EC.element_to_be_clickable((By.CSS_SELECTOR, "#salutation .selected-value-container")))
    scroll_into_view(driver, sal_open)
    robust_click(driver, sal_open, label="salutation-open")

    sal_opt_xp = f"//div[@id='salutation']//div[contains(@class,'options') and normalize-space()='{ANREDE}']"
    sal_opt = w(driver, 20).until(EC.element_to_be_clickable((By.XPATH, sal_opt_xp)))
    robust_click(driver, sal_opt, label=f"salutation-{ANREDE}")
    time.sleep(0.2)

    # Vorname/Nachname setzen (sichtbare Inputs mit ID)
    log("INFO", f"Setze Vorname/Nachname: {VORNAME} {NACHNAME}")
    first = w(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#firstNames")))
    last  = w(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#lastNames")))
    scroll_into_view(driver, first)

    js_set_value(first, VORNAME)
    js_set_value(last,  NACHNAME)

    if (first.get_attribute("value") or "").strip() != VORNAME:
        screenshot(driver, "modal_firstname_not_set.png")
        raise RuntimeError("Modal: Vorname wurde nicht korrekt gesetzt.")
    if (last.get_attribute("value") or "").strip() != NACHNAME:
        screenshot(driver, "modal_lastname_not_set.png")
        raise RuntimeError("Modal: Nachname wurde nicht korrekt gesetzt.")

    # -------------------------------------------------
    # 5) Checkbox Datenschutz klicken (über Label)
    # -------------------------------------------------
    log("INFO", "Aktiviere Datenschutz-Checkbox ...")
    cb = w(driver, 20).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='dataPrivacy']")))
    scroll_into_view(driver, cb)
    if not cb.is_selected():
        try:
            lbl = cb.find_element(By.XPATH, "./ancestor::label[1]")
            robust_click(driver, lbl, label="dataPrivacy-label")
        except Exception:
            robust_click(driver, cb, label="dataPrivacy-checkbox")
        time.sleep(0.2)

    if not cb.is_selected():
        screenshot(driver, "modal_dataprivacy_not_checked.png")
        raise RuntimeError("Modal: Datenschutz-Checkbox konnte nicht aktiviert werden.")

    # -------------------------------------------------
    # 6) Antrag erstellen Button (Label) warten bis enabled, dann klicken
    # -------------------------------------------------
    log("INFO", "Warte bis 'Antrag erstellen' aktiv ist ...")

    def antrag_enabled(d):
        try:
            lab = d.find_element(By.XPATH, "//*[contains(@class,'action-button-label') and normalize-space()='Antrag erstellen']")
            if not lab.is_displayed():
                return False
            # Parent (button/div)
            try:
                parent = lab.find_element(By.XPATH, "./ancestor::button[1]")
            except Exception:
                parent = lab.find_element(By.XPATH, "./ancestor::*[contains(@class,'action-button') or contains(@class,'clickable')][1]")

            cls = (parent.get_attribute("class") or "").lower()
            disabled = parent.get_attribute("disabled")
            aria = parent.get_attribute("aria-disabled")

            if disabled is not None:
                return False
            if aria in ("true", "1"):
                return False
            if "disabled" in cls:
                return False

            return parent
        except Exception:
            return False

    parent_btn = w(driver, 40).until(antrag_enabled)
    scroll_into_view(driver, parent_btn)
    robust_click(driver, parent_btn, label="modal-antrag-erstellen")

    wait_ready(driver, extra_sleep=0.8)
    dump_state(driver, "after-modal-antrag-erstellen")


def step_9_shopping_cart(driver):

    log("INFO", "[9] Shopping Cart -> Antragsdaten")

    wait_ready(driver)



    click_xpath(driver,

        "//button[normalize-space()='Antragsdaten' and not(@disabled)]",

        timeout=20,

        label="btn-antragsdaten")



    wait_ready(driver, extra_sleep=0.5)

    dump_state(driver, "after-antragsdaten")



    if try_click_xpath(driver,

            "//button[normalize-space()='Antragen' and not(@disabled)]",

            timeout=6, label="btn-antragen"):

        log("INFO", "'Antragen' geklickt")

        wait_ready(driver, extra_sleep=0.5)

    else:

        log("INFO", "'Antragen' nicht sichtbar -> Flow beendet")


# ============================================================
# STEP 10: ANTRAGSDATEN -> KUNDE -> PFLICHTFELDER -> SPEICHERN
# ============================================================

def step_10_antragsdaten_kundendaten(driver):

    log("INFO", "[10] Antragsdaten -> Kunde öffnen -> Pflichtfelder füllen -> Kundendaten speichern")

    wait_ready(driver)

    # -------------------------------------------------
    # 1) Navigation zu Antragsdaten
    # -------------------------------------------------
    click_xpath(
        driver,
        "//div[contains(@class,'step-name') and normalize-space()='Antragsdaten']",
        label="btn-antragsdaten-step"
    )

    close_ocr_overlay_if_present(driver)
    wait_ready(driver, extra_sleep=0.6)

    # Warten bis Kundenkarte sichtbar
    w(driver, 30).until(
        EC.visibility_of_element_located(
            (By.XPATH, "//section[contains(@class,'customer-card-content')]")
        )
    )

    # -------------------------------------------------
    # 2) Kunde öffnen
    # -------------------------------------------------
    click_xpath(
        driver,
        "//section[contains(@class,'customer-card-content')]"
        "//div[contains(@class,'customer-fullname')]//span",
        label="customer-card"
    )

    close_any_modal_with_x_svg(driver)
    wait_ready(driver, extra_sleep=0.6)

    # Formular geladen?
    w(driver, 30).until(
        EC.presence_of_element_located((By.ID, "birthNames"))
    )

    # =================================================
    # 3) Persönliche Daten
    # =================================================
    fill_id(driver, "birthNames", APPL_BIRTH_NAME)
    fill_id(driver, "placeOfBirth", APPL_PLACE_OF_BIRTH)

    select_dropdown_option_by_id(driver, "nationality", APPL_NATIONALITY)
    select_dropdown_option_by_id(driver, "maritalStatus", APPL_MARITAL_STATUS)
    select_dropdown_option_by_id(driver, "numberOfChildren", APPL_CHILDREN_COUNT)

    fill_id(driver, "landlineNumber", APPL_PHONE)
    fill_id(driver, "email", APPL_EMAIL)

    # =================================================
    # 4) Adresse
    # =================================================
    select_dropdown_option_by_id(driver, "customerCountry", APPL_COUNTRY)

    fill_id(driver, "customerStreet", APPL_STREET)
    fill_id(driver, "customerZip", APPL_ZIP)
    fill_id(driver, "customerCity", APPL_CITY)

    if APPL_RESIDENCE_TYPE_FIRST:
        select_dropdown_first_option_by_id(driver, "residenceType")

    # Wohnhaft seit (JS safe)
    res_since = w(driver, 20).until(
        EC.presence_of_element_located((By.ID, "residingSince"))
    )
    set_input_js(driver, res_since, APPL_RESIDING_SINCE)

    # =================================================
    # 5) Arbeitsverhältnis
    # =================================================
    log("INFO", "Fülle Arbeitsverhältnis ...")

    select_dropdown_option_by_id(driver, "occupation", EMP_OCCUPATION)

    fill_id(driver, "employerName", EMP_EMPLOYER_NAME)
    fill_id(driver, "employedSince", EMP_EMPLOYED_SINCE)

    if EMP_EMPLOYED_UNTIL:
        fill_id(driver, "employedUntil", EMP_EMPLOYED_UNTIL)

    select_dropdown_option_by_id(driver, "employerCountry", EMP_COUNTRY)

    fill_id(driver, "employerStreet", EMP_STREET)
    fill_id(driver, "employerZip", EMP_ZIP)
    fill_id(driver, "employerCity", EMP_CITY)

    # =================================================
    # 6) Einkommen
    # =================================================
    fill_id(driver, "netIncome", APPL_NET_INCOME)
    fill_id(driver, "accommodationCost", APPL_ACCOMMODATION_COST)
    
    # =================================================
    # 6) IBAN
    # =================================================
    fill_id(driver, "iban", IBAN)
    
    wait_ready(driver, extra_sleep=0.6)
    
    select_dropdown_option_by_id(driver, "creditReplacement", "Nein")
    

    # =================================================
    # 7) Legitimierung
    # =================================================
    select_dropdown_option_by_id(driver, "legitimationType", APPL_LEGITIMATION_TYPE)

    fill_id(driver, "identityCardNumber", APPL_ID_NUMBER)
    fill_id(driver, "issuingAuthority", APPL_AUTHORITY)
    fill_id(driver, "issuedDate", APPL_ISSUED_DATE)
    fill_id(driver, "issuedDateUntil", APPL_ISSUED_UNTIL)
  
    wait_ready(driver, extra_sleep=0.8)

    # =================================================
    # 8) Kundendaten speichern
    # =================================================
    wait_ready(driver, extra_sleep=0.6)

    # 🔥 WICHTIG: Form-Commit/Validation triggern (Fokus raus)
    log("INFO", "Trigger Form-Commit (blur/outside click), damit Speichern aktiv wird ...")
    force_form_commit(driver)

    log("INFO", "Warte bis 'Kundendaten speichern' aktiv ist ...")
    save_btn = wait_save_customer_enabled(driver, timeout=120)

    scroll_into_view(driver, save_btn)
    try:
        robust_click(driver, save_btn, label="kundendaten-speichern")
    except Exception:
        driver.execute_script("arguments[0].click();", save_btn)

    log("INFO", "Speichern geklickt -> warte bis zurück auf Antragsdaten ...")

    xp_back = ("//div[contains(@class,'step') and contains(@class,'clickable') and contains(@class,'active')]"
               "[.//div[contains(@class,'step-name') and normalize-space()='Antragsdaten']]")

    w(driver, 120).until(EC.visibility_of_element_located((By.XPATH, xp_back)))

    wait_ready(driver, extra_sleep=0.8)
    dump_state(driver, "after-kundendaten-speichern-back")
    log("INFO", "Kundendaten gespeichert und zurück auf Antragsdaten ✅")
    

    # -------------------------------------------------
    # 9) Warten bis Rücknavigation erfolgt
    # -------------------------------------------------
    log("INFO", "Speichern geklickt -> warte bis zurück auf Antragsdaten ...")

    xp_back = ("//div[contains(@class,'step') and contains(@class,'active')]"
               "[.//div[contains(@class,'step-name') and normalize-space()='Antragsdaten']]")

    w(driver, 90).until(
        EC.visibility_of_element_located((By.XPATH, xp_back))
    )

    wait_ready(driver, extra_sleep=0.8)

    dump_state(driver, "after-kundendaten-speichern")
    log("INFO", "Kundendaten gespeichert und zurück auf Antragsdaten ✅")




# =========================
# RUN
# =========================

def run():

    driver = None
    start = time.time()
    result = False

    try:
        driver = get_driver()
        log("INFO", "=== START FLOW ===")

        steps = [

            ("[1] Login",               lambda: step_1_login(driver)),
            ("[2] Standortauswahl",     lambda: step_2_select_branch_if_needed(driver)),
            ("[3] Finanzierungsrechner",lambda: step_3_open_finanzierungsrechner(driver)),
            ("[4] Fahrzeugsuche",       lambda: step_4_vehicle_search(driver)),
            ("[5] Fahrzeugdetails",     lambda: step_5_vehicle_details(driver)),
            ("[6] Kundendaten",         lambda: step_6_customer_data(driver)),
            ("[7] Produktauswahl",      lambda: step_7_product_select_first(driver)),
            ("[8] Antrag erstellen",    lambda: step_8_create_application(driver)),
            ("[9] Shopping Cart",       lambda: step_9_shopping_cart(driver)),
            ("[10] Antragsdaten",       lambda: step_10_antragsdaten_kundendaten(driver)),

        ]

        for step_label, step_fn in steps:
            log_step_start(step_label)

            step_start_time = time.time()
            step_fn()
            duration = round(time.time() - step_start_time, 2)

            log_step_end(step_label)
            log("INFO", f"{step_label} abgeschlossen in {duration}s")

        screenshot(driver, "success.png")
        total = round(time.time() - start, 2)
        log("INFO", f"✅ FLOW KOMPLETT in {total}s")

        result = True
        return True

    except Exception:

        log("ERROR", "❌ Fehler im Flow:")
        print(traceback.format_exc())

        if driver:
            screenshot(driver, "error.png")
        
        result = False
        return False

    finally:
       if driver:
            if not result:
                time.sleep(1)
                driver.quit()
                log("INFO", "Browser geschlossen (Fehlerfall).")
            else:
                log("INFO", "Browser bleibt offen (Erfolg).")


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
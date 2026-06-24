"""Abre una sola página de homologadas y muestra el body text y estructura DOM."""
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://scienti.minciencias.gov.co/publindex/"
ID = 1301  # cambia este ID por uno que tenga datos (de los que se guardaron)

options = Options()
# Sin headless para ver la página visualmente
# options.add_argument("--headless=new")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

try:
    driver.get(BASE_URL)
    time.sleep(4)
    driver.get(f"{BASE_URL}#/revistasHomologadas/detalle/{ID}")
    time.sleep(5)

    print("=" * 60)
    print("BODY TEXT:")
    print("=" * 60)
    print(driver.find_element(By.TAG_NAME, "body").text[:3000])

    print("\n" + "=" * 60)
    print("TAGS H1/H2/H3/H4/P (primeros 20 de cada uno):")
    print("=" * 60)
    for tag in ["h1", "h2", "h3", "h4", "p"]:
        elems = driver.find_elements(By.TAG_NAME, tag)[:5]
        for e in elems:
            t = e.text.strip()
            if t:
                print(f"  <{tag}>: {t[:120]}")

    print("\n" + "=" * 60)
    print("TABLAS:")
    print("=" * 60)
    for i, tabla in enumerate(driver.find_elements(By.TAG_NAME, "table")):
        ths = [th.text.strip() for th in tabla.find_elements(By.TAG_NAME, "th")]
        tds = [td.text.strip() for td in tabla.find_elements(By.TAG_NAME, "td")[:10]]
        print(f"  Tabla {i}: headers={ths} | celdas={tds}")

    input("\nPresiona Enter para cerrar el navegador...")
finally:
    driver.quit()

"""
Captura las llamadas de red que hace la página de homologadas.
Corre esto UNA vez, muestra las URLs de API que llama Angular,
y ya podemos reemplazar Selenium con requests directamente.
"""
import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

ID = 1329  # uno que sabemos que tiene datos

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")
options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

try:
    driver.get("https://scienti.minciencias.gov.co/publindex/")
    time.sleep(4)
    driver.get(f"https://scienti.minciencias.gov.co/publindex/#/revistasHomologadas/detalle/{ID}")
    time.sleep(2)
    driver.refresh()
    time.sleep(6)

    logs = driver.get_log("performance")
    urls_vistas = set()

    print("\n" + "=" * 70)
    print("TODAS LAS LLAMADAS XHR / FETCH:")
    print("=" * 70)
    for entry in logs:
        try:
            msg = json.loads(entry["message"])["message"]
            method = msg.get("method", "")
            if method not in ("Network.requestWillBeSent", "Network.responseReceived"):
                continue

            params = msg.get("params", {})
            if method == "Network.requestWillBeSent":
                req = params.get("request", {})
                url = req.get("url", "")
                req_type = params.get("type", "")
                if req_type in ("XHR", "Fetch") and url not in urls_vistas:
                    urls_vistas.add(url)
                    print(f"[{req_type}] {url}")
        except Exception:
            pass

    print("\n" + "=" * 70)
    print("FILTRANDO — posibles endpoints de datos:")
    print("=" * 70)
    for url in sorted(urls_vistas):
        if any(k in url.lower() for k in ["homolog", "revista", "detalle", "rest", "api", "scienti"]):
            print(f"  >>> {url}")

finally:
    driver.quit()

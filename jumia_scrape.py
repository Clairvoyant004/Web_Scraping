# scraper.py
import os, time, requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

IMAGE_DIR = "product_images"
os.makedirs(IMAGE_DIR, exist_ok=True)

options = webdriver.ChromeOptions()
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

base_url = "https://www.jumia.com.ng/"
driver.get(base_url)
wait = WebDriverWait(driver, 10)

driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
time.sleep(3)

pagination_links = driver.find_elements(By.CSS_SELECTOR, "a.itm")
page_urls = list(set([link.get_attribute("href") for link in pagination_links if link.get_attribute("href")]))

for url in page_urls:
    category = url[24:].replace("/", "").capitalize()
    driver.get(url)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "article.prd")))

    product_cards = driver.find_elements(By.CSS_SELECTOR, "article.prd")
    for card in product_cards:
        try:
            name = card.find_element(By.CSS_SELECTOR, "h3.name").text.strip()
            price = card.find_element(By.CSS_SELECTOR, "div.prc").text.strip()

            img_el = card.find_element(By.CSS_SELECTOR, "img")
            img_url = img_el.get_attribute("data-src") or img_el.get_attribute("src")

            if not img_url or img_url.startswith("data:image"):
                print(f"Skipped {name} (invalid image URL: {img_url})")
                continue

            try:
                img_data = requests.get(img_url, timeout=10).content
            except Exception as e:
                print(f"Skipped {name} (image download failed: {e})")
                continue

            if not img_data:
                print(f"Skipped {name} (empty image data)")
                continue

            img_name = name.replace(" ", "_").replace("/", "_") + ".jpg"
            img_path = os.path.join(IMAGE_DIR, img_name)

            with open(img_path, "wb") as f:
                f.write(img_data)

            print(f"✅ Saved: {name} ({price})")
        except Exception as e:
            print(f"Error with a product: {e}")
            continue

driver.quit()

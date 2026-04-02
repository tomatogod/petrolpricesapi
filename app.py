from flask import Flask, jsonify
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import re

app = Flask(__name__)

def get_petrol_prices(postcode):
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager(version="114.0.5735.90").install()), options=options)

    try:
        print(f"Fetching prices for postcode: {postcode}")
        driver.get("https://www.petrolprices.com/")
        # Wait for the page to load
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.NAME, "postcode")))
        print("Page loaded, entering postcode")

        # Enter postcode
        postcode_input = driver.find_element(By.NAME, "postcode")
        postcode_input.send_keys(postcode)

        # Submit the form
        submit_button = driver.find_element(By.ID, "search-button")
        submit_button.click()
        print("Form submitted, waiting for results")

        # Wait for results to load
        WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.CLASS_NAME, "station-tile")))
        print("Results loaded")

        page_source = driver.page_source
        print("Page source snippet:", page_source[:2000])

        # Find price elements - adjust selectors based on actual site
        tiles = driver.find_elements(By.CLASS_NAME, "station-tile")
        print(f"Found {len(tiles)} tiles")
        if not tiles:
            # Try alternative selectors
            tiles = driver.find_elements(By.CSS_SELECTOR, "[class*='station']") or driver.find_elements(By.CSS_SELECTOR, "[class*='fuel']")
            print(f"Alternative tiles found: {len(tiles)}")

        prices = []
        for i, tile in enumerate(tiles):
            price_elems = tile.find_elements(By.CLASS_NAME, "price")
            if price_elems:
                price_text = price_elems[0].text.strip()
                print(f"Tile {i}: {price_text}")
                # Extract numeric price, e.g., "£1.50" -> 1.50
                match = re.search(r'£?(\d+\.\d+)', price_text)
                if match:
                    prices.append(float(match.group(1)))

        print(f"Extracted prices: {prices}")
        if prices:
            average = sum(prices) / len(prices)
            return average
        else:
            return None
    except Exception as e:
        print(f"Error: {e}")
        return None
    finally:
        driver.quit()

@app.route('/price/<postcode>')
def get_price(postcode):
    average = get_petrol_prices(postcode)
    if average is not None:
        return jsonify({"average_price": round(average, 2)})
    else:
        return jsonify({"error": "Unable to retrieve prices"}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
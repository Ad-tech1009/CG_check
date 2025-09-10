import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

# The URL of the dynamic website
url = 'https://nitjsr.vercel.app'
filename = 'nitjsr_leaderboard.xlsx'

# --- 1. Setup Selenium WebDriver ---
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)
driver.get(url)

try:
    # --- 2. Scroll to the bottom of the page to load all data ---
    print("Scrolling to load all student data...")
    last_height = driver.execute_script("return document.body.scrollHeight")

    while True:
        # Scroll down to the bottom
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

        # Wait for new content to load
        time.sleep(2)  # Adjust sleep time if your connection is slow

        # Calculate new scroll height and compare with last scroll height
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            print("Reached the bottom of the page.")
            break
        last_height = new_height

    # --- 3. Extract the data from the fully-loaded page ---
    print("Extracting all data from the page...")
    html_content = driver.page_source
    soup = BeautifulSoup(html_content, 'html.parser')

    scraped_data = []
    student_rows = soup.find('tbody').find_all('tr')

    for row in student_rows:
        try:
            cells = row.find_all('td')
            # Extract data from each cell based on its column position
            sl_no = cells[0].text.strip()
            regn_no = cells[1].text.strip()
            name = cells[2].text.strip()
            sgpa = cells[3].text.strip()
            cgpa = cells[4].text.strip()
            rank = cells[6].text.strip() # Index 5 is the "View Details" button

            # Store the extracted data in a dictionary
            student_dict = {
                'Sl No.': sl_no,
                'Registration No': regn_no,
                'Name': name,
                'Last Sem SGPA': sgpa,
                'CGPA': cgpa,
                'Rank': rank
            }
            scraped_data.append(student_dict)
        except IndexError:
            # Skip any malformed rows that don't have enough cells
            print("Skipping a malformed row.")
            continue
    
    print(f"Successfully scraped data for {len(scraped_data)} students.")

    # --- 4. Store the data in an Excel file using pandas ---
    print(f"Saving data to '{filename}'...")
    df = pd.DataFrame(scraped_data)
    df.to_excel(filename, index=False)
    
    print(f"Success! ✅ All data has been saved to '{filename}'")

finally:
    # --- 5. Close the browser ---
    driver.quit()
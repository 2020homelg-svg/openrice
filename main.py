import os
import json
import requests
from bs4 import BeautifulSoup
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime

# --- 設定 ---
SHEET_NAME = "OpenRice_Scraper"  # 你的 Google 試算表名稱
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

def get_google_sheet():
    """驗證並回傳 Google 試算表物件"""
    # 憑證 JSON 字串將透過 GitHub Actions 的環境變數安全傳遞
    creds_json = os.environ.get("GCP_CREDENTIALS")
    creds_dict = json.loads(creds_json)
    
    creds = Credentials.from_service_account_info(creds_dict, scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open(SHEET_NAME)

def scrape_openrice(url, keyword):
    """爬取目標網頁並搜尋關鍵字"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    results = []
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 【重要】此處結構為範例，需根據 OpenRice 實際網頁結構調整
        # 假設食評內容放在 <div class="review-content"> 中
        reviews = soup.find_all('div', class_='review-content') 
        restaurant_name = soup.find('h1').text.strip() if soup.find('h1') else "未知餐廳"

        for review in reviews:
            text = review.text.strip()
            if keyword.lower() in text.lower():
                results.append({
                    "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Restaurant": restaurant_name,
                    "Keyword": keyword,
                    "Message": text,
                    "URL": url
                })
        return results
    except Exception as e:
        print(f"爬取失敗 {url}: {e}")
        return []

def main():
    print("開始執行 OpenRice 關鍵字爬蟲...")
    sheet = get_google_sheet()
    
    # 1. 讀取設定檔 (Config)
    config_worksheet = sheet.worksheet("Config")
    configs = config_worksheet.get_all_records()
    
    results_to_save = []
    
    # 2. 根據設定檔進行爬取
    for row in configs:
        target_url = row.get("Target_URL")
        keyword = row.get("Keyword")
        
        if target_url and keyword:
            print(f"正在檢查 URL: {target_url} 是否含有關鍵字 '{keyword}'...")
            found_items = scrape_openrice(target_url, keyword)
            results_to_save.extend(found_items)
            
    # 3. 儲存結果 (Results)
    if results_to_save:
        results_worksheet = sheet.worksheet("Results")
        # 轉換成 gspread 要求的陣列格式
        rows_to_insert = [[item["Date"], item["Restaurant"], item["Keyword"], item["Message"], item["URL"]] for item in results_to_save]
        results_worksheet.append_rows(rows_to_insert)
        print(f"成功儲存 {len(rows_to_insert)} 筆新資料到 Google 試算表。")
    else:
        print("未發現任何相符的關鍵字。")

if __name__ == "__main__":
    main()

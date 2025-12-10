# -*- coding: utf-8 -*-
"""
WIPO 专利爬虫 - 中芯国际版
适用于 GitHub Codespaces（Linux + Edge 外网）
"""
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# ========== 可改参数 ==========
APPLICANT = "Semiconductor Manufacturing International Corporation"  # 中芯国际英文名
MAX_PAGES = 20                          # 翻页上限（每页 50 条）
OUT_FILE  = "wipo_smic.xlsx"            # 输出文件名
WAIT      = 60                          # 最长等待秒数
RETRY     = 2                           # 超时重试次数
# ===============================

def init_driver():
    """Linux 外网环境：自动下载 EdgeDriver + 无头"""
    opt = Options()
    opt.add_argument("--headless")
    opt.add_argument("--no-sandbox")
    opt.add_argument("--disable-dev-shm-usage")
    opt.add_argument("--disable-gpu")
    opt.add_argument("--window-size=1920,1080")
    return webdriver.Edge(options=opt)

def wait_loading(driver, by, value, timeout=WAIT):
    """带重试的显式等待"""
    for i in range(RETRY):
        try:
            return WebDriverWait(driver, timeout).until(EC.presence_of_element_located((by, value)))
        except TimeoutException:
            print(f"第 {i+1} 次加载失败，刷新重试...")
            driver.refresh()
    raise TimeoutException("网络超时，请检查网络或稍后重试")

def main():
    driver = init_driver()
    all_rows = []

    try:
        print("正在打开 WIPO 高级搜索...")
        driver.get("https://patentscope.wipo.int/search/en/advancedSearch.jsf")
        wait_loading(driver, By.ID, "advancedSearchForm:applicantInput")

        print("正在搜索中芯国际专利...")
        driver.find_element(By.ID, "advancedSearchForm:applicantInput").send_keys(APPLICANT)
        driver.find_element(By.ID, "advancedSearchForm:searchButton").click()
        wait_loading(driver, By.ID, "resultTable")

        for page in range(1, MAX_PAGES + 1):
            print(f"---- 正在抓取第 {page} 页 ----")
            wait_loading(driver, By.CSS_SELECTOR, "#resultTable tr")
            rows = driver.find_elements(By.CSS_SELECTOR, "#resultTable tr")[1:]  # 去表头
            for tr in rows:
                tds = tr.find_elements(By.TAG_NAME, "td")
                if len(tds) < 10:
                    continue
                all_rows.append({
                    "公开号": tds[1].text.strip(),
                    "标题": tds[3].text.strip(),
                    "公开日": tds[5].text.strip(),
                    "IPC": tds[7].text.strip(),
                    "申请人": tds[9].text.strip()
                })

            # 翻页
            next_btn = driver.find_element(By.CLASS_NAME, "next")
            if "ui-state-disabled" in next_btn.get_attribute("class"):
                break
            next_btn.click()
            time.sleep(2)  # 给服务器喘口气
    finally:
        driver.quit()

    # 生成 Excel
    df = pd.DataFrame(all_rows)
    df.to_excel(OUT_FILE, index=False)
    print(f"抓取完成，共 {len(df)} 条，已保存为 {OUT_FILE}")

if __name__ == "__main__":
    main()
import time
import xml.etree.ElementTree as ET
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import os

BASE_URL = "https://finploy.co.uk"
OUTPUT_FILE = "sitemap.xml"
MAX_DEPTH = 3

def init_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--log-level=3" )  # Suppress logs
    service = Service(log_path=os.devnull)
    return webdriver.Chrome(options=chrome_options, service=service)

def selenium_crawl(base_url):
    visited = set()
    to_visit = [(base_url, 0)]
    driver = init_driver()

    while to_visit:
        url, depth = to_visit.pop(0)
        if url in visited or depth > MAX_DEPTH:
            continue
        try:
            print(f"Crawling: {url}")
            driver.get(url)
            time.sleep(1)
            soup = BeautifulSoup(driver.page_source, "html.parser")
            for link in soup.find_all("a", href=True):
                abs_url = urljoin(base_url, link["href"])
                if urlparse(abs_url).netloc == urlparse(base_url).netloc:
                    if abs_url not in visited:
                        to_visit.append((abs_url, depth + 1))
            visited.add(url)
        except Exception as e:
            print(f"Error crawling {url}: {e}")

    driver.quit()
    return visited

def generate_sitemap(urls):
    urlset = ET.Element("urlset")
    urlset.set("xmlns", "http://www.sitemaps.org/schemas/sitemap/0.9")

    for url in sorted(urls):
        url_tag = ET.SubElement(urlset, "url")
        ET.SubElement(url_tag, "loc").text = url

        if url in (BASE_URL, BASE_URL + "/"):
            changefreq, priority = "daily", "1.0"
        elif "/job" in url and "jobs" not in url:
            changefreq, priority = "weekly", "0.6"
        elif "jobs" in url:
            changefreq, priority = "daily", "0.8"
        elif any(x in url for x in ["privacy", "terms", "refund"]):
            changefreq, priority = "yearly", "0.3"
        else:
            changefreq, priority = "monthly", "0.5"

        ET.SubElement(url_tag, "changefreq").text = changefreq
        ET.SubElement(url_tag, "priority").text = priority

    tree = ET.ElementTree(urlset)
    tree.write(OUTPUT_FILE, encoding="utf-8", xml_declaration=True)
    print(f"\n[✅] Sitemap generated: {OUTPUT_FILE}")

if __name__ == "__main__":
    print("[1] Crawling website...")
    urls = selenium_crawl(BASE_URL)
    print(f"\n[ℹ] Total URLs found: {len(urls)}")
    print("[2] Generating sitemap...")
    generate_sitemap(urls)

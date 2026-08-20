from urllib.parse import urlsplit
from bs4 import BeautifulSoup, Tag
from urllib.parse import urljoin
from typing import TypedDict
import requests
import asyncio
import aiohttp

class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

class AsyncCrawler:
    def __init__(self, base_url, max_concurrency=5, max_pages=1):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.session = None
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks = set()
        self.visited_urls = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self


    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False           
            if len(self.visited_urls) >= self.max_pages:
                self.should_stop = True
                print(f"Page crawl limit reached")
                #for task in self.all_tasks:
                 #   task.cancel()
                return False

            if normalized_url not in self.visited_urls:
                self.visited_urls.add(normalized_url)
                return True
            else:
                return False



    async def get_html(self, url):
        try:

            async with self.session.get(url) as response:
                status = response.status
                content_type = response.headers.get("content-type", "")
                if status > 399:
                    return None
                if "text/html" not in content_type:
                    return None
                text = await response.text()
                return text

        except Exception:
            return None

    async def crawl_page(self, url):
        if self.should_stop:
            return
        url_obj = urlsplit(url)
        if url_obj.netloc != self.base_domain:
            return
        
        normalized_url = normalize_url(url)
        
        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return
        print(f"Crawling: {url}")
        async with self.semaphore:

            html = await self.get_html(url)
            if not html:
                return
            page_data = extract_page_data(html,url)
            async with self.lock:
                self.page_data[normalized_url] = page_data

        next_urls = get_urls_from_html(html, self.base_url)
        tasks = []
        for next_url in next_urls:
            task = asyncio.create_task(self.crawl_page(next_url))
            self.all_tasks.add(task)
            tasks.append(task)
        try:    
            await asyncio.gather(*tasks, return_exceptions=True)
            
        finally:
            for task in tasks:
                self.all_tasks.discard(task)

    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data

async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawled:
        page_html = await crawled.crawl()
        return page_html

def normalize_url(input_url):
    parsed_url = urlsplit(input_url)

    return f"{parsed_url.netloc}{parsed_url.path.rstrip("/")}"

def get_heading_from_html(html: str) -> str:
    parsed_html = BeautifulSoup(html, 'html.parser')

    h1_raw = parsed_html.find("h1")
    h2_raw = parsed_html.find("h2")
   
    if h1_raw:
        h1 = h1_raw.get_text(strip=True)
        return h1

    elif h2_raw:
        h2 = h2_raw.get_text(strip=True)
        return h2 
    
    else: return ("")

def get_first_paragraph_from_html(html: str) -> str:
    parsed_html = BeautifulSoup(html, 'html.parser')

    main_tag = parsed_html.find("main")
    
    if main_tag:
        p_tag = main_tag.find("p")
    else:
        p_tag = parsed_html.find("p")

    if p_tag:
        return p_tag.get_text(strip=True)

    else:
        return ("")

def get_urls_from_html(html, base_url):
    parsed_html = BeautifulSoup(html, 'html.parser')
    anchors = parsed_html.find_all("a")
    urls = []
    for anchor in anchors:
        href = anchor.get("href")
        if href:
            link = urljoin(base_url, href)
            urls.append(link)
    return urls        



def get_images_from_html(html, base_url):    
    parsed_html = BeautifulSoup(html, 'html.parser')
    imgs = parsed_html.find_all("img")
    urls = []
    for img in imgs:
        src = img.get("src")
        if src:
            link = urljoin(base_url, src)
            urls.append(link)
    return urls     


def extract_page_data(html: str, page_url: str):
    url = page_url
    heading = get_heading_from_html(html)
    paragraph = get_first_paragraph_from_html(html)
    urls = get_urls_from_html(html, page_url)
    images = get_images_from_html(html, page_url)

    page_data = {
        "url" : url,
        "heading" : heading, 
        "first_paragraph" : paragraph,
        "outgoing_links" : urls,
        "image_urls" : images,
    }

    return page_data


def get_html(url):
    try:
        page = requests.get(url, headers={"User-Agent": "Bootcrawler/1.0"})
        page.raise_for_status()
    except Exception:
        raise
        
    content_type = page.headers.get("content-type", "")
    if not content_type.startswith("text/html"):
        raise Exception("Incorrect Content Type")
    
    return page.text    

def crawl_page(base_url, current_url=None, page_data=None):
    if current_url is None:
        current_url = base_url
    if page_data is None:
        page_data = {}
    base_url_obj = urlsplit(base_url)
    current_url_obj = urlsplit(current_url)
    if current_url_obj.netloc != base_url_obj.netloc:
        return page_data
    normalized_url = normalize_url(current_url)
    if normalized_url in page_data:
        return page_data
    try:
        html = get_html(current_url)
    except Exception as e:
        print(f"Error fetching {current_url}: {e}")
        return page_data
    print(f"Crawling: {current_url}")
    extracted_page_data = extract_page_data(html, current_url)
    page_data[normalized_url] = extracted_page_data
    url_list = get_urls_from_html(html, current_url)

    for url in url_list:
        page_data = crawl_page(base_url, url, page_data)
        
    return page_data



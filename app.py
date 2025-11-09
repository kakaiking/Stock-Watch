from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, parse_qs
import html
from datetime import datetime
from dateutil import parser
from concurrent.futures import ThreadPoolExecutor
import time
import threading

# --- CONFIGURATION ---
HOST = 'localhost'
PORT = 8000
CACHE_EXPIRATION_SECONDS = 15 * 60
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36'

# --- REFINED & VERIFIED SOURCE LIST ---
# This list has been pruned based on the errors in your log.
# Removed sources that consistently returned HTTP or Parse errors to improve speed and reliability.
NEWS_FEEDS = {
    "The Standard (Biz)": "https://www.standardmedia.co.ke/rss/business.php",
    "Capital FM (Biz)": "https://www.capitalfm.co.ke/business/rss",
    "The Kenyan Wall Street": "https://kenyanwallstreet.com/feed/", # Often works, but can be flaky. Kept for now.
    "Soko Directory": "https://sokodirectory.com/feed/",
    "Business Today Kenya": "https://businesstoday.co.ke/feed/",
    "TechTrendsKE": "https://techtrendske.co.ke/feed/",
    "Disrupt Africa": "https://disrupt-africa.com/feed/",
    # Removed: Business Daily, Nation, Quartz (Frequent HTTP 403 Errors)
    # Removed: Techweez (Frequent Parse Errors - invalid feed format)
    # Removed: FinTech Futures (Frequent HTTP 403 Errors)
}

# --- CACHING INFRASTRUCTURE ---
general_news_cache = {"data": [], "last_updated": 0}
company_news_cache = {}
cache_lock = threading.Lock()


def fetch_and_parse_feed(session, url, source_name, is_google_search=False):
    """(Hardened) Fetches a single RSS feed with more specific error handling."""
    articles = []
    try:
        response = session.get(url, timeout=10)
        # This will raise an HTTPError for 4xx/5xx responses
        response.raise_for_status()
        
        # Guard against empty responses that would cause a ParseError
        if not response.content:
            print(f"--> [WARN] {source_name}: Feed was empty.")
            return []

        root = ET.fromstring(response.content)
        for item in root.findall('.//item'):
            pub_date_str = item.find('pubDate').text if item.find('pubDate') is not None else None
            display_date = "Unknown"
            if pub_date_str:
                try:
                    pub_date = parser.parse(pub_date_str, fuzzy=True)
                    display_date = f"{pub_date.strftime('%d-%b-%Y')}"
                except (parser.ParserError, TypeError):
                    display_date = pub_date_str.split(' ')[0] if pub_date_str else "Unknown"

            source = source_name
            if is_google_search and item.find('source') is not None:
                source = item.find('source').text

            articles.append({
                'title': html.unescape(item.find('title').text or "No Title"),
                'link': item.find('link').text or "#",
                'source': html.unescape(source),
                'display_date': display_date,
                'pubDate': pub_date_str
            })
            
    # Specific exception for network/HTTP issues
    except requests.exceptions.RequestException as e:
        status = e.response.status_code if e.response else "N/A"
        print(f"--> [FAIL] {source_name}: Could not fetch. Status: {status}, Error: {type(e).__name__}")
    # Specific exception for bad XML
    except ET.ParseError:
        print(f"--> [FAIL] {source_name}: Could not parse. Content is likely not valid XML.")
    # Catch any other unexpected errors
    except Exception as e:
        print(f"--> [FAIL] {source_name}: An unexpected error occurred: {e}")
        
    return articles

def get_aggregated_news(search_term):
    """(No changes) Aggregates news for a specific company search."""
    all_articles = []
    seen_links = set()
    with requests.Session() as session:
        session.headers.update({'User-Agent': USER_AGENT})
        fetch_tasks = []
        query = f'"{search_term}" when:1y'
        google_feed_url = f"https://news.google.com/rss/search?q={query}&hl=en-KE&gl=KE&ceid=KE:en"
        fetch_tasks.append({'url': google_feed_url, 'name': 'Google News', 'is_google_search': True})
        for name, url in NEWS_FEEDS.items():
            fetch_tasks.append({'url': url, 'name': name, 'is_google_search': False})

        with ThreadPoolExecutor(max_workers=len(fetch_tasks)) as executor:
            future_to_articles = {executor.submit(fetch_and_parse_feed, session, t['url'], t['name'], t.get('is_google_search', False)): t for t in fetch_tasks}
            for future in future_to_articles:
                articles_from_feed = future.result()
                task_info = future_to_articles[future]
                for article in articles_from_feed:
                    if not task_info.get('is_google_search', False) and search_term.lower() not in article['title'].lower():
                        continue
                    if article['link'] not in seen_links:
                        all_articles.append(article)
                        seen_links.add(article['link'])
    return all_articles

def get_general_business_news():
    """(No changes) Aggregates all news from our curated feeds."""
    all_articles = []
    seen_links = set()
    with requests.Session() as session:
        session.headers.update({'User-Agent': USER_AGENT})
        tasks = [{'url': url, 'name': name} for name, url in NEWS_FEEDS.items()]
        with ThreadPoolExecutor(max_workers=len(tasks)) as executor:
            future_to_articles = {executor.submit(fetch_and_parse_feed, session, t['url'], t['name']): t for t in tasks}
            for future in future_to_articles:
                articles_from_feed = future.result()
                for article in articles_from_feed:
                    if article['link'] not in seen_links:
                        all_articles.append(article)
                        seen_links.add(article['link'])
    return all_articles

def update_general_cache():
    """A dedicated function to fetch general news and update the cache."""
    print("\n[CACHE] Updating general business news cache...")
    articles = get_general_business_news()
    with cache_lock:
        general_news_cache["data"] = articles
        general_news_cache["last_updated"] = time.time()
    print(f"[CACHE] General news cache updated with {len(articles)} articles.")

def background_cache_updater():
    """The target function for the background thread."""
    while True:
        # Wait for the full cache duration before the *next* update
        time.sleep(CACHE_EXPIRATION_SECONDS)
        update_general_cache()

class NewsServer(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        if parsed_path.path == '/getnews':
            #...(No changes needed in this part of the code)...
            params = parse_qs(parsed_path.query)
            company = params.get('company', [None])[0]
            force_refresh = params.get('force', ['false'])[0].lower() == 'true'

            articles = []
            cache_hit = False
            current_time = time.time()

            if company == 'all':
                is_cache_valid = (current_time - general_news_cache['last_updated']) < CACHE_EXPIRATION_SECONDS
                if not force_refresh and is_cache_valid and general_news_cache['data']:
                    articles = general_news_cache['data']
                    cache_hit = True
                else:
                    print(f"\n[LIVE FETCH] Reason: {'Forced by user' if force_refresh else 'Cache expired/empty'}.")
                    articles = get_general_business_news()
                    with cache_lock:
                        general_news_cache['data'] = articles
                        general_news_cache['last_updated'] = current_time
            else:
                company_cache = company_news_cache.get(company)
                is_cache_valid = company_cache and (current_time - company_cache['last_updated']) < CACHE_EXPIRATION_SECONDS
                if not force_refresh and is_cache_valid:
                    articles = company_cache['data']
                    cache_hit = True
                else:
                    print(f"\n[LIVE FETCH] Reason: {'Forced by user' if force_refresh else 'Cache miss/expired'}.")
                    articles = get_aggregated_news(company)
                    with cache_lock:
                         company_news_cache[company] = {"data": articles, "last_updated": current_time}
            
            status_message = "from cache" if cache_hit else "via live fetch"
            print(f"--> [SUCCESS] Found {len(articles)} unique articles {status_message}.")

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(articles).encode('utf-8'))

        elif parsed_path.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            try:
                with open('index.html', 'rb') as f:
                    self.wfile.write(f.read())
            except FileNotFoundError:
                self.wfile.write(b"<h1>Error: index.html not found.</h1>")
        else:
            self.send_error(404, "File Not Found")

if __name__ == '__main__':
    print(f"Starting server on http://{HOST}:{PORT}")
    print(f"Now monitoring {len(NEWS_FEEDS)} curated sources + Google News.")
    
    # --- CLEANER STARTUP ---
    # 1. Perform the first cache update immediately and block until it's done.
    update_general_cache()
    
    # 2. Start the background thread for all subsequent updates.
    cache_thread = threading.Thread(target=background_cache_updater, daemon=True)
    cache_thread.start()
    print(f"[CACHE] Background updates will occur every {CACHE_EXPIRATION_SECONDS / 60:.0f} minutes.")
    
    print(f"\nServer ready. Open your web browser to http://localhost:{PORT}")
    print("Press Ctrl+C to stop the server.")

    server = HTTPServer((HOST, PORT), NewsServer)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

    server.server_close()
    print("\nServer stopped.")
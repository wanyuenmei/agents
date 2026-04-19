import json
import requests
import yfinance as yf
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


def get_stock_data(ticker: str) -> dict:
    stock = yf.Ticker(ticker.upper())
    info = stock.info
    return {
        "ticker": ticker.upper(),
        "name": info.get("longName", "N/A"),
        "sector": info.get("sector", "N/A"),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "52w_high": info.get("fiftyTwoWeekHigh"),
        "52w_low": info.get("fiftyTwoWeekLow"),
        "dividend_yield": info.get("dividendYield"),
        "revenue_growth": info.get("revenueGrowth"),
        "profit_margins": info.get("profitMargins"),
        "description": (info.get("longBusinessSummary") or "")[:500],
    }


def search_news(query: str) -> list[dict]:
    with DDGS() as ddgs:
        results = list(ddgs.news(query, max_results=5))
    return [
        {"title": r["title"], "url": r["url"], "snippet": r["body"], "date": r.get("date")}
        for r in results
    ]


def read_page(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        return f"Error fetching page: {e}"
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = " ".join(soup.get_text(separator=" ").split())
    return text[:3000]


def dispatch_tool(name: str, inputs: dict) -> str:
    if name == "get_stock_data":
        result = get_stock_data(**inputs)
    elif name == "search_news":
        result = search_news(**inputs)
    elif name == "read_page":
        result = read_page(**inputs)
    else:
        result = {"error": f"Unknown tool: {name}"}
    return json.dumps(result)


TOOL_DEFINITIONS = [
    {
        "name": "get_stock_data",
        "description": "Fetch live stock data for a ticker symbol: price, P/E, market cap, 52-week range, sector, and a short business description.",
        "input_schema": {
            "type": "object",
            "properties": {
                "ticker": {"type": "string", "description": "Stock ticker symbol, e.g. NVDA, AAPL, TSLA"}
            },
            "required": ["ticker"],
        },
    },
    {
        "name": "search_news",
        "description": "Search for recent news articles about a company or topic. Returns titles, URLs, snippets, and dates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query, e.g. 'Nvidia earnings 2025'"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "read_page",
        "description": "Fetch and read the text content of a web page URL. Use this to get full article details after searching.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "The full URL of the page to read"}
            },
            "required": ["url"],
        },
    },
]

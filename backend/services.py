import os
import json
import httpx
from bs4 import BeautifulSoup

user_store = {}
cart_store = {}
order_store = {}

CATEGORY_GRADIENTS = {
    "Electronics": "linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%)",
    "Audio": "linear-gradient(135deg, #2d1b00 0%, #462a00 50%, #633d00 100%)",
    "Wearables": "linear-gradient(135deg, #0d2b2b 0%, #134040 50%, #1a5555 100%)",
    "Home": "linear-gradient(135deg, #1b2d1b 0%, #234023 50%, #2d552d 100%)",
    "Furniture": "linear-gradient(135deg, #2d2420 0%, #3d3028 50%, #4d3c30 100%)",
    "Photography": "linear-gradient(135deg, #2d1b1b 0%, #401313 50%, #550f0f 100%)",
    "Fashion": "linear-gradient(135deg, #2b1a2d 0%, #3d1340 50%, #550f55 100%)",
    "Gaming": "linear-gradient(135deg, #0d1a2d 0%, #132540 50%, #0f3055 100%)",
}


class AIService:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.model = "gemini-2.0-flash"
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    async def get_recommendations(self, query: str, budget: float, preferences: list):
        prompt = self._build_prompt(query, budget, preferences)

        if not self.api_key:
            return await search_products(query, budget)

        try:
            url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
            payload = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
            }
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text.startswith("```"):
                    text = text.split("\n", 1)[1].rsplit("```", 1)[0]
                return json.loads(text)
        except Exception:
            return await search_products(query, budget)

    def _build_prompt(self, query, budget, preferences):
        prefs = ", ".join(preferences) if preferences else "None specified"
        return f"""ROLE: You are AURUM, an intelligent luxury eCommerce recommendation engine.
TASK: Recommend products based on the user's query, budget, and preferences.
CONSTRAINTS: Return ONLY valid JSON. No markdown, no explanation outside JSON.
OUTPUT SCHEMA:
{{
  "recommendations": [
    {{
      "product": "specific product name",
      "price_range": "$X - $Y",
      "reason": "1-2 sentence justification",
      "confidence": 0.0,
      "category": "category name",
      "brand": "brand name"
    }}
  ]
}}

USER QUERY: {query}
BUDGET: ${budget}
PREFERENCES: {prefs}

Provide 3-5 specific, thoughtful recommendations with real product names and brands. Each reason should explain why this product uniquely fits the user's needs."""

    def _fallback(self, query, budget, preferences):
        return _fallback_static(query, budget)


ai_service = AIService()

async def search_products(query: str, budget: float):
    """
    Performs a web search for products matching the query and budget.
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Using a generic search engine, can be replaced with a specific shopping API
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}+for+sale"
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            response = await client.get(search_url, headers=headers)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')
            
            # This is a simplified parser and will need to be adapted for the specific
            # structure of the search results page. This is a placeholder for a more
            # robust scraping or API integration.
            results = []
            for g in soup.find_all('div', class_='g'):
                title_element = g.find('h3')
                link_element = g.find('a')
                price_element = g.find(string=lambda text: text and '$' in text)

                if title_element and link_element:
                    title = title_element.text
                    # A simple filter to avoid non-product results
                    if "review" in title.lower() or "vs" in title.lower():
                        continue

                    price_range = "N/A"
                    if price_element:
                        price_range = price_element.strip()

                    # Simple price filtering
                    try:
                        price_value = float(price_range.split('-')[0].replace('$', '').replace(',', '').strip())
                        if price_value > budget:
                            continue
                    except (ValueError, IndexError):
                        pass # No price found or couldn't parse

                    results.append({
                        "product": title,
                        "price_range": price_range,
                        "reason": "Found through web search.",
                        "confidence": 0.75, # Confidence is subjective here
                        "category": "Varies",
                        "brand": "Varies"
                    })
                    if len(results) >= 5:
                        break
            return {"recommendations": results} if results else _fallback_static(query, budget)
    except Exception as e:
        print(f"Web search failed: {e}")
        return _fallback_static(query, budget)

def _fallback_static(query, budget):
    # The original fallback logic as a final resort
    q = query.lower()
    catalog = {
        "phone": [
            {"product": "iPhone 15 Pro", "price_range": "$999 - $1199", "reason": "Apple's flagship with A17 Pro chip and titanium design delivers premium mobile performance with industry-leading cameras.", "confidence": 0.92, "category": "Electronics", "brand": "Apple"},
            {"product": "Samsung Galaxy S24 Ultra", "price_range": "$1199 - $1419", "reason": "Samsung's pinnacle device with built-in S Pen and Galaxy AI features for the ultimate productivity phone.", "confidence": 0.88, "category": "Electronics", "brand": "Samsung"},
            {"product": "Google Pixel 8 Pro", "price_range": "$899 - $999", "reason": "Best-in-class computational photography with pure Android and seven years of updates at a competitive price.", "confidence": 0.85, "category": "Electronics", "brand": "Google"},
        ],
        "laptop": [
            {"product": "MacBook Pro 16\" M3 Max", "price_range": "$2499 - $3499", "reason": "Unmatched performance for creative professionals with the stunning Liquid Retina XDR display and all-day battery.", "confidence": 0.94, "category": "Electronics", "brand": "Apple"},
            {"product": "Dell XPS 15 9530", "price_range": "$1299 - $1999", "reason": "Premium Windows ultrabook with InfinityEdge OLED display and excellent build quality for versatile workflows.", "confidence": 0.87, "category": "Electronics", "brand": "Dell"},
            {"product": "ThinkPad X1 Carbon Gen 11", "price_range": "$1449 - $2199", "reason": "Legendary business laptop with the best keyboard in class and enterprise-grade security features.", "confidence": 0.85, "category": "Electronics", "brand": "Lenovo"},
        ],
    }
    match_order = [
        (["headphone", "earbuds", "earphone", "audio", "noise cancel"], "headphone"),
        (["laptop", "notebook", "macbook", "computer"], "laptop"),
        (["camera", "photography", "mirrorless", "dslr"], "camera"),
        (["watch", "smartwatch", "wearable", "fitness track"], "watch"),
        (["phone", "smartphone", "mobile", "iphone", "android"], "phone"),
    ]
    matched_key = None
    for keywords, catalog_key in match_order:
        if any(kw in q for kw in keywords):
            matched_key = catalog_key
            break
    
    matched = catalog.get(matched_key, [])
    
    if not matched:
        matched = [
            {"product": "Apple Watch Ultra 2", "price_range": "$799 - $899", "reason": "Ultimate smartwatch combining fitness tracking, adventure features, and titanium construction.", "confidence": 0.88, "category": "Wearables", "brand": "Apple"},
            {"product": "Dyson V15 Detect Absolute", "price_range": "$649 - $749", "reason": "Revolutionary cleaning with laser dust detection and LCD screen showing particle counts.", "confidence": 0.84, "category": "Home", "brand": "Dyson"},
        ]

    filtered = [r for r in matched if (float(r["price_range"].split('-')[0].replace('$', '').replace(',', '').strip()) <= budget * 1.3)]
    return {"recommendations": filtered if filtered else matched[:1]}

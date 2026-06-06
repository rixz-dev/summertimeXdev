import requests

HN_BASE = "https://hacker-news.firebaseio.com/v0"


def fetch_news(api_key: str = '', count: int = 5) -> list[dict]:
    """NewsAPI if key provided, else Hacker News (always free)."""
    if api_key and api_key not in ('', 'YOUR_NEWSAPI_KEY'):
        result = _fetch_newsapi(api_key, count)
        if result:
            return result
    return _fetch_hn(count)


def _fetch_newsapi(api_key: str, count: int) -> list[dict]:
    try:
        res = requests.get(
            'https://newsapi.org/v2/top-headlines',
            params={'country': 'id', 'pageSize': count, 'apiKey': api_key},
            timeout=10,
        )
        res.raise_for_status()
        data = res.json()
        return [
            {
                'title': a.get('title') or 'No title',
                'source': a['source']['name'],
                'url': a.get('url', ''),
            }
            for a in data.get('articles', [])[:count]
            if a.get('title') and '[Removed]' not in a.get('title', '')
        ]
    except Exception:
        return []


def _fetch_hn(count: int) -> list[dict]:
    try:
        res = requests.get(f"{HN_BASE}/topstories.json", timeout=10)
        ids = res.json()[:count]

        articles = []
        for sid in ids:
            try:
                s = requests.get(f"{HN_BASE}/item/{sid}.json", timeout=5).json()
                if s and s.get('title'):
                    articles.append({
                        'title': s['title'],
                        'source': 'Hacker News',
                        'url': s.get('url', f"https://news.ycombinator.com/item?id={sid}"),
                    })
            except Exception:
                continue
        return articles or [{'title': 'No news available', 'source': '-', 'url': ''}]
    except Exception as e:
        return [{'title': f'News unavailable: {str(e)[:40]}', 'source': '-', 'url': ''}]

import requests


def _parse_wttr(data: dict) -> dict:
    """Shared parser for wttr.in j1 response."""
    c  = data['current_condition'][0]
    na = data['nearest_area'][0]
    return {
        'success':    True,
        'city':       f"{na['areaName'][0]['value']}, {na['country'][0]['value']}",
        'temp_c':     c['temp_C'],
        'feels_like': c['FeelsLikeC'],
        'desc':       c['weatherDesc'][0]['value'],
        'humidity':   c['humidity'],
        'wind':       c['windspeedKmph'],
        'uv':         c.get('uvIndex', 'N/A'),
        'vis':        c.get('visibility', 'N/A'),
        'cloud':      c.get('cloudcover', 'N/A'),
        'pressure':   c.get('pressure', 'N/A'),
    }


def _wttr_request(url: str) -> dict:
    """Shared request handler for wttr.in."""
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        return _parse_wttr(res.json())
    except requests.Timeout:
        return {'success': False, 'error': 'Timeout'}
    except requests.HTTPError as e:
        return {'success': False, 'error': f'HTTP {e.response.status_code}'}
    except Exception as e:
        return {'success': False, 'error': str(e)[:60]}


def fetch_weather(city: str) -> dict:
    """Fetch weather for a specific city from wttr.in. No API key needed."""
    return _wttr_request(f"https://wttr.in/{city.replace(' ', '+')}?format=j1")


def fetch_weather_auto() -> dict:
    """Fetch weather auto-detected from public IP via wttr.in. No city config needed."""
    return _wttr_request('https://wttr.in/?format=j1')

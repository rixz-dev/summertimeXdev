import subprocess
import requests


def get_ip_info() -> dict:
    """Public IP + geo info via ipinfo.io (free, no key)."""
    try:
        res = requests.get('https://ipinfo.io/json', timeout=8)
        res.raise_for_status()
        d = res.json()
        return {
            'success': True,
            'ip': d.get('ip', 'N/A'),
            'city': d.get('city', 'N/A'),
            'region': d.get('region', 'N/A'),
            'country': d.get('country', 'N/A'),
            'org': d.get('org', 'N/A'),
            'timezone': d.get('timezone', 'N/A'),
        }
    except Exception as e:
        return {'success': False, 'error': str(e)[:50], 'ip': 'N/A'}


def get_ping(host: str = '8.8.8.8', count: int = 3) -> dict:
    """Ping host and parse avg latency. Handles both Linux/Android variants."""
    try:
        result = subprocess.run(
            ['ping', '-c', str(count), '-W', '2', host],
            capture_output=True, text=True, timeout=12,
        )
        output = result.stdout

        for line in output.split('\n'):
            # Standard Linux: rtt min/avg/max/mdev = 12.1/13.2/14.5/1.0 ms
            if ('avg' in line or 'rtt' in line) and '/' in line:
                parts = line.split('=')[-1].strip().split('/')
                if len(parts) >= 3:
                    return {
                        'success': True,
                        'host': host,
                        'min': parts[0].strip(),
                        'avg': parts[1].strip(),
                        'max': parts[2].strip(),
                    }

        # Fallback: check if ping at least succeeded
        if result.returncode == 0:
            return {'success': True, 'host': host, 'min': '?', 'avg': '?', 'max': '?'}

        return {'success': False, 'host': host, 'error': 'Unreachable'}

    except subprocess.TimeoutExpired:
        return {'success': False, 'host': host, 'error': 'Timeout'}
    except FileNotFoundError:
        return {'success': False, 'host': host, 'error': 'ping not found'}
    except Exception as e:
        return {'success': False, 'host': host, 'error': str(e)[:40]}

import requests

_HEADERS = {
    'Accept': 'application/vnd.github.v3+json',
    'User-Agent': 'summertimeXdev/1.0',
}


def fetch_github_stats(username: str) -> dict:
    """Public GitHub stats. No token = 60 req/hr (enough for personal use)."""
    if not username:
        return {'success': False, 'error': 'No username configured'}

    try:
        # User profile
        user_res = requests.get(
            f"https://api.github.com/users/{username}",
            headers=_HEADERS, timeout=10,
        )
        if user_res.status_code == 404:
            return {'success': False, 'error': f'User @{username} not found'}
        if user_res.status_code == 403:
            return {'success': False, 'error': 'GitHub rate limit hit. Try again in ~1hr.'}
        user_res.raise_for_status()
        user = user_res.json()

        # Recent repos (sorted by last update)
        repos_res = requests.get(
            f"https://api.github.com/users/{username}/repos",
            params={'sort': 'updated', 'per_page': 5},
            headers=_HEADERS, timeout=10,
        )
        repos = repos_res.json() if repos_res.ok else []

        # Public events for recent commits
        events_res = requests.get(
            f"https://api.github.com/users/{username}/events/public",
            params={'per_page': 10},
            headers=_HEADERS, timeout=10,
        )
        events = events_res.json() if events_res.ok else []

        recent_commits: list[dict] = []
        for event in events:
            if not isinstance(event, dict):
                continue
            if event.get('type') == 'PushEvent':
                repo_name = event.get('repo', {}).get('name', '?')
                for commit in event.get('payload', {}).get('commits', [])[:2]:
                    msg = commit.get('message', '').split('\n')[0][:55]
                    recent_commits.append({'repo': repo_name, 'message': msg})
            if len(recent_commits) >= 4:
                break

        return {
            'success': True,
            'username': username,
            'name': user.get('name') or username,
            'bio': (user.get('bio') or '')[:80],
            'public_repos': user.get('public_repos', 0),
            'followers': user.get('followers', 0),
            'following': user.get('following', 0),
            'recent_repos': [
                {
                    'name': r['name'],
                    'language': r.get('language') or 'N/A',
                    'stars': r.get('stargazers_count', 0),
                    'updated': r['updated_at'][:10],
                }
                for r in repos[:5]
                if isinstance(r, dict)
            ],
            'recent_commits': recent_commits,
        }

    except requests.Timeout:
        return {'success': False, 'error': 'Request timeout'}
    except Exception as e:
        return {'success': False, 'error': str(e)[:60]}

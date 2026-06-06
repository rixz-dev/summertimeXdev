# summertimeXdev v1.0
**by ANERS / rixz-dev** — Python x Node.js — Termux native

Hot tools for hot days.

---

## Features (15)

| # | Feature | Key |
|---|---------|-----|
| 1 | Weather (wttr.in, no key) | Dashboard |
| 2 | News feed (HN + optional NewsAPI) | Dashboard / N |
| 3 | CPU monitor (live) | Dashboard |
| 4 | RAM monitor (live) | Dashboard |
| 5 | Disk monitor (live) | Dashboard |
| 6 | Battery monitor (live) | Dashboard |
| 7 | Heat task burner (INFERNO/HOT/WARM/CHILL) | T |
| 8 | Quick notes with tags | O |
| 9 | Public IP + geo info | I |
| 10 | Network ping | I |
| 11 | Pomodoro timer (live display) | P |
| 12 | GitHub public stats | G |
| 13 | Dev quote rotator (25 quotes) | Dashboard |
| 14 | Auto MP3 player (Node.js daemon) | Auto on start |
| 15 | Settings (city, API keys, intervals) | S |

---

## Install (Termux)

```bash
bash install.sh
```

Manual:
```bash
pip install rich psutil requests --break-system-packages
pkg install nodejs mpv   # optional: for music
```

---

## Run

```bash
python main.py
```

---

## Music

Drop `.mp3` files into the `music/` folder.  
On startup, the daemon auto-detects: `termux-media-player` → `mpv` → `ffplay` → `aplay`.

---

## Config

Edit `config.json` or use `[S]ettings` in-app:

```json
{
  "city": "Jakarta",
  "news_api_key": "",
  "github_username": "rixz-dev",
  "refresh_interval": 30,
  "pomodoro_work": 25,
  "pomodoro_break": 5
}
```

`news_api_key` — optional, from newsapi.org (free tier). Leave empty to use Hacker News.

---

## Navigation

```
[W] Weather    [N] News      [T] Tasks    [P] Pomodoro
[G] GitHub     [I] IP/Ping   [O] Notes    [S] Settings
[R] Refresh    [Q] Quit
```

---

## Stack

- Python: `rich` `psutil` `requests`
- Node.js: music daemon (zero npm deps, built-ins only)
- APIs: wttr.in · Hacker News · ipinfo.io · newsapi.org (opt) · github.com

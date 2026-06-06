#!/usr/bin/env python3
"""
summertimeXdev v1.0
by ANERS / rixz-dev
Python x Node.js — 15 features — orange theme — Termux native
"""

import os
import sys
import json
import time
import threading
import subprocess
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich.table import Table
from rich.live import Live
from rich.rule import Rule
from rich.align import Align
from rich import box
from rich.progress import Progress, BarColumn, TextColumn, SpinnerColumn

# ── resolve project root so imports work from any cwd
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from modules.weather      import fetch_weather, fetch_weather_auto
from modules.news         import fetch_news
from modules.system       import get_system_info, make_bar, prime_cpu
from modules.tasks        import TaskManager, HEAT_LEVELS
from modules.notes        import NoteManager
from modules.network      import get_ip_info, get_ping
from modules.quotes       import get_random_quote
from modules.pomodoro     import PomodoroTimer
from modules.github_stats import fetch_github_stats

# ── paths
CONFIG_PATH = BASE / 'config.json'
DATA_DIR    = BASE / 'data'
MUSIC_DIR   = BASE / 'music'
DATA_DIR.mkdir(exist_ok=True)
MUSIC_DIR.mkdir(exist_ok=True)

# ── orange theme palette
O1 = '#FF6B00'   # primary orange
O2 = '#FFB347'   # peach / light orange
O3 = '#FF5200'   # deep orange (borders)
CR = '#FFFAF0'   # cream (body text)
DM = '#8B6914'   # dim amber (secondary text)
RD = '#FF2200'   # red-orange (danger / INFERNO)
BL = '#87CEEB'   # sky blue (CHILL / break mode)
GN = '#7FFF6E'   # green (done / success)

HEAT_COLORS = {'INFERNO': RD, 'HOT': O1, 'WARM': '#FFD700', 'CHILL': BL}

console = Console()

# ── shared mutable state
_cache: dict = {
    'weather': None, 'news': [], 'ip': None,
    'ping': None, 'quote': ('...', '...'),
    'last_refresh': 0.0,
}
_music_proc: list = [None]   # list so it's mutable inside closures


# ══════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════

def load_config() -> dict:
    default = {
        'city': 'Jakarta',
        'news_api_key': '',
        'github_username': 'rixz-dev',
        'refresh_interval': 30,
        'pomodoro_work': 25,
        'pomodoro_break': 5,
    }
    if not CONFIG_PATH.exists():
        CONFIG_PATH.write_text(json.dumps(default, indent=2))
        return default
    try:
        saved = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
        return {**default, **saved}
    except Exception:
        return default


def save_config(cfg: dict):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding='utf-8')


# ══════════════════════════════════════════════════════════
# MUSIC DAEMON (Node.js)
# ══════════════════════════════════════════════════════════

def start_music() -> bool:
    js = BASE / 'music.js'
    if not js.exists():
        return False
    if not list(MUSIC_DIR.glob('*.mp3')):
        return False
    try:
        proc = subprocess.Popen(
            ['node', str(js), str(MUSIC_DIR)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _music_proc[0] = proc
        return True
    except FileNotFoundError:
        return False


def stop_music():
    p = _music_proc[0]
    if p and p.poll() is None:
        p.terminate()


# ══════════════════════════════════════════════════════════
# CACHE REFRESH (slow APIs — runs in background thread)
# ══════════════════════════════════════════════════════════

def refresh_cache(cfg: dict):
    _cache['weather'] = fetch_weather_auto()
    _cache['news']    = fetch_news(cfg.get('news_api_key', ''), count=5)
    _cache['ip']      = get_ip_info()
    _cache['ping']    = get_ping()
    _cache['quote']   = get_random_quote()
    _cache['last_refresh'] = time.time()


def refresh_bg(cfg: dict):
    threading.Thread(target=refresh_cache, args=(cfg,), daemon=True).start()


# ══════════════════════════════════════════════════════════
# PANEL BUILDERS
# ══════════════════════════════════════════════════════════

def make_header() -> Panel:
    t = Text(justify='center')
    t.append('\n  summertime', style=f'bold {O1}')
    t.append('X', style='bold white')
    t.append('dev', style=f'bold {O2}')
    t.append('  ◈  v1.0  ◈  ANERS\n', style=f'dim {DM}')
    return Panel(t, box=box.HEAVY, style=O3, padding=(0, 2))


def make_weather_panel() -> Panel:
    w = _cache.get('weather')
    t = Text()
    if not w:
        t.append('  Fetching weather...\n', style=f'dim {DM}')
    elif not w.get('success'):
        t.append(f"  Error: {w.get('error', '?')}\n", style=f'{RD}')
        t.append(f"  Check city name in settings.\n", style=f'dim {DM}')
    else:
        temp_int = int(w['temp_c']) if str(w['temp_c']).lstrip('-').isdigit() else 0
        # Simple heat emoji substitute using text
        heat_indicator = '(SCORCHING)' if temp_int >= 38 else '(HOT)' if temp_int >= 32 else '(WARM)' if temp_int >= 25 else ''
        t.append(f"  {w['city']}\n", style=f'bold {O1}')
        t.append(f"  {w['temp_c']}°C  {heat_indicator}\n", style=f'bold {O2}')
        t.append(f"  Feels: {w['feels_like']}°C  ·  {w['desc']}\n", style=CR)
        t.append(f"  Humidity: {w['humidity']}%  Wind: {w['wind']} km/h\n", style=f'dim {DM}')
        t.append(f"  UV: {w['uv']}  ·  Vis: {w['vis']} km\n", style=f'dim {DM}')
    return Panel(t, title=f'[{O1}] WEATHER [/]', box=box.ROUNDED, style=f'dim {O3}')


def make_system_panel() -> Panel:
    s = get_system_info()
    t = Text()

    def bar_color(pct: float) -> str:
        return RD if pct > 85 else O2 if pct > 65 else O1

    t.append(f"  CPU   {make_bar(s['cpu'])}  {s['cpu']}%\n",       style=bar_color(s['cpu']))
    t.append(f"  RAM   {make_bar(s['ram_pct'])}  {s['ram_pct']}%\n", style=bar_color(s['ram_pct']))
    t.append(f"  DISK  {make_bar(s['disk_pct'])}  {s['disk_pct']}%\n", style=O2)

    bat = s.get('battery')
    if bat:
        bc = RD if bat['percent'] < 20 else O1
        ic = '+' if bat['charging'] else '-'
        t.append(f"  BAT   {make_bar(bat['percent'])}  {bat['percent']}% [{ic}]\n", style=bc)

    t.append(f"\n  Proc: {s['proc']}  Net: ↑{s['net_s']}M ↓{s['net_r']}M\n", style=f'dim {DM}')
    return Panel(t, title=f'[{O1}] SYSTEM [/]', box=box.ROUNDED, style=f'dim {O3}')


def make_tasks_panel(tasks: TaskManager) -> Panel:
    active = tasks.get_active()[:6]
    t = Text()
    if not active:
        t.append('  Queue empty. Drop something in.\n', style=f'dim {DM}')
    for task in active:
        h = task['heat']
        c = HEAT_COLORS.get(h, O1)
        label = HEAT_LEVELS[h][1]
        t.append(f"  [{label}]  ", style=f'bold {c}')
        t.append(f"{task['title'][:42]}\n", style=CR)
    return Panel(t, title=f'[{O1}] HEAT TASKS [/]', box=box.ROUNDED, style=f'dim {O3}')


def make_news_panel() -> Panel:
    news = _cache.get('news', [])
    t = Text()
    if not news:
        t.append('  Loading headlines...\n', style=f'dim {DM}')
    for i, item in enumerate(news[:5], 1):
        t.append(f"  {i}.  ", style=f'dim {O2}')
        t.append(f"{item['title'][:40]}\n", style=CR)
    return Panel(t, title=f'[{O1}] NEWS [/]', box=box.ROUNDED, style=f'dim {O3}')


def make_pomo_panel(pomo: PomodoroTimer) -> Panel:
    t = Text(justify='center')
    if pomo.is_running:
        c = O1 if pomo.phase == 'work' else BL
        t.append(f"\n  {pomo.phase.upper()}\n", style=f'bold {c}')
        t.append(f"  {pomo.get_display()}\n", style=f'bold {c}')
        t.append(f"  {make_bar(pomo.get_percent_done(), 10)}\n", style=c)
        t.append(f"  Session #{pomo.session_count}\n", style=f'dim {DM}')
    else:
        t.append(f"\n  IDLE\n", style=f'dim {DM}')
        t.append(f"  Done: {pomo.session_count} session(s)\n", style=f'dim {DM}')
        t.append(f"  [P] to start\n", style=f'dim {DM}')
    return Panel(t, title=f'[{O1}] POMODORO [/]', box=box.ROUNDED, style=f'dim {O3}')


def make_footer_panel() -> Panel:
    ip   = _cache.get('ip') or {}
    ping = _cache.get('ping') or {}
    q, author = _cache.get('quote', ('...', '...'))

    t = Text()
    ip_str   = ip.get('ip', '...') if ip.get('success') else '...'
    loc_str  = f"  {ip.get('city','')}, {ip.get('country','')}" if ip.get('success') else ''
    ping_str = f"  Ping: {ping.get('avg','?')}ms" if ping.get('success') else ''

    t.append(f"  IP: {ip_str}{loc_str}{ping_str}\n", style=f'{O2}')
    t.append(f"  \"{q[:60]}\"\n", style=f'italic {CR}')
    t.append(f"  — {author}\n", style=f'dim {DM}')
    return Panel(t, box=box.ROUNDED, style=f'dim {O3}')


def make_menu() -> Panel:
    cmds = [
        ('W', 'eather'), ('N', 'ews'), ('T', 'asks'), ('P', 'omo'),
        ('G', 'itHub'),  ('I', 'P'),   ('O', 'notes'), ('X', 'term'),
        ('S', 'ettings'), ('R', 'efresh'), ('Q', 'uit'),
    ]
    t = Text(justify='center')
    for key, rest in cmds:
        t.append(f'[{key}]', style=f'bold {O1}')
        t.append(f'{rest}  ', style=f'dim {CR}')
    return Panel(t, box=box.SIMPLE, style=f'dim {O3}')


def show_dashboard(tasks: TaskManager, pomo: PomodoroTimer):
    console.clear()
    console.print(make_header())

    wide = console.width >= 90
    if wide:
        console.print(Columns([make_weather_panel(), make_system_panel()], equal=True))
        console.print(make_tasks_panel(tasks))
        console.print(Columns([make_news_panel(), make_pomo_panel(pomo)], equal=True))
    else:
        console.print(make_weather_panel())
        console.print(make_system_panel())
        console.print(make_tasks_panel(tasks))
        console.print(make_news_panel())
        console.print(make_pomo_panel(pomo))

    console.print(make_footer_panel())
    console.print(make_menu())


# ══════════════════════════════════════════════════════════
# FEATURE SCREENS
# ══════════════════════════════════════════════════════════

def screen_weather(cfg: dict):
    console.clear()
    console.print(f'[{O1}]Fetching weather (auto-detecting location from IP)...[/]\n')
    w = fetch_weather_auto()

    if not w.get('success'):
        console.print(f'[{RD}]Error: {w.get("error")}[/]')
        input('\nPress Enter...')
        return

    tbl = Table(box=box.ROUNDED, style=f'dim {O3}', show_header=False)
    tbl.add_column('Key',   style=f'bold {O1}', width=16)
    tbl.add_column('Value', style=CR)
    rows = [
        ('Location',    w['city']),
        ('Temperature', f"{w['temp_c']}°C"),
        ('Feels Like',  f"{w['feels_like']}°C"),
        ('Condition',   w['desc']),
        ('Humidity',    f"{w['humidity']}%"),
        ('Wind',        f"{w['wind']} km/h"),
        ('UV Index',    str(w['uv'])),
        ('Visibility',  f"{w['vis']} km"),
        ('Cloud Cover', f"{w['cloud']}%"),
        ('Pressure',    f"{w['pressure']} hPa"),
    ]
    for k, v in rows:
        tbl.add_row(k, v)
    console.print(Panel(tbl, title=f'[{O1}] WEATHER — {w["city"].upper()} [/]', box=box.HEAVY, style=O3))
    input('\nPress Enter...')


def screen_news(cfg: dict):
    console.clear()
    console.print(f'[{O1}]Fetching headlines...[/]\n')
    articles = fetch_news(cfg.get('news_api_key', ''), count=8)

    console.print(Panel(
        Text('NEWS FEED', justify='center', style=f'bold {O1}'),
        box=box.HEAVY, style=O3,
    ))
    for i, a in enumerate(articles, 1):
        console.print(f"  [{O1}]{i:2}.[/] [{O2}]{a['source']}[/]")
        console.print(f"      {a['title']}")
        if a.get('url'):
            short = a['url'][:70] + ('...' if len(a['url']) > 70 else '')
            console.print(f"      [dim {DM}]{short}[/]")
        console.print()
    input('Press Enter...')


def screen_tasks(tasks: TaskManager):
    while True:
        console.clear()
        console.print(Panel(
            Text('HEAT TASK BURNER', justify='center', style=f'bold {O1}'),
            box=box.HEAVY, style=O3,
        ))
        all_tasks = tasks.get_all()

        if not all_tasks:
            console.print(f'  [dim {DM}]No tasks. Add some.[/]\n')
        else:
            tbl = Table(box=box.SIMPLE, style=f'dim {O3}', header_style=f'bold {O1}')
            tbl.add_column('ID',     style=f'dim {DM}', width=7)
            tbl.add_column('Heat',   width=9)
            tbl.add_column('Task',   min_width=28)
            tbl.add_column('Status', width=8)
            for task in all_tasks:
                c   = HEAT_COLORS.get(task['heat'], O1)
                tid = str(task['id'])[-6:]
                st  = f'[{GN}]DONE[/]' if task['done'] else f'[{O2}]ACTIVE[/]'
                tbl.add_row(tid, f'[{c}]{task["heat"]}[/]', task['title'][:38], st)
            console.print(tbl)

        console.print(
            f'\n  [{O1}][A][/]dd  [{O1}][C][/]omplete  [{O1}][D][/]elete  '
            f'[{O1}][X][/]clear done  [{O1}][B][/]ack\n'
        )
        cmd = input('> ').lower().strip()

        if cmd == 'b':
            break

        elif cmd == 'a':
            title = input('Task title: ').strip()
            if not title:
                continue
            heat = input('Heat [INFERNO/HOT/WARM/CHILL] (default WARM): ').strip().upper() or 'WARM'
            if heat not in HEAT_LEVELS:
                heat = 'WARM'
            tasks.add(title, heat)
            console.print(f'[{O1}]Added.[/]')
            time.sleep(0.4)

        elif cmd in ('c', 'd'):
            if not all_tasks:
                continue
            tid = input('Task ID (last 6 digits): ').strip()
            matched = [t for t in all_tasks if str(t['id']).endswith(tid)]
            if not matched:
                console.print(f'[{RD}]Not found.[/]')
            else:
                if cmd == 'c':
                    tasks.complete(matched[0]['id'])
                    console.print(f'[{GN}]Marked done.[/]')
                else:
                    tasks.delete(matched[0]['id'])
                    console.print(f'[{GN}]Deleted.[/]')
            time.sleep(0.4)

        elif cmd == 'x':
            tasks.clear_done()
            console.print(f'[{O1}]Cleared done tasks.[/]')
            time.sleep(0.4)


def screen_notes(notes: NoteManager):
    while True:
        console.clear()
        console.print(Panel(
            Text('QUICK NOTES', justify='center', style=f'bold {O1}'),
            box=box.HEAVY, style=O3,
        ))
        all_notes = notes.get_all()

        if not all_notes:
            console.print(f'  [dim {DM}]No notes yet.[/]\n')
        for n in all_notes[:12]:
            nid = str(n['id'])[-6:]
            tag = f'[{O2}]#{n["tag"]}[/] ' if n.get('tag') else ''
            console.print(f"  [{O1}]{nid}[/]  {tag}[dim {DM}]{n['created']}[/]")
            console.print(f"  {n['content'][:70]}\n")

        console.print(f'  [{O1}][A][/]dd  [{O1}][D][/]elete  [{O1}][B][/]ack\n')
        cmd = input('> ').lower().strip()

        if cmd == 'b':
            break
        elif cmd == 'a':
            content = input('Note: ').strip()
            if not content:
                continue
            tag = input('Tag (optional, Enter to skip): ').strip()
            notes.add(content, tag)
            console.print(f'[{O1}]Saved.[/]')
            time.sleep(0.4)
        elif cmd == 'd':
            if not all_notes:
                continue
            nid = input('Note ID (last 6 digits): ').strip()
            matched = [n for n in all_notes if str(n['id']).endswith(nid)]
            if not matched:
                console.print(f'[{RD}]Not found.[/]')
            else:
                notes.delete(matched[0]['id'])
                console.print(f'[{GN}]Deleted.[/]')
            time.sleep(0.4)


def screen_pomodoro(pomo: PomodoroTimer):
    console.clear()

    if not pomo.is_running:
        console.print(Panel(
            Text('POMODORO TIMER', justify='center', style=f'bold {O1}'),
            box=box.HEAVY, style=O3,
        ))
        console.print(f'  [{O1}]1.[/] Work  ({pomo.work_min} min)')
        console.print(f'  [{O1}]2.[/] Break ({pomo.break_min} min)')
        console.print(f'  [{O1}]3.[/] Cancel\n')
        c = input('> ').strip()
        if c == '1':
            pomo.start_work()
        elif c == '2':
            pomo.start_break()
        else:
            return

    # Live display while timer runs
    try:
        with Live(console=console, refresh_per_second=2) as live:
            while pomo.is_running:
                phase_color = O1 if pomo.phase == 'work' else BL
                pct  = pomo.get_percent_done()
                bw   = 22
                fill = int((pct / 100) * bw)
                bar  = '█' * fill + '░' * (bw - fill)

                t = Text(justify='center')
                t.append(f"\n  {pomo.phase.upper()}\n\n",          style=f'bold {phase_color}')
                t.append(f"  {pomo.get_display()}\n\n",             style=f'bold {phase_color}')
                t.append(f"  [{bar}]  {pct:.0f}%\n\n",             style=phase_color)
                t.append(f"  Session #{pomo.session_count + 1}\n",  style=f'dim {DM}')
                t.append(f"\n  Ctrl+C to stop\n",                   style=f'dim {DM}')
                live.update(Panel(t, box=box.ROUNDED, style=f'dim {O3}'))
                time.sleep(0.5)
    except KeyboardInterrupt:
        pomo.stop()

    console.print(f'\n  [{O1}]Timer stopped. Sessions completed: {pomo.session_count}[/]')
    time.sleep(1.2)


def screen_github(cfg: dict):
    console.clear()
    username = cfg.get('github_username', '').strip()
    if not username:
        username = input('GitHub username: ').strip()
        if not username:
            return

    console.print(f'[{O1}]Fetching @{username}...[/]\n')
    data = fetch_github_stats(username)

    if not data['success']:
        console.print(f'[{RD}]Error: {data["error"]}[/]')
        input('\nPress Enter...')
        return

    console.print(Panel(
        Text(f"@{data['username']}  ·  {data['name']}", justify='center', style=f'bold {O1}'),
        box=box.HEAVY, style=O3,
    ))
    if data.get('bio'):
        console.print(f"  [{O2}]{data['bio']}[/]\n")

    console.print(
        f"  [dim {DM}]Public Repos:[/] [{O1}]{data['public_repos']}[/]   "
        f"[dim {DM}]Followers:[/] [{O1}]{data['followers']}[/]   "
        f"[dim {DM}]Following:[/] [{O1}]{data['following']}[/]\n"
    )

    if data.get('recent_repos'):
        console.print(Rule(f'[{O2}] Recent Repos [/]', style=f'dim {O3}'))
        for r in data['recent_repos']:
            console.print(
                f"  [{O1}]{r['name']:25}[/]  "
                f"[dim {DM}]{r['language']:12}[/]  "
                f"[{O2}]* {r['stars']}[/]  "
                f"[dim {DM}]{r['updated']}[/]"
            )
        console.print()

    if data.get('recent_commits'):
        console.print(Rule(f'[{O2}] Recent Commits [/]', style=f'dim {O3}'))
        for cm in data['recent_commits']:
            console.print(f"  [{O1}]{cm['repo']}[/]  {cm['message']}")

    input('\n\nPress Enter...')


def screen_ip():
    console.clear()
    console.print(f'[{O1}]Fetching network info...[/]\n')
    ip   = get_ip_info()
    ping = get_ping()

    if ip.get('success'):
        console.print(Panel(
            Text(
                f"  IP:       {ip['ip']}\n"
                f"  Location: {ip['city']}, {ip['region']}, {ip['country']}\n"
                f"  Org:      {ip['org']}\n"
                f"  Timezone: {ip['timezone']}\n",
                style=CR,
            ),
            title=f'[{O1}] IP INFO [/]', box=box.ROUNDED, style=f'dim {O3}',
        ))
    else:
        console.print(f'[{RD}]IP lookup failed: {ip.get("error")}[/]\n')

    if ping.get('success'):
        console.print(Panel(
            Text(
                f"  Host: {ping['host']}\n"
                f"  Min:  {ping.get('min','?')} ms\n"
                f"  Avg:  {ping.get('avg','?')} ms\n"
                f"  Max:  {ping.get('max','?')} ms\n",
                style=CR,
            ),
            title=f'[{O1}] PING [/]', box=box.ROUNDED, style=f'dim {O3}',
        ))
    else:
        console.print(f'[{RD}]Ping failed: {ping.get("error","?")}[/]\n')

    input('\nPress Enter...')



def screen_terminal():
    """Interactive shell session with history, cwd tracking, and rich output."""
    import re

    _ANSI = re.compile(r'\x1b\[[0-9;]*[mABCDEFGHJKLMSTfhilnprsu]')

    def strip_ansi(s: str) -> str:
        return _ANSI.sub('', s)

    def run_cmd(cmd: str, cwd: str) -> tuple:
        """Run shell command; return (output_str, exit_code)."""
        try:
            result = subprocess.run(
                cmd, shell=True, cwd=cwd,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, timeout=15,
                env={**os.environ, 'TERM': 'dumb', 'COLUMNS': '100'},
            )
            return (strip_ansi(result.stdout or ''), result.returncode)
        except subprocess.TimeoutExpired:
            return ('  [timeout — command exceeded 15s]', 124)
        except Exception as e:
            return (f'  [error: {e}]', 1)

    cwd      = [os.path.expanduser('~')]   # mutable via list
    history  = []                          # [(cmd, output, exit_code)]
    MAX_OUT  = 20   # max output lines shown per command
    SHOW_N   = 5    # how many past commands visible at once

    while True:
        console.clear()
        console.print(Panel(
            Text('DEV TERMINAL', justify='center', style=f'bold {O1}'),
            box=box.HEAVY, style=O3,
        ))

        # cwd breadcrumb
        cwd_str = cwd[0]
        home    = os.path.expanduser('~')
        if cwd_str.startswith(home):
            cwd_str = '~' + cwd_str[len(home):]
        console.print(f'  [dim {DM}]dir:[/]  [{O2}]{cwd_str}[/]\n')

        # Session history — last SHOW_N entries
        if history:
            console.print(Rule(style=f'dim {O3}'))
            for cmd_str, out, code in history[-SHOW_N:]:
                # Command line with exit badge
                if code == 0:
                    console.print(f'  [{O1}]$[/] [{O2}]{cmd_str}[/]')
                else:
                    console.print(
                        f'  [{O1}]$[/] [{O2}]{cmd_str}[/]  '
                        f'[bold {RD}][exit {code}][/]'
                    )
                # Output block
                if out.strip():
                    lines = out.rstrip().split('\n')
                    omitted = max(0, len(lines) - MAX_OUT)
                    if omitted:
                        console.print(f'  [dim {DM}]({omitted} lines omitted)[/]')
                        lines = lines[-MAX_OUT:]
                    for line in lines:
                        safe = line.rstrip()
                        if not safe:
                            console.print()
                            continue
                        color = CR if code == 0 else f'dim {RD}'
                        console.print(f'  [{color}]{safe}[/]', highlight=False)
                console.print()
            console.print(Rule(style=f'dim {O3}'))

        # Controls hint
        console.print(
            f'  [dim {DM}]Type any shell command.  '
            f'[/][{O1}]clear[/][dim {DM}] — wipe log  '
            f'[/][{O1}]history[/][dim {DM}] — full list  '
            f'[/][{O1}]b[/][dim {DM}] — back[/]\n'
        )

        # Prompt — show last segment of cwd
        prompt_cwd = Path(cwd[0]).name or cwd[0]
        try:
            raw = input(f'  {prompt_cwd} $ ').strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not raw:
            continue

        if raw.lower() == 'b':
            break

        if raw.lower() == 'clear':
            history.clear()
            continue

        if raw.lower() == 'history':
            console.clear()
            console.print(Panel(
                Text('COMMAND HISTORY', justify='center', style=f'bold {O1}'),
                box=box.HEAVY, style=O3,
            ))
            if not history:
                console.print(f'  [dim {DM}]No commands yet.[/]\n')
            else:
                tbl = Table(box=box.SIMPLE, style=f'dim {O3}', show_header=False)
                tbl.add_column('#',   style=f'dim {DM}', width=4)
                tbl.add_column('exit', width=6)
                tbl.add_column('cmd',  style=O2)
                for i, (c, _, code) in enumerate(history, 1):
                    badge = f'[{GN}]ok[/]' if code == 0 else f'[{RD}]{code}[/]'
                    tbl.add_row(str(i), badge, c)
                console.print(tbl)
            console.print()
            input('Press Enter...')
            continue

        # Re-run from history: !N
        if raw.startswith('!') and raw[1:].isdigit():
            idx = int(raw[1:]) - 1
            if 0 <= idx < len(history):
                raw = history[idx][0]
            else:
                console.print(f'  [{RD}]No history entry {raw[1:]}.[/]')
                time.sleep(0.6)
                continue

        # cd — must be handled in Python so cwd persists
        if raw.startswith('cd'):
            parts  = raw.split(None, 1)
            target = os.path.expanduser(parts[1].strip()) if len(parts) > 1 else os.path.expanduser('~')
            if not os.path.isabs(target):
                target = os.path.join(cwd[0], target)
            target = str(Path(target).resolve())
            if os.path.isdir(target):
                cwd[0] = target
                history.append((raw, '', 0))
            else:
                history.append((raw, f'cd: {target}: No such directory', 1))
            continue

        # All other commands
        out, code = run_cmd(raw, cwd[0])
        history.append((raw, out, code))


def screen_settings(cfg: dict) -> dict:
    console.clear()
    console.print(Panel(
        Text('SETTINGS', justify='center', style=f'bold {O1}'),
        box=box.HEAVY, style=O3,
    ))

    field_map = {
        '1': ('City',              'city',             False),
        '2': ('News API Key',      'news_api_key',     True),
        '3': ('GitHub Username',   'github_username',  False),
        '4': ('Refresh Interval',  'refresh_interval', False),
        '5': ('Pomodoro Work min', 'pomodoro_work',    False),
        '6': ('Pomodoro Break min','pomodoro_break',   False),
    }

    for num, (label, key, secret) in field_map.items():
        val = '***' if secret and cfg.get(key) else str(cfg.get(key, ''))
        console.print(f"  [{O1}]{num}.[/] {label}: [{O2}]{val}[/]")

    console.print(f'\n  [{O1}][B][/]ack\n')
    c = input('Setting #: ').strip().lower()

    if c not in field_map:
        return cfg

    label, key, secret = field_map[c]
    prompt = f'New value for {label}: '
    new_val = input(prompt).strip()

    if not new_val:
        return cfg

    if key in ('refresh_interval', 'pomodoro_work', 'pomodoro_break'):
        try:
            cfg[key] = int(new_val)
        except ValueError:
            console.print(f'[{RD}]Invalid number.[/]')
            time.sleep(0.8)
            return cfg
    else:
        cfg[key] = new_val

    save_config(cfg)
    console.print(f'[{O1}]Saved.[/]')
    time.sleep(0.7)
    return cfg


# ══════════════════════════════════════════════════════════
# STARTUP ANIMATION
# ══════════════════════════════════════════════════════════

def startup_animation():
    console.clear()

    # Box header — prints line by line for reveal effect
    art = [
        f'[{O3}]  ╔══════════════════════════════════════════════╗[/]',
        f'[{O3}]  ║[/]                                              [bold {O3}]║[/]',
        (
            f'[{O3}]  ║[/]   [bold {O1}]summertime[/]'
            f'[bold white]X[/][bold {O2}]dev[/]'
            f'   [dim {DM}]◈  ANERS  ◈  v1.0  ◈  rixz-dev[/]   [{O3}]║[/]'
        ),
        f'[{O3}]  ║[/]                                              [bold {O3}]║[/]',
        f'[{O3}]  ╚══════════════════════════════════════════════╝[/]',
    ]
    for line in art:
        console.print(line)
        time.sleep(0.08)

    console.print()

    boot_steps = [
        'Loading Python modules',
        'Priming CPU sampler',
        'Initializing task engine',
        'Starting music daemon',
        'Warming up summer vibes',
    ]

    with Progress(
        SpinnerColumn(spinner_name='dots', style=O1),
        TextColumn(f'[{O2}]{{task.description}}[/]'),
        BarColumn(bar_width=20, style=f'dim {O3}', complete_style=O1, finished_style=O2),
        TextColumn(f'[dim {DM}]{{task.percentage:.0f}}%[/]'),
        console=console,
        transient=True,
    ) as prog:
        task_id = prog.add_task('', total=len(boot_steps))
        for step in boot_steps:
            prog.update(task_id, description=step)
            time.sleep(0.32)
            prog.advance(task_id)

    console.print(f'  [{O1}]summertimeXdev ready.[/]  [dim {DM}]Type a letter to navigate.[/]\n')
    time.sleep(0.5)


# ══════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════

def main():
    startup_animation()

    cfg   = load_config()
    tasks = TaskManager(DATA_DIR)
    notes = NoteManager(DATA_DIR)
    pomo  = PomodoroTimer(cfg['pomodoro_work'], cfg['pomodoro_break'])

    # Prime CPU sampler so first read is accurate
    prime_cpu()

    # Start music daemon (Node.js, non-blocking)
    music_ok = start_music()
    if music_ok:
        console.print(f'  [{O2}]Music daemon started.[/]')
    elif list(MUSIC_DIR.glob('*.mp3')):
        console.print(f'  [dim {DM}]Drop .mp3 files into music/ and install node to enable music.[/]')

    # Blocking initial data fetch with spinner
    console.print(f'  [dim {DM}]Fetching weather, news, network...[/]')
    with console.status(f'[{O1}]Loading...[/]', spinner='dots'):
        refresh_cache(cfg)

    console.print(f'  [{O1}]Ready.[/]  Press Enter for dashboard.')
    try:
        input()
    except (KeyboardInterrupt, EOFError):
        stop_music()
        return

    # ── main loop
    try:
        while True:
            show_dashboard(tasks, pomo)

            # Auto-refresh stale cache in background
            age = time.time() - _cache.get('last_refresh', 0)
            if age > cfg.get('refresh_interval', 30):
                refresh_bg(cfg)

            try:
                cmd = input('\n> ').lower().strip()
            except EOFError:
                break

            if   cmd == 'q': break
            elif cmd == 'w': screen_weather(cfg);   refresh_bg(cfg)
            elif cmd == 'n': screen_news(cfg)
            elif cmd == 't': screen_tasks(tasks)
            elif cmd == 'p': screen_pomodoro(pomo)
            elif cmd == 'g': screen_github(cfg)
            elif cmd == 'i': screen_ip()
            elif cmd == 'o': screen_notes(notes)
            elif cmd == 'x': screen_terminal()
            elif cmd == 's':
                cfg  = screen_settings(cfg)
                pomo = PomodoroTimer(cfg['pomodoro_work'], cfg['pomodoro_break'])
            elif cmd == 'r':
                with console.status(f'[{O1}]Refreshing...[/]', spinner='dots'):
                    refresh_cache(cfg)

    except KeyboardInterrupt:
        pass
    finally:
        stop_music()
        console.print(f'\n  [{O1}]summertimeXdev out. Stay hot.[/]\n')


if __name__ == '__main__':
    main()

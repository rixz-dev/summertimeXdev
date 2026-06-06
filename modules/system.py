import psutil


def get_system_info() -> dict:
    """Snapshot of CPU, RAM, disk, battery, network. Fast (< 100ms).
    Gracefully handles PermissionError on Termux/Android (/proc/stat restricted).
    """
    # CPU — /proc/stat is restricted on some Android kernels (SELinux)
    cpu = 0.0
    try:
        cpu = psutil.cpu_percent(interval=None)
    except (PermissionError, OSError):
        pass

    # RAM
    ram_pct = 0.0
    ram_used_gb = 0.0
    ram_total_gb = 0.0
    try:
        ram = psutil.virtual_memory()
        ram_pct = round(ram.percent, 1)
        ram_used_gb = round(ram.used / 1e9, 1)
        ram_total_gb = round(ram.total / 1e9, 1)
    except (PermissionError, OSError):
        pass

    # Disk
    disk_pct = 0.0
    disk_used_gb = 0.0
    disk_total_gb = 0.0
    try:
        disk = psutil.disk_usage('/')
        disk_pct = round(disk.percent, 1)
        disk_used_gb = round(disk.used / 1e9, 1)
        disk_total_gb = round(disk.total / 1e9, 1)
    except (PermissionError, OSError):
        pass

    # Network
    net_s = 0.0
    net_r = 0.0
    try:
        net = psutil.net_io_counters()
        net_s = round(net.bytes_sent / 1e6, 1)
        net_r = round(net.bytes_recv / 1e6, 1)
    except (PermissionError, OSError):
        pass

    # Battery
    battery = None
    try:
        bat = psutil.sensors_battery()
        if bat is not None:
            battery = {
                'percent': int(bat.percent),
                'charging': bat.power_plugged,
            }
    except Exception:
        pass

    # Process count
    proc_count = 0
    try:
        proc_count = len(psutil.pids())
    except (PermissionError, OSError):
        pass

    return {
        'cpu': round(cpu, 1),
        'ram_pct': ram_pct,
        'ram_used_gb': ram_used_gb,
        'ram_total_gb': ram_total_gb,
        'disk_pct': disk_pct,
        'disk_used_gb': disk_used_gb,
        'disk_total_gb': disk_total_gb,
        'battery': battery,
        'proc': proc_count,
        'net_s': net_s,
        'net_r': net_r,
    }


def prime_cpu():
    """Call once at startup so subsequent cpu_percent(interval=None) is accurate.
    Silently skips on Termux/Android where /proc/stat is inaccessible.
    """
    try:
        psutil.cpu_percent(interval=0.5)
    except (PermissionError, OSError):
        # /proc/stat restricted by Android SELinux — non-fatal, skip priming.
        # cpu will return 0.0 as fallback throughout the session.
        pass


def make_bar(percent: float, width: int = 12) -> str:
    """ASCII progress bar. percent 0-100, width = number of chars."""
    pct = max(0.0, min(100.0, percent))
    filled = int((pct / 100) * width)
    empty = width - filled
    return f"[{'█' * filled}{'░' * empty}]"

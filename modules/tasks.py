import json
from pathlib import Path
from datetime import datetime

# (color_hex, display_label, priority_weight)
HEAT_LEVELS: dict[str, tuple[str, str, int]] = {
    'INFERNO': ('#FF2200', 'INFERNO', 4),
    'HOT':     ('#FF6B00', 'HOT    ', 3),
    'WARM':    ('#FFD700', 'WARM   ', 2),
    'CHILL':   ('#87CEEB', 'CHILL  ', 1),
}


class TaskManager:
    def __init__(self, data_path: Path):
        self.path = data_path / 'tasks.json'
        self.tasks: list[dict] = []
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                self.tasks = json.loads(self.path.read_text(encoding='utf-8'))
            except Exception:
                self.tasks = []

    def _save(self):
        self.path.write_text(
            json.dumps(self.tasks, indent=2, ensure_ascii=False),
            encoding='utf-8',
        )

    def add(self, title: str, heat: str = 'WARM') -> dict:
        heat = heat.upper().strip()
        if heat not in HEAT_LEVELS:
            heat = 'WARM'
        task = {
            'id': int(datetime.now().timestamp() * 1000),
            'title': title,
            'heat': heat,
            'done': False,
            'created': datetime.now().strftime('%Y-%m-%d %H:%M'),
        }
        self.tasks.append(task)
        self._save()
        return task

    def complete(self, task_id: int) -> bool:
        for t in self.tasks:
            if t['id'] == task_id:
                t['done'] = True
                self._save()
                return True
        return False

    def delete(self, task_id: int) -> bool:
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if t['id'] != task_id]
        if len(self.tasks) < before:
            self._save()
            return True
        return False

    def clear_done(self):
        self.tasks = [t for t in self.tasks if not t['done']]
        self._save()

    def get_active(self) -> list[dict]:
        return sorted(
            [t for t in self.tasks if not t['done']],
            key=lambda x: HEAT_LEVELS[x['heat']][2],
            reverse=True,
        )

    def get_all(self) -> list[dict]:
        return sorted(
            self.tasks,
            key=lambda x: (x['done'], -HEAT_LEVELS[x['heat']][2]),
        )

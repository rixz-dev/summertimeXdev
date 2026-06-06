import json
from pathlib import Path
from datetime import datetime


class NoteManager:
    def __init__(self, data_path: Path):
        self.path = data_path / 'notes.json'
        self.notes: list[dict] = []
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                self.notes = json.loads(self.path.read_text(encoding='utf-8'))
            except Exception:
                self.notes = []

    def _save(self):
        self.path.write_text(
            json.dumps(self.notes, indent=2, ensure_ascii=False),
            encoding='utf-8',
        )

    def add(self, content: str, tag: str = '') -> dict:
        note = {
            'id': int(datetime.now().timestamp() * 1000),
            'content': content,
            'tag': tag.lower().strip(),
            'created': datetime.now().strftime('%Y-%m-%d %H:%M'),
        }
        self.notes.append(note)
        self._save()
        return note

    def delete(self, note_id: int) -> bool:
        before = len(self.notes)
        self.notes = [n for n in self.notes if n['id'] != note_id]
        if len(self.notes) < before:
            self._save()
            return True
        return False

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        return [
            n for n in self.notes
            if q in n['content'].lower() or q in n.get('tag', '')
        ]

    def get_all(self) -> list[dict]:
        return sorted(self.notes, key=lambda x: x['created'], reverse=True)

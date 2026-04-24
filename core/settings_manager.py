# 设置管理器：JSON 持久化，单例模式
import json
from pathlib import Path

_SETTINGS_PATH = Path(__file__).parent.parent / 'data' / 'settings.json'

_DEFAULTS: dict = {
    'theme':                    'auto',   # auto / light / dark
    'auto_start':               False,
    'reminder_daily_enabled':   True,
    'reminder_daily_time':      '21:00',
    'reminder_weekly_enabled':  True,
    'reminder_weekly_time':     '20:00',
    'auto_hide_on_blur':        False,
}


class SettingsManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            obj = super().__new__(cls)
            obj._data: dict = {}
            obj._load()
            cls._instance = obj
        return cls._instance

    def _load(self):
        if _SETTINGS_PATH.exists():
            try:
                with open(_SETTINGS_PATH, encoding='utf-8') as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        for k, v in _DEFAULTS.items():
            self._data.setdefault(k, v)

    def save(self):
        _SETTINGS_PATH.parent.mkdir(exist_ok=True)
        with open(_SETTINGS_PATH, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key: str, default=None):
        return self._data.get(key, _DEFAULTS.get(key, default))

    def set(self, key: str, value) -> None:
        self._data[key] = value
        self.save()

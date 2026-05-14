import sqlite3
from pathlib import Path
from PyQt6.QtCore import QObject
from typing import List, Optional


class FXItem:
    """Класс для представления FX элемента"""

    def __init__(self, fx_id: int, name: str, category: str, fx_type: str,
                 description: str = "", soundfont_preset: int = 0):
        self.id = fx_id
        self.name = name
        self.category = category
        self.type = fx_type
        self.description = description
        self.soundfont_preset = soundfont_preset

    def __str__(self):
        return f'{self.name} (preset: {self.soundfont_preset})'


class FXManager(QObject):
    """Менеджер для работы с FX базой данных"""

    def __init__(self):
        super().__init__()
        self.db_path = Path(self.load_db())
        self._ensure_database_exists()

    def _ensure_database_exists(self):
        """Проверяет существование БД"""
        if not self.db_path.exists():
            raise FileNotFoundError(f"FX database not found: {self.db_path}")

    def get_connection(self):
        """Возвращает соединение с БД"""
        return sqlite3.connect(self.db_path)

    def get_all_instruments(self) -> List[FXItem]:
        """Возвращает все инструменты отсортированные по алфавиту"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT fi.id, fi.name, fc.name, fi.type, fi.description, fi.soundfont_preset
                FROM fx_items fi
                JOIN fx_categories fc ON fi.category_id = fc.id
                WHERE fi.type = 'instrument'
                ORDER BY fi.name
            ''')
            return [FXItem(*row) for row in cursor.fetchall()]

    def get_all_effects(self) -> List[FXItem]:
        """Возвращает все эффекты отсортированные по алфавиту"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT fi.id, fi.name, fc.name, fi.type, fi.description, fi.soundfont_preset
                FROM fx_items fi
                JOIN fx_categories fc ON fi.category_id = fc.id
                WHERE fi.type = 'effect'
                ORDER BY fi.name
            ''')
            return [FXItem(*row) for row in cursor.fetchall()]

    def get_fx_by_name(self, name: str) -> Optional[FXItem]:
        """Возвращает FX по имени"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT fi.id, fi.name, fc.name, fi.type, fi.description, fi.soundfont_preset
                FROM fx_items fi
                JOIN fx_categories fc ON fi.category_id = fc.id
                WHERE fi.name = ?
            ''', (name,))
            row = cursor.fetchone()
            return FXItem(*row) if row else None

    def get_track_fx(self, track_id: int) -> List[FXItem]:
        """Возвращает FX назначенные на дорожку"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT fi.id, fi.name, fc.name, fi.type, fi.description, fi.soundfont_preset
                FROM track_fx tf
                JOIN fx_items fi ON tf.fx_item_id = fi.id
                JOIN fx_categories fc ON fi.category_id = fc.id
                WHERE tf.track_id = ?
                ORDER BY tf.position
            ''', (track_id,))
            return [FXItem(*row) for row in cursor.fetchall()]

    def add_fx_to_track(self, track_id: int, fx_item_id: int):
        """Добавляет FX на дорожку"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Определяем следующую позицию
            cursor.execute('SELECT COALESCE(MAX(position), -1) FROM track_fx WHERE track_id = ?', (track_id,))
            next_position = cursor.fetchone()[0] + 1

            cursor.execute('''
                INSERT INTO track_fx (track_id, fx_item_id, position)
                VALUES (?, ?, ?)
            ''', (track_id, fx_item_id, next_position))
            conn.commit()

    def remove_fx_from_track(self, track_id: int, fx_item_id: int):
        """Удаляет FX с дорожки"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM track_fx 
                WHERE track_id = ? AND fx_item_id = ?
            ''', (track_id, fx_item_id))
            conn.commit()

    def clear_track_fx(self, track_id: int):
        """Очищает все FX с дорожки"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM track_fx WHERE track_id = ?', (track_id,))
            conn.commit()

    @staticmethod
    def load_db():
        """Ищет путь БД"""

        # Пробуем разные возможные пути к файлу
        paths = [
            'xdmusicstudio_fx.db',
            '../database/xdmusicstudio_fx.db',
            'database/xdmusicstudio_fx.db'
        ]

        for path in paths:
            try:
                with open(path):
                    return path

            except FileNotFoundError:
                continue

        return 'assets/icons/icon.ico'

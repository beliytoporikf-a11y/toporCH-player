# database/library.py
import os
import sqlite3
import time
from pathlib import Path
from typing import List, Dict, Optional
from utils.tag_reader import read_tags

def get_app_data_dir() -> Path:
    """Получить папку для данных приложения"""
    app_data_dir = Path.home() / "Documents" / "toporCH player data"
    app_data_dir.mkdir(parents=True, exist_ok=True)
    return app_data_dir

class MusicLibrary:
    def __init__(self, db_path: str = None):
        if db_path is None:
            app_data_dir = get_app_data_dir()
            self.db_path = str(app_data_dir / "library.db")
        else:
            self.db_path = db_path
        self.conn = None
        self.app_data_dir = get_app_data_dir()

    def initialize(self):
        """Инициализация базы данных с автоматической миграцией"""
        first = not os.path.exists(self.db_path)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        if first:
            self._create_tables()
            print(f"Создана новая база данных: {self.db_path}")
        else:
            print(f"Загружена существующая база: {self.db_path}")
            self._migrate_database()

    def _migrate_database(self):
        """Миграция существующей базы данных к актуальной схеме"""
        cur = self.conn.cursor()
        
        try:
            # Проверим существующие колонки в tracks
            cur.execute("PRAGMA table_info(tracks)")
            columns = [col[1] for col in cur.fetchall()]
            
            print(f"Существующие колонки tracks: {columns}")
            
            # Добавляем отсутствующие колонки
            if 'play_count' not in columns:
                print("Добавляем колонку play_count...")
                cur.execute("ALTER TABLE tracks ADD COLUMN play_count INTEGER DEFAULT 0")
            
            if 'last_played' not in columns:
                print("Добавляем колонку last_played...")
                cur.execute("ALTER TABLE tracks ADD COLUMN last_played REAL")
            
            if 'track_number' not in columns:
                print("Добавляем колонку track_number...")
                cur.execute("ALTER TABLE tracks ADD COLUMN track_number INTEGER DEFAULT 0")
            
            if 'favorite' not in columns:
                print("Добавляем колонку favorite...")
                cur.execute("ALTER TABLE tracks ADD COLUMN favorite INTEGER DEFAULT 0")
            
            # Проверяем существование таблицы albums
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='albums'")
            if not cur.fetchone():
                print("Создаем таблицу albums...")
                cur.execute('''
                    CREATE TABLE albums (
                        id INTEGER PRIMARY KEY,
                        name TEXT,
                        artist TEXT,
                        track_count INTEGER DEFAULT 0,
                        cover_path TEXT,
                        UNIQUE(name, artist)
                    )
                ''')
            
            # Проверяем существование таблицы artists
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='artists'")
            if not cur.fetchone():
                print("Создаем таблицу artists...")
                cur.execute('''
                    CREATE TABLE artists (
                        id INTEGER PRIMARY KEY,
                        name TEXT UNIQUE,
                        track_count INTEGER DEFAULT 0
                    )
                ''')
            
            self.conn.commit()
            print("Миграция базы данных завершена успешно!")
            
        except Exception as e:
            print(f"Ошибка миграции базы данных: {e}")
            self.conn.rollback()
            raise

    def _create_tables(self):
        """Создание всех таблиц с актуальной схемой"""
        cur = self.conn.cursor()
        
        # Таблица треков
        cur.execute('''
        CREATE TABLE tracks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            filename TEXT NOT NULL,
            title TEXT,
            artist TEXT,
            album TEXT,
            track_number INTEGER DEFAULT 0,
            duration_ms INTEGER DEFAULT 0,
            added_at REAL NOT NULL,
            cover_path TEXT,
            favorite INTEGER DEFAULT 0,
            play_count INTEGER DEFAULT 0,
            last_played REAL
        )
        ''')
        
        # Таблица плейлистов
        cur.execute('''
        CREATE TABLE playlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            created_at REAL NOT NULL,
            description TEXT
        )
        ''')
        
        # Таблица элементов плейлиста
        cur.execute('''
        CREATE TABLE playlist_items (
            playlist_id INTEGER NOT NULL,
            track_id INTEGER NOT NULL,
            position INTEGER NOT NULL,
            added_at REAL NOT NULL,
            PRIMARY KEY (playlist_id, track_id),
            FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
            FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
        )
        ''')
        
        # Таблица исполнителей
        cur.execute('''
        CREATE TABLE artists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            track_count INTEGER DEFAULT 0
        )
        ''')
        
        # Таблица альбомов
        cur.execute('''
        CREATE TABLE albums (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            artist TEXT,
            track_count INTEGER DEFAULT 0,
            cover_path TEXT,
            UNIQUE(name, artist)
        )
        ''')
        
        # Создаем индексы для ускорения поиска
        cur.execute('CREATE INDEX idx_tracks_artist ON tracks(artist)')
        cur.execute('CREATE INDEX idx_tracks_album ON tracks(album)')
        cur.execute('CREATE INDEX idx_tracks_favorite ON tracks(favorite)')
        cur.execute('CREATE INDEX idx_tracks_added_at ON tracks(added_at DESC)')
        cur.execute('CREATE INDEX idx_tracks_play_count ON tracks(play_count DESC)')
        cur.execute('CREATE INDEX idx_playlist_items_playlist_id ON playlist_items(playlist_id)')
        cur.execute('CREATE INDEX idx_playlist_items_track_id ON playlist_items(track_id)')
        
        self.conn.commit()
        print("Созданы все таблицы базы данных")

    def scan_and_add(self, filepaths: List[str]) -> int:
        """Сканировать и добавить файлы в библиотеку"""
        added = 0
        cur = self.conn.cursor()
        
        print(f"Сканирование {len(filepaths)} файлов...")
        
        for i, p in enumerate(filepaths):
            try:
                if not os.path.exists(p):
                    print(f"Файл не существует: {p}")
                    continue
                
                # Читаем теги из файла
                tags = read_tags(p)
                filename = os.path.basename(p)
                
                # Проверяем, есть ли трек уже в базе
                cur.execute('SELECT id, path FROM tracks WHERE path = ?', (p,))
                existing = cur.fetchone()
                
                if existing:
                    # Обновляем существующий трек
                    track_id = existing['id']
                    cur.execute('''
                        UPDATE tracks SET 
                        title = ?, artist = ?, album = ?, track_number = ?, 
                        duration_ms = ?, cover_path = ?, filename = ?
                        WHERE id = ?
                    ''', (
                        tags.get('title', filename),
                        tags.get('artist', 'Неизвестный исполнитель'),
                        tags.get('album', 'Неизвестный альбом'),
                        tags.get('track_number', 0),
                        tags.get('duration_ms', 0),
                        tags.get('cover'),
                        filename,
                        track_id
                    ))
                    print(f"Обновлен: {filename}")
                else:
                    # Добавляем новый трек
                    cur.execute('''
                        INSERT INTO tracks (
                            path, filename, title, artist, album, track_number, 
                            duration_ms, added_at, cover_path
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        p,
                        filename,
                        tags.get('title', filename),
                        tags.get('artist', 'Неизвестный исполнитель'),
                        tags.get('album', 'Неизвестный альбом'),
                        tags.get('track_number', 0),
                        tags.get('duration_ms', 0),
                        time.time(),
                        tags.get('cover')
                    ))
                    added += 1
                    print(f"Добавлен: {filename}")
                
                # Обновляем статистику каждые 50 файлов
                if i % 50 == 0 and i > 0:
                    self.conn.commit()
                    print(f"Обработано {i} файлов...")
                    
            except Exception as e:
                print(f'Ошибка обработки файла {p}: {e}')
                continue
        
        self.conn.commit()
        
        # Обновляем статистику исполнителей и альбомов
        self._update_artists_stats()
        self._update_albums_stats()
        
        print(f"Сканирование завершено. Добавлено новых треков: {added}")
        return added

    def _update_artists_stats(self):
        """Обновить статистику исполнителей"""
        cur = self.conn.cursor()
        
        # Очищаем таблицу исполнителей
        cur.execute('DELETE FROM artists')
        
        # Вставляем актуальные данные
        cur.execute('''
            INSERT INTO artists (name, track_count)
            SELECT artist, COUNT(*) 
            FROM tracks 
            WHERE artist IS NOT NULL AND artist != ''
            GROUP BY artist
            ORDER BY artist
        ''')
        
        self.conn.commit()

    def _update_albums_stats(self):
        """Обновить статистику альбомов"""
        cur = self.conn.cursor()
        
        # Очищаем таблицу альбомов
        cur.execute('DELETE FROM albums')
        
        # Вставляем актуальные данные
        cur.execute('''
            INSERT INTO albums (name, artist, track_count, cover_path)
            SELECT album, artist, COUNT(*), 
                   (SELECT cover_path FROM tracks WHERE album = t.album AND artist = t.artist AND cover_path IS NOT NULL LIMIT 1)
            FROM tracks t
            WHERE album IS NOT NULL AND album != ''
            GROUP BY album, artist
            ORDER BY album
        ''')
        
        self.conn.commit()

    def add_track(self, path: str) -> bool:
        """Добавить один трек"""
        return self.scan_and_add([path]) > 0

    def remove_track(self, track_id: int) -> bool:
        """Удалить трек из библиотеки"""
        try:
            cur = self.conn.cursor()
            
            # Удаляем из таблицы треков
            cur.execute('DELETE FROM tracks WHERE id = ?', (track_id,))
            
            # Удаляем из плейлистов
            cur.execute('DELETE FROM playlist_items WHERE track_id = ?', (track_id,))
            
            self.conn.commit()
            
            # Обновляем статистику
            self._update_artists_stats()
            self._update_albums_stats()
            
            return True
        except Exception as e:
            print(f"Ошибка удаления трека: {e}")
            return False

    def get_all_tracks(self) -> List[Dict]:
        """Получить все треки"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT * FROM tracks 
            ORDER BY artist, album, track_number, title
        ''')
        return [dict(r) for r in cur.fetchall()]

    def search_tracks(self, q: str) -> List[Dict]:
        """Поиск треков"""
        cur = self.conn.cursor()
        pattern = f'%{q}%'
        cur.execute('''
            SELECT * FROM tracks 
            WHERE title LIKE ? OR artist LIKE ? OR album LIKE ? OR filename LIKE ?
            ORDER BY artist, album, track_number, title
        ''', (pattern, pattern, pattern, pattern))
        return [dict(r) for r in cur.fetchall()]

    def get_track_by_id(self, track_id: int) -> Optional[Dict]:
        """Получить трек по ID"""
        cur = self.conn.cursor()
        cur.execute('SELECT * FROM tracks WHERE id = ?', (track_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def get_track_by_path(self, path: str) -> Optional[Dict]:
        """Получить трек по пути"""
        cur = self.conn.cursor()
        cur.execute('SELECT * FROM tracks WHERE path = ?', (path,))
        row = cur.fetchone()
        return dict(row) if row else None

    def update_track_play_count(self, track_id: int):
        """Обновить счетчик прослушиваний"""
        cur = self.conn.cursor()
        cur.execute('''
            UPDATE tracks 
            SET play_count = play_count + 1, last_played = ? 
            WHERE id = ?
        ''', (time.time(), track_id))
        self.conn.commit()

    def toggle_favorite(self, track_id: int) -> bool:
        """Добавить/удалить трек из избранного"""
        cur = self.conn.cursor()
        try:
            # Получаем текущее значение
            cur.execute('SELECT favorite FROM tracks WHERE id = ?', (track_id,))
            row = cur.fetchone()
            
            if row:
                new_value = 1 if row['favorite'] == 0 else 0
                cur.execute('UPDATE tracks SET favorite = ? WHERE id = ?', (new_value, track_id))
                self.conn.commit()
                return new_value == 1
        except Exception as e:
            print(f"Ошибка переключения избранного: {e}")
        return False

    def get_favorite_tracks(self) -> List[Dict]:
        """Получить избранные треки"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT * FROM tracks 
            WHERE favorite = 1 
            ORDER BY artist, album, track_number, title
        ''')
        return [dict(r) for r in cur.fetchall()]

    def get_recently_added(self, limit: int = 50) -> List[Dict]:
        """Получить недавно добавленные треки"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT * FROM tracks 
            ORDER BY added_at DESC 
            LIMIT ?
        ''', (limit,))
        return [dict(r) for r in cur.fetchall()]

    def get_most_played(self, limit: int = 50) -> List[Dict]:
        """Получить самые прослушиваемые треки"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT * FROM tracks 
            ORDER BY play_count DESC, last_played DESC 
            LIMIT ?
        ''', (limit,))
        return [dict(r) for r in cur.fetchall()]

    def create_playlist(self, name: str, description: str = "") -> bool:
        """Создать плейлист"""
        cur = self.conn.cursor()
        try:
            cur.execute('''
                INSERT INTO playlists (name, created_at, description) 
                VALUES (?, ?, ?)
            ''', (name, time.time(), description))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            print(f"Плейлист с именем '{name}' уже существует")
            return False

    def get_playlists(self) -> List[Dict]:
        """Получить все плейлисты"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT p.*, COUNT(pi.track_id) as track_count
            FROM playlists p
            LEFT JOIN playlist_items pi ON p.id = pi.playlist_id
            GROUP BY p.id
            ORDER BY p.name
        ''')
        return [dict(r) for r in cur.fetchall()]

    def get_playlist_by_id(self, playlist_id: int) -> Optional[Dict]:
        """Получить плейлист по ID"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT p.*, COUNT(pi.track_id) as track_count
            FROM playlists p
            LEFT JOIN playlist_items pi ON p.id = pi.playlist_id
            WHERE p.id = ?
            GROUP BY p.id
        ''', (playlist_id,))
        row = cur.fetchone()
        return dict(row) if row else None

    def delete_playlist(self, playlist_id: int) -> bool:
        """Удалить плейлист"""
        cur = self.conn.cursor()
        try:
            cur.execute('DELETE FROM playlist_items WHERE playlist_id = ?', (playlist_id,))
            cur.execute('DELETE FROM playlists WHERE id = ?', (playlist_id,))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка удаления плейлиста: {e}")
            return False

    def get_playlist_tracks(self, playlist_id: int) -> List[Dict]:
        """Получить треки плейлиста"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT t.* 
            FROM tracks t
            JOIN playlist_items pi ON t.id = pi.track_id
            WHERE pi.playlist_id = ?
            ORDER BY pi.position
        ''', (playlist_id,))
        return [dict(r) for r in cur.fetchall()]

    def add_track_to_playlist(self, playlist_id: int, track_id: int) -> bool:
        """Добавить трек в плейлист"""
        cur = self.conn.cursor()
        try:
            # Проверяем, не добавлен ли уже трек
            cur.execute('''
                SELECT 1 FROM playlist_items 
                WHERE playlist_id = ? AND track_id = ?
            ''', (playlist_id, track_id))
            
            if cur.fetchone():
                print(f"Трек уже есть в плейлисте")
                return False
            
            # Получаем следующую позицию
            cur.execute('''
                SELECT MAX(position) FROM playlist_items 
                WHERE playlist_id = ?
            ''', (playlist_id,))
            row = cur.fetchone()
            position = 0 if row[0] is None else row[0] + 1
            
            # Добавляем трек
            cur.execute('''
                INSERT INTO playlist_items (playlist_id, track_id, position, added_at) 
                VALUES (?, ?, ?, ?)
            ''', (playlist_id, track_id, position, time.time()))
            
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"Ошибка добавления трека в плейлист: {e}")
            return False

    def remove_track_from_playlist(self, playlist_id: int, track_id: int) -> bool:
        """Удалить трек из плейлиста"""
        cur = self.conn.cursor()
        try:
            # Получаем позицию удаляемого трека
            cur.execute('''
                SELECT position FROM playlist_items 
                WHERE playlist_id = ? AND track_id = ?
            ''', (playlist_id, track_id))
            row = cur.fetchone()
            
            if not row:
                return False
            
            position = row['position']
            
            # Удаляем трек
            cur.execute('''
                DELETE FROM playlist_items 
                WHERE playlist_id = ? AND track_id = ?
            ''', (playlist_id, track_id))
            
            # Обновляем позиции оставшихся треков
            cur.execute('''
                UPDATE playlist_items 
                SET position = position - 1 
                WHERE playlist_id = ? AND position > ?
            ''', (playlist_id, position))
            
            self.conn.commit()
            return True
            
        except Exception as e:
            print(f"Ошибка удаления трека из плейлиста: {e}")
            return False

    def rename_playlist(self, playlist_id: int, new_name: str) -> bool:
        """Переименовать плейлист"""
        cur = self.conn.cursor()
        try:
            cur.execute('UPDATE playlists SET name = ? WHERE id = ?', (new_name, playlist_id))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            print(f"Плейлист с именем '{new_name}' уже существует")
            return False

    def update_playlist_description(self, playlist_id: int, description: str) -> bool:
        """Обновить описание плейлиста"""
        cur = self.conn.cursor()
        try:
            cur.execute('UPDATE playlists SET description = ? WHERE id = ?', (description, playlist_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка обновления описания плейлиста: {e}")
            return False

    def get_artists(self) -> List[Dict]:
        """Получить всех исполнителей"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT name, COUNT(*) as track_count 
            FROM tracks 
            WHERE artist IS NOT NULL AND artist != ''
            GROUP BY artist 
            ORDER BY artist
        ''')
        return [dict(r) for r in cur.fetchall()]

    def get_artist_tracks(self, artist: str) -> List[Dict]:
        """Получить треки исполнителя"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT * FROM tracks 
            WHERE artist = ? 
            ORDER BY album, track_number, title
        ''', (artist,))
        return [dict(r) for r in cur.fetchall()]

    def get_albums(self) -> List[Dict]:
        """Получить все альбомы"""
        cur = self.conn.cursor()
        cur.execute('''
            SELECT name as album, artist, track_count 
            FROM albums 
            ORDER BY album
        ''')
        return [dict(r) for r in cur.fetchall()]

    def get_album_tracks(self, album: str, artist: str = None) -> List[Dict]:
        """Получить треки альбома"""
        cur = self.conn.cursor()
        if artist:
            cur.execute('''
                SELECT * FROM tracks 
                WHERE album = ? AND artist = ? 
                ORDER BY track_number, title
            ''', (album, artist))
        else:
            cur.execute('''
                SELECT * FROM tracks 
                WHERE album = ? 
                ORDER BY artist, track_number, title
            ''', (album,))
        return [dict(r) for r in cur.fetchall()]

    def update_track_info(self, track_id: int, title: str = None, artist: str = None, 
                         album: str = None, track_number: int = None) -> bool:
        """Обновить информацию о треке"""
        cur = self.conn.cursor()
        try:
            updates = []
            params = []
            
            if title is not None:
                updates.append("title = ?")
                params.append(title)
            if artist is not None:
                updates.append("artist = ?")
                params.append(artist)
            if album is not None:
                updates.append("album = ?")
                params.append(album)
            if track_number is not None:
                updates.append("track_number = ?")
                params.append(track_number)
            
            if updates:
                params.append(track_id)
                query = f"UPDATE tracks SET {', '.join(updates)} WHERE id = ?"
                cur.execute(query, params)
                self.conn.commit()
                
                # Обновляем статистику
                self._update_artists_stats()
                self._update_albums_stats()
                
                return True
        except Exception as e:
            print(f"Ошибка обновления трека: {e}")
        return False

    def clear_library(self):
        """Очистить всю библиотеку"""
        cur = self.conn.cursor()
        try:
            cur.execute('DELETE FROM tracks')
            cur.execute('DELETE FROM playlist_items')
            cur.execute('DELETE FROM artists')
            cur.execute('DELETE FROM albums')
            self.conn.commit()
            print("Библиотека полностью очищена")
        except Exception as e:
            print(f"Ошибка очистки библиотеки: {e}")
            self.conn.rollback()

    def get_statistics(self) -> Dict:
        """Получить статистику библиотеки"""
        cur = self.conn.cursor()
        
        try:
            # Общее количество треков
            cur.execute('SELECT COUNT(*) FROM tracks')
            total_tracks = cur.fetchone()[0] or 0
            
            # Количество избранных треков
            cur.execute('SELECT COUNT(*) FROM tracks WHERE favorite = 1')
            favorite_tracks = cur.fetchone()[0] or 0
            
            # Количество плейлистов
            cur.execute('SELECT COUNT(*) FROM playlists')
            total_playlists = cur.fetchone()[0] or 0
            
            # Общая длительность
            cur.execute('SELECT SUM(duration_ms) FROM tracks')
            total_duration = cur.fetchone()[0] or 0
            
            # Общее количество прослушиваний
            cur.execute('SELECT SUM(play_count) FROM tracks')
            total_plays = cur.fetchone()[0] or 0
            
            # Уникальные исполнители
            cur.execute('SELECT COUNT(DISTINCT artist) FROM tracks WHERE artist IS NOT NULL AND artist != ""')
            unique_artists = cur.fetchone()[0] or 0
            
            # Уникальные альбомы
            cur.execute('SELECT COUNT(DISTINCT album) FROM tracks WHERE album IS NOT NULL AND album != ""')
            unique_albums = cur.fetchone()[0] or 0
            
            return {
                'total_tracks': total_tracks,
                'favorite_tracks': favorite_tracks,
                'total_playlists': total_playlists,
                'total_duration_ms': total_duration,
                'total_plays': total_plays,
                'unique_artists': unique_artists,
                'unique_albums': unique_albums
            }
            
        except Exception as e:
            print(f"Ошибка получения статистики: {e}")
            return {
                'total_tracks': 0,
                'favorite_tracks': 0,
                'total_playlists': 0,
                'total_duration_ms': 0,
                'total_plays': 0,
                'unique_artists': 0,
                'unique_albums': 0
            }

    def export_library(self, export_path: str = None) -> bool:
        """Экспортировать библиотеку в файл"""
        try:
            if export_path is None:
                export_dir = self.app_data_dir / "exports"
                export_dir.mkdir(exist_ok=True)
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                export_path = str(export_dir / f"library_export_{timestamp}.json")
            
            import json
            
            # Собираем все данные
            data = {
                'tracks': self.get_all_tracks(),
                'playlists': self.get_playlists(),
                'artists': self.get_artists(),
                'albums': self.get_albums(),
                'statistics': self.get_statistics(),
                'export_date': time.time(),
                'export_version': '1.0'
            }
            
            # Записываем в файл
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"Библиотека экспортирована в: {export_path}")
            return True
            
        except Exception as e:
            print(f"Ошибка экспорта библиотеки: {e}")
            return False

    def close(self):
        """Закрыть соединение с базой данных"""
        if self.conn:
            self.conn.close()
            self.conn = None

    def __del__(self):
        """Деструктор для автоматического закрытия соединения"""
        self.close()
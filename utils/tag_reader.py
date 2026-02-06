# utils/tag_reader.py
import os, io, hashlib
from mutagen import File as MutagenFile
from mutagen.id3 import ID3, APIC, TIT2, TPE1, TRCK
from PIL import Image
from pathlib import Path

def get_cache_dir() -> str:
    """Получить папку кеша"""
    app_data_dir = Path.home() / "Documents" / "toporCH player data"
    cache_dir = app_data_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return str(cache_dir)

CACHE_DIR = get_cache_dir()

def _fix_encoding(text):
    """Исправляет иероглифы, если текст был в CP1251, но считан как Latin-1."""
    if not text or not isinstance(text, str):
        return text
    try:
        # Пробуем перекодировать из ошибочного Latin-1 обратно в байты и затем в CP1251
        return text.encode('latin-1').decode('cp1251')
    except (UnicodeEncodeError, UnicodeDecodeError):
        # Если не вышло (текст уже в UTF-8), возвращаем как есть
        return text

def _save_cover_image(image_data: bytes, ext='jpg') -> str:
    h = hashlib.sha1(image_data).hexdigest()
    fname = f"cover_{h}.{ext}"
    path = os.path.abspath(os.path.join(CACHE_DIR, fname))
    if not os.path.exists(path):
        try:
            with open(path, 'wb') as f:
                f.write(image_data)
        except Exception as e:
            print('Ошибка сохранения обложки', e)
    return path

def read_tags(path: str) -> dict:
    result = {
        'title': None,
        'artist': None,
        'album': None,
        'track_number': 0,
        'duration_ms': 0,
        'cover': None
    }
    try:
        audio = MutagenFile(path)
        if audio is None:
            return result
        
        # Длительность
        if hasattr(audio, 'info') and audio.info is not None:
            dur = int(getattr(audio.info, 'length', 0) * 1000)
            result['duration_ms'] = dur
            
        # Теги
        tags = getattr(audio, 'tags', None)
        if tags:
            # Читаем данные
            raw_title = tags.get('TIT2') or tags.get('title')
            raw_artist = tags.get('TPE1') or tags.get('artist') or tags.get('performer')
            raw_album = tags.get('TALB') or tags.get('album')
            raw_track = tags.get('TRCK') or tags.get('tracknumber')

            # Обработка заголовка
            if raw_title:
                t = str(raw_title.text[0]) if hasattr(raw_title, 'text') else str(raw_title)
                result['title'] = _fix_encoding(t)
            
            # Обработка артиста
            if raw_artist:
                a = str(raw_artist.text[0]) if hasattr(raw_artist, 'text') else str(raw_artist)
                result['artist'] = _fix_encoding(a)
                
            # Обработка альбома
            if raw_album:
                al = str(raw_album.text[0]) if hasattr(raw_album, 'text') else str(raw_album)
                result['album'] = _fix_encoding(al)

            # Обработка номера трека
            if raw_track:
                try:
                    tn = str(raw_track.text[0]) if hasattr(raw_track, 'text') else str(raw_track)
                    # Убираем возможный формат "1/10"
                    if '/' in tn:
                        tn = tn.split('/')[0]
                    result['track_number'] = int(tn)
                except (ValueError, AttributeError):
                    result['track_number'] = 0

            # Обложка
            try:
                if 'APIC:' in tags:
                    apic = tags['APIC:']
                    result['cover'] = _save_cover_image(apic.data, 'jpg')
                else:
                    for k in list(tags.keys()):
                        if k.startswith('APIC'):
                            apic = tags[k]
                            data = getattr(apic, 'data', None)
                            if data:
                                result['cover'] = _save_cover_image(data, 'jpg')
                                break
            except Exception:
                pass
                
        # Если тегов нет совсем, используем имя файла
        if not result['title']:
            result['title'] = os.path.basename(path)
            
    except Exception as e:
        print('read_tags error', e)
        
    return result
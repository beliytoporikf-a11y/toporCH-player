**# toporCH Player — краткая документация

## Что это

Локальный аудиоплеер на PySide6 + FFmpeg с библиотекой треков, очередью, плейлистами и системой плагинов.

## Архитектура по верхам

- `main_fixed.py` — точка входа, создаёт `AudioPlayer`, `MusicLibrary`, окно `ToporCHWindow`, инициализирует плагины.

- `audio/player_fixed.py` — плеер: загрузка через FFmpeg, управление состоянием, сигналы в UI.

- `audio/audio_engine_fixed.py` — аудиодвижок на sounddevice: воспроизведение буфера, громкость, перемотка, позиция.
  
- `ui/toporch_window.py` — главное окно и логика UI.
  
- `database/` — библиотека и плейлисты.
  
- `plugins/` — встроенные плагины (пример sample_logger).
  
- `utils/plugin_manager.py` — загрузка/диспетчеризация плагинов.

## Важные сигналы/события плеера
1
- `track_changed(dict)` — новый трек загружен.

- `position_changed(int ms)` — позиция.
  
- `duration_changed(int ms)` — длительность трека.
  
- `state_changed(str)` — `playing|paused|stopped`.
  
- `track_finished()` — трек доиграл.
  


UI слшает эти сигналы и обновляет кнопки, прогресс, подсказки, уведомления, плагины.



## Поведение очереди и повтора

- Если есть `queue_tracks`, она приоритетнее: играет следующий из очереди.
- `repeat_mode`: `one` — тот же трек; `all` — следующий из плейлиста с обёрткой; `none` — стоп в конце.



## Настройки (settings.json в Documents/toporCH player data)

Разделы:

- `audio`: `sample_rate`, `output_device`, `clean_audio`, `crossfeed`.
- `interface`: `dark_theme`, `show_covers`, `animations`, `notifications`.
- `playback`: `crossfade`, `crossfade_duration`, `preload_next`, `gapless` (часть опций пока заглушки).


## FFmpeg

- Ищется локально в `ffmpeg-8.0.1/bin/ffmpeg.exe`, иначе через PATH.
- В onefile сборке папка ffmpeg упакована рядом во временном каталоге `_MEIPASS`.
  

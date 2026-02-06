from __future__ import annotations

from typing import Dict

from PySide6.QtCore import QByteArray, Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer


_SVG_PATHS: Dict[str, str] = {
    "music": "M12 3v10.55a4 4 0 1 0 2 3.45V7h4V3h-6z",
    "album": "M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16zm0-11a3 3 0 1 1 0 6 3 3 0 0 1 0-6z",
    "queue": "M4 6h16v2H4zm0 5h16v2H4zm0 5h10v2H4z",
    "settings": "M19.14 12.94c.04-.31.06-.63.06-.94s-.02-.63-.06-.94l2.03-1.58a.5.5 0 0 0 .12-.64l-1.92-3.32a.5.5 0 0 0-.6-.22l-2.39.96a7.05 7.05 0 0 0-1.63-.94l-.36-2.54a.5.5 0 0 0-.5-.42h-3.84a.5.5 0 0 0-.5.42l-.36 2.54c-.58.24-1.12.55-1.63.94l-2.39-.96a.5.5 0 0 0-.6.22L2.75 8.84a.5.5 0 0 0 .12.64l2.03 1.58c-.04.31-.06.63-.06.94s.02.63.06.94l-2.03 1.58a.5.5 0 0 0-.12.64l1.92 3.32c.13.22.39.31.6.22l2.39-.96c.51.39 1.05.7 1.63.94l.36 2.54c.04.24.25.42.5.42h3.84c.25 0 .46-.18.5-.42l.36-2.54c.58-.24 1.12-.55 1.63-.94l2.39.96c.22.09.47 0 .6-.22l1.92-3.32a.5.5 0 0 0-.12-.64l-2.03-1.58zM12 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z",
    "shuffle": "M16 3h5v5h-2V6.41l-3.3 3.3-1.4-1.42 3.3-3.29H16V3zM3 4h4.59l10 10H21v2h-4.41l-10-10H3V4zm0 14h4.59l3.3-3.29 1.4 1.42-3.3 3.3H3v-2zm13.41 0 2.3-2.29-1.41-1.42-2.3 2.3H16v2h.41z",
    "repeat": "M7 7h10v3l4-4-4-4v3H7c-2.76 0-5 2.24-5 5v2h2V10c0-1.65 1.35-3 3-3zm10 10H7v-3l-4 4 4 4v-3h10c2.76 0 5-2.24 5-5v-2h-2v2c0 1.65-1.35 3-3 3z",
    "repeat_one": "M7 7h10v3l4-4-4-4v3H7c-2.76 0-5 2.24-5 5v2h2V10c0-1.65 1.35-3 3-3zm10 10H7v-3l-4 4 4 4v-3h10c2.76 0 5-2.24 5-5v-2h-2v2c0 1.65-1.35 3-3 3zM12.5 12h-1v-1h2v6h-1z",
    "trash": "M6 19a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V7H6v12zm3.5-9h1v8h-1v-8zm4 0h1v8h-1v-8zM15.5 4l-1-1h-5l-1 1H5v2h14V4z",
    "folder": "M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8l-2-2z",
    "file": "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6zm1 7V3.5L18.5 9H15z",
    "save": "M17 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V7l-4-4zm-5 16a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm3-10H5V5h10v4z",
    "heart": "M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 6 4 4 6.5 4c1.74 0 3.41 1.01 4.22 2.5C11.09 5.01 12.76 4 14.5 4 17 4 19 6 19 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z",
    "heart_outline": "M16.5 3c-1.74 0-3.41 1.01-4.5 2.09C10.91 4.01 9.24 3 7.5 3 5 3 3 5 3 7.5c0 3.78 3.4 6.86 8.55 11.54L12 19.35l.45-.41C17.6 14.36 21 11.28 21 7.5 21 5 19 3 16.5 3zm-4.4 13.55-.1.1-.1-.1C7.14 12.24 4 9.39 4 7.5 4 6.12 5.12 5 6.5 5c1.54 0 3.04 1.18 3.57 2.36h1.87C13.46 6.18 14.96 5 16.5 5 17.88 5 19 6.12 19 7.5c0 1.89-3.14 4.74-6.9 9.05z",
    "play": "M8 5v14l11-7z",
    "pause": "M6 19h4V5H6zm8-14v14h4V5z",
    "next": "M6 18l8.5-6L6 6v12zm9-12h2v12h-2z",
    "prev": "M18 6l-8.5 6L18 18V6zm-11 0h2v12H7z",
    "volume_mute": "M16.5 12l3.5 3.5-1.5 1.5L15 13.5l-3.5 3.5-1.5-1.5L13.5 12 10 8.5l1.5-1.5L15 10.5l3.5-3.5 1.5 1.5L16.5 12zM5 9v6h4l5 5V4L9 9H5z",
    "volume_low": "M5 9v6h4l5 5V4L9 9H5zm10 3a3 3 0 0 0-1-2.24v4.48A3 3 0 0 0 15 12z",
    "volume_medium": "M5 9v6h4l5 5V4L9 9H5zm10 3a5 5 0 0 0-2-4v8a5 5 0 0 0 2-4z",
    "volume_high": "M5 9v6h4l5 5V4L9 9H5zm10 3a7 7 0 0 0-3-5.74v11.48A7 7 0 0 0 15 12z",
    "playlist_add": "M14 10H4v2h10v-2zm0-4H4v2h10V6zm0 8H4v2h10v-2zm2 0v3h3v2h-3v3h-2v-3h-3v-2h3v-3h2z",
}


def _svg_data(name: str, color: str) -> bytes:
    path = _SVG_PATHS.get(name)
    if not path:
        raise KeyError(f"Unknown SVG icon: {name}")
    svg = (
        "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\">"
        f"<path fill=\"{color}\" d=\"{path}\"/>"
        "</svg>"
    )
    return svg.encode("utf-8")


def svg_icon(name: str, color: str = "#FFFFFF", size: int = 18) -> QIcon:
    renderer = QSvgRenderer(QByteArray(_svg_data(name, color)))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)


def svg_pixmap(name: str, color: str = "#FFFFFF", size: int = 18) -> QPixmap:
    return svg_icon(name, color, size).pixmap(QSize(size, size))

"""slides — 终端幻灯片播放器."""

from .parser import parse_file
from .app import SlideApp

__all__ = ["parse_file", "SlideApp"]

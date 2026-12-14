"""ass2ytt: Aegisub .ass -> YouTube styled subtitles (.ytt / srv3)."""
from . import converter, fallback

__version__ = "0.1.0"


def convert(ass, engine="auto", shadow=converter.DEFAULT_SHADOW, converter_path=None):
    """Return .ytt bytes. engine: 'converter' (YTSubConverter, full), 'fallback' (pure Python, partial),
    'auto' (converter if found, else fallback)."""
    if engine == "fallback" or (engine == "auto" and converter.find_converter(converter_path) is None):
        return fallback.convert(ass)
    return converter.convert(ass, shadow, converter_path)

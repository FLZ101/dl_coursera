import re
from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageOption:
    code: str
    name: str
    native: str
    aliases: tuple = ()


LANGUAGES = (
    LanguageOption('en', 'English', 'English', ('eng',)),
    LanguageOption(
        'zh-CN',
        'Chinese (Simplified)',
        '简体中文',
        ('zh', 'zh-hans', 'chinese', 'chinese simplified', 'simplified chinese'),
    ),
    LanguageOption(
        'zh-TW',
        'Chinese (Traditional)',
        '繁體中文',
        ('zh-hant', 'chinese traditional', 'traditional chinese'),
    ),
    LanguageOption('es', 'Spanish', 'Español', ('español', 'espanol', 'castellano')),
    LanguageOption('fr', 'French', 'Français', ('français', 'francais')),
    LanguageOption('de', 'German', 'Deutsch'),
    LanguageOption(
        'pt-BR',
        'Portuguese (Brazil)',
        'Português (Brasil)',
        ('pt', 'pt-br', 'portuguese', 'português', 'portugues'),
    ),
    LanguageOption('ja', 'Japanese', '日本語'),
    LanguageOption('ko', 'Korean', '한국어'),
    LanguageOption('ru', 'Russian', 'Русский'),
    LanguageOption('it', 'Italian', 'Italiano'),
    LanguageOption('ar', 'Arabic', 'العربية'),
    LanguageOption('hi', 'Hindi', 'हिन्दी'),
    LanguageOption('tr', 'Turkish', 'Türkçe', ('turkce', 'türkçe')),
    LanguageOption('nl', 'Dutch', 'Nederlands'),
    LanguageOption('pl', 'Polish', 'Polski'),
    LanguageOption('id', 'Indonesian', 'Bahasa Indonesia'),
    LanguageOption('vi', 'Vietnamese', 'Tiếng Việt', ('tieng viet',)),
    LanguageOption('uk', 'Ukrainian', 'Українська'),
    LanguageOption('cs', 'Czech', 'Čeština', ('čeština', 'cestina')),
    LanguageOption('sv', 'Swedish', 'Svenska'),
    LanguageOption('ro', 'Romanian', 'Română', ('română', 'romana')),
    LanguageOption('el', 'Greek', 'Ελληνικά'),
    LanguageOption('he', 'Hebrew', 'עברית'),
)

_BY_CODE = {option.code: option for option in LANGUAGES}


def _lookup_variants(value):
    base = value.strip().lower().replace('_', ' ')
    base = re.sub(r'\s+', ' ', base)
    variants = {
        base,
        base.replace(' ', '-'),
        base.replace(' ', ''),
        base.replace('(', '').replace(')', ''),
    }
    return variants


_ALIAS_MAP = {}
for _option in LANGUAGES:
    for _value in (
        _option.code,
        _option.name,
        _option.native,
        *_option.aliases,
    ):
        for _variant in _lookup_variants(_value):
            _ALIAS_MAP.setdefault(_variant, _option.code)


def resolve_language(value):
    if value is None:
        return None
    for variant in _lookup_variants(str(value)):
        code = _ALIAS_MAP.get(variant)
        if code is not None:
            return code
    return None


def _looks_like_code(value):
    return re.fullmatch(r'[A-Za-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*', value) is not None


def _canonical_code(value):
    parts = re.split(r'[-_]', value.strip())
    if not parts:
        return value.strip()
    result = [parts[0].lower()]
    for part in parts[1:]:
        if part.isalpha() and len(part) == 4:
            result.append(part.capitalize())
        elif part.isalpha() and len(part) == 2:
            result.append(part.upper())
        else:
            result.append(part)
    return '-'.join(result)


def normalize_subtitle_key(value):
    resolved = resolve_language(value)
    if resolved is not None:
        return resolved.lower()
    text = str(value).strip().lower()
    text = re.sub(r'[\s_]+', '-', text)
    text = re.sub(r'-+', '-', text)
    if _looks_like_code(text):
        return _canonical_code(text).lower()
    return text


def _split_values(value):
    if value is None:
        return []
    if isinstance(value, str):
        tokens = re.split(r'[,;\n]', value)
    else:
        tokens = []
        for item in value:
            if isinstance(item, str):
                tokens.extend(re.split(r'[,;\n]', item))
            elif item is not None:
                tokens.append(str(item))
    return [token.strip() for token in tokens if token.strip()]


class SubtitleLanguageError(ValueError):
    def __init__(self, token):
        self.token = token
        super().__init__(
            "Unknown subtitle language '%s'. "
            'Use a language name like English or a code like en.' % token
        )


def parse_subtitle_languages(value):
    """Parse comma/semicolon-separated names or codes into canonical codes."""

    tokens = _split_values(value)
    if not tokens:
        return None

    if len(tokens) == 1 and tokens[0].lower() in ('auto', 'default', 'none'):
        return None

    result = []
    seen = set()
    for token in tokens:
        if token.lower() in ('auto', 'default', 'none'):
            continue
        resolved = resolve_language(token)
        if resolved is not None:
            code = resolved
        elif _looks_like_code(token):
            code = _canonical_code(token)
        else:
            raise SubtitleLanguageError(token)
        key = normalize_subtitle_key(code)
        if key not in seen:
            seen.add(key)
            result.append(code)

    return result or None


def ui_languages():
    return [
        {
            'code': option.code,
            'name': option.name,
            'native': option.native,
        }
        for option in LANGUAGES
    ]

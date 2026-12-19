def format_duration(seconds):
    seconds = max(0, int(round(seconds or 0)))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return '%d:%02d:%02d' % (hours, minutes, seconds)
    return '%02d:%02d' % (minutes, seconds)


def format_percent(done, total):
    if not total:
        return 0
    return max(0, min(100, int(round(100.0 * done / total))))


def format_progress(done, total):
    if not total:
        return '0 / 0'
    return '%d / %d (%d%%)' % (done, total, format_percent(done, total))


def truncate_text(text, max_length=80):
    if text is None:
        return ''
    if max_length <= 3 or len(text) <= max_length:
        return text
    keep = max_length // 2 - 2
    return text[:keep] + '...' + text[-(max_length - keep - 3) :]


def truncate_path(path, max_length=60):
    return truncate_text(path, max_length=max_length)

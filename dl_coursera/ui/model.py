from dataclasses import dataclass, field

from ..app import (
    FieldError,
    JobConfig,
    JobSnapshot,
    parse_subtitles,
    validate_config,
)
from ..languages import SubtitleLanguageError
from . import messages
from .formatters import format_duration, format_percent, format_progress
from .i18n import normalize_ui_language, translate


@dataclass
class FormState:
    cookies_file: str = ''
    slug: str = ''
    outdir: str = field(default_factory=messages.default_outdir)
    is_spec: bool = False
    include_quiz: bool = False
    subtitle_langs_text: str = ''
    force: bool = False
    errors: dict = field(default_factory=dict)
    disabled: bool = False

    @classmethod
    def from_prefs(cls, prefs, *, outdir=None):
        data = prefs.load() if prefs is not None else {}
        subtitle_langs = data.get('subtitle_langs') or []
        if isinstance(subtitle_langs, list):
            subtitle_text = ','.join(subtitle_langs)
        else:
            subtitle_text = str(subtitle_langs)
        return cls(
            slug=data.get('slug') or '',
            outdir=outdir or data.get('outdir') or messages.default_outdir(),
            is_spec=bool(data.get('is_spec', False)),
            subtitle_langs_text=subtitle_text,
        )

    def to_prefs(self):
        subtitle_langs = parse_subtitles_text(self.subtitle_langs_text)
        return {
            'slug': self.slug.strip(),
            'outdir': self.outdir.strip() or messages.default_outdir(),
            'is_spec': bool(self.is_spec),
            'subtitle_langs': subtitle_langs or [],
        }

    @property
    def show_quiz_warning(self):
        return bool(self.include_quiz)

    def to_config(self, lang='en'):
        language = normalize_ui_language(lang) or 'en'
        self.errors = {}
        subtitle_langs = None
        try:
            subtitle_langs = parse_subtitles(self.subtitle_langs_text.strip() or None)
        except ValueError as exc:
            if isinstance(exc, SubtitleLanguageError):
                message = translate(
                    language,
                    'validation.subtitle_unknown',
                    language=exc.token,
                )
            else:
                message = str(exc)
            self.errors['subtitle_langs'] = message

        config = JobConfig(
            cookies_file=self.cookies_file.strip(),
            slug=self.slug.strip(),
            outdir=self.outdir.strip() or '.',
            is_spec=self.is_spec,
            include_quiz=self.include_quiz,
            subtitle_langs=subtitle_langs,
            force=self.force,
            language=language,
        )

        field_errors = validate_config(config, language)
        for error in field_errors:
            self.errors.setdefault(error.field, error.message)

        if self.errors:
            return None
        return config

    def apply_field_errors(self, errors):
        self.errors = {error.field: error.message for error in errors}

    def to_dict(self):
        return {
            'cookies_file': self.cookies_file,
            'slug': self.slug,
            'outdir': self.outdir,
            'is_spec': self.is_spec,
            'include_quiz': self.include_quiz,
            'subtitle_langs_text': self.subtitle_langs_text,
            'force': self.force,
            'errors': dict(self.errors),
            'disabled': self.disabled,
            'show_quiz_warning': self.show_quiz_warning,
        }


def parse_subtitles_text(text):
    value = (text or '').strip()
    if not value:
        return None
    try:
        return parse_subtitles(value)
    except ValueError:
        return None


@dataclass
class ViewState:
    state: str = 'idle'
    phase: str = None
    status_label: str = messages.STATUS_LABELS['idle']
    elapsed_seconds: float = 0.0
    elapsed_text: str = '00:00'
    can_start: bool = True
    can_cancel: bool = False
    crawl_total: int = 0
    crawl_done: int = 0
    crawl_progress_text: str = '0 / 0'
    download_total: int = 0
    download_done: int = 0
    download_progress_text: str = '0 / 0'
    download_percent: int = 0
    current_activity: str = ''
    logs: list = field(default_factory=list)
    error: dict = None
    summary: dict = None
    output_path: str = ''

    @classmethod
    def from_snapshot(cls, snapshot: JobSnapshot):
        state = snapshot.state
        running = state == 'running'
        if running:
            status_label = messages.STATUS_LABELS.get(
                snapshot.phase, messages.STATUS_LABELS['idle']
            )
        else:
            status_label = messages.STATUS_LABELS.get(
                state, messages.STATUS_LABELS['idle']
            )

        error = None
        if snapshot.error is not None:
            error = {
                'title': snapshot.error.title,
                'detail': snapshot.error.detail,
                'hint': snapshot.error.hint,
            }

        summary = None
        output_path = ''
        if snapshot.summary is not None:
            failures = [
                {
                    'url': failure.get('url', ''),
                    'filename': failure.get('filename', ''),
                }
                for failure in snapshot.summary.failures
            ]
            summary = {
                'output_dir': snapshot.summary.output_dir,
                'total_downloads': snapshot.summary.total_downloads,
                'completed_downloads': snapshot.summary.completed_downloads,
                'failed_downloads': failures,
                'elapsed': snapshot.summary.elapsed,
                'elapsed_text': format_duration(snapshot.summary.elapsed),
            }
            output_path = snapshot.summary.output_dir

        return cls(
            state=state,
            phase=snapshot.phase,
            status_label=status_label,
            elapsed_seconds=snapshot.elapsed,
            elapsed_text=format_duration(snapshot.elapsed),
            can_start=not running,
            can_cancel=running,
            crawl_total=snapshot.crawl_total,
            crawl_done=snapshot.crawl_done,
            crawl_progress_text=format_progress(
                snapshot.crawl_done, snapshot.crawl_total
            ),
            download_total=snapshot.download_total,
            download_done=snapshot.download_done,
            download_progress_text=format_progress(
                snapshot.download_done, snapshot.download_total
            ),
            download_percent=format_percent(
                snapshot.download_done, snapshot.download_total
            ),
            current_activity=snapshot.current_activity,
            logs=list(snapshot.logs),
            error=error,
            summary=summary,
            output_path=output_path,
        )

    def to_dict(self):
        return {
            'state': self.state,
            'phase': self.phase,
            'status_label': self.status_label,
            'elapsed_seconds': self.elapsed_seconds,
            'elapsed_text': self.elapsed_text,
            'can_start': self.can_start,
            'can_cancel': self.can_cancel,
            'crawl_total': self.crawl_total,
            'crawl_done': self.crawl_done,
            'crawl_progress_text': self.crawl_progress_text,
            'download_total': self.download_total,
            'download_done': self.download_done,
            'download_progress_text': self.download_progress_text,
            'download_percent': self.download_percent,
            'current_activity': self.current_activity,
            'logs': list(self.logs),
            'error': self.error,
            'summary': self.summary,
            'output_path': self.output_path,
        }


__all__ = [
    'FieldError',
    'FormState',
    'ViewState',
    'parse_subtitles_text',
]

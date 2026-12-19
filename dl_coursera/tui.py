import queue

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.css.query import NoMatches
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Checkbox,
    Input,
    Label,
    ProgressBar,
    RichLog,
    Select,
    SelectionList,
    Static,
)
from textual.widgets.selection_list import Selection

from .app import JobController, LogEvent
from .languages import LANGUAGES, resolve_language
from .ui import messages
from .ui.model import FormState, ViewState
from .ui.prefs import PrefsStore


class ConfirmScreen(ModalScreen[bool]):
    BINDINGS = [
        Binding('escape', 'choose_no', 'Cancel'),
        Binding('enter', 'choose_yes', 'Continue'),
    ]

    DEFAULT_CSS = """
    ConfirmScreen {
        align: center middle;
    }
    #confirm-box {
        width: 70;
        height: auto;
        border: round $warning;
        padding: 1 2;
        background: $surface;
    }
    #confirm-message {
        margin-bottom: 1;
    }
    #confirm-buttons {
        height: auto;
        align-horizontal: right;
    }
    #confirm-buttons Button {
        margin-left: 1;
    }
    """

    def __init__(self, message):
        super().__init__()
        self._message = message

    def compose(self) -> ComposeResult:
        with Vertical(id='confirm-box'):
            yield Static(self._message, id='confirm-message', markup=False)
            with Horizontal(id='confirm-buttons'):
                yield Button('Cancel', id='confirm-no')
                yield Button('Continue', variant='primary', id='confirm-yes')

    @on(Button.Pressed, '#confirm-yes')
    def _yes(self):
        self.dismiss(True)

    @on(Button.Pressed, '#confirm-no')
    def _no(self):
        self.dismiss(False)

    def action_choose_yes(self):
        self.dismiss(True)

    def action_choose_no(self):
        self.dismiss(False)


class HelpScreen(ModalScreen[None]):
    BINDINGS = [
        Binding('escape', 'close', 'Close'),
        Binding('enter', 'close', 'Close'),
    ]

    DEFAULT_CSS = """
    HelpScreen {
        align: center middle;
    }
    #help-box {
        width: 76;
        height: auto;
        max-height: 90%;
        border: round $primary;
        padding: 1 2;
        background: $surface;
    }
    #help-text {
        margin-bottom: 1;
    }
    """

    def compose(self) -> ComposeResult:
        text = (
            'dl_coursera TUI\n\n'
            'Tab / Shift+Tab   Move focus between fields\n'
            'Enter             Submit the form / activate buttons\n'
            'Esc               Cancel the running job\n'
            'F1                Show this help\n'
            'Ctrl+Q            Quit\n\n'
            'Download flow:\n'
            '  1. Select a cookies file exported from your browser.\n'
            '  2. Enter the course or specialization slug.\n'
            '  3. Optionally choose subtitles, quizzes, or force re-download.\n'
            '  4. Press Enter or activate Start download.\n\n'
            'Quiz warning:\n'
            '  ' + messages.QUIZ_WARNING + '\n\n'
            'Troubleshooting:\n'
            '  ' + messages.TROUBLESHOOTING_URL
        )
        with Vertical(id='help-box'):
            yield Static(text, id='help-text', markup=False)
            yield Button('Close', variant='primary', id='help-close')

    @on(Button.Pressed, '#help-close')
    def _close_button(self):
        self.dismiss()

    def action_close(self):
        self.dismiss()


class TuiApp(App):
    TITLE = 'dl_coursera'

    BINDINGS = [
        Binding('f1', 'help', 'Help'),
        Binding('ctrl+q', 'request_quit', 'Quit'),
        Binding('escape', 'cancel_job', 'Cancel job', show=False),
    ]

    CSS = """
    Screen {
        layout: vertical;
    }
    #topbar {
        height: auto;
        padding: 0 1;
        background: $panel;
        border-bottom: solid $border;
    }
    #app-title {
        text-style: bold;
        width: 1fr;
    }
    #status-pill {
        width: auto;
        padding: 0 1;
        color: $text;
    }
    #status-pill.state-done {
        color: $success;
        text-style: bold;
    }
    #status-pill.state-failed {
        color: $error;
        text-style: bold;
    }
    #status-pill.state-crawling, #status-pill.state-downloading {
        color: $accent;
        text-style: bold;
    }
    #main {
        height: 1fr;
        layout: horizontal;
    }
    #config-panel {
        width: 42%;
        height: 1fr;
        border: round $primary;
        padding: 0 1;
    }
    #config-scroll {
        height: 1fr;
    }
    #progress-panel {
        width: 1fr;
        height: 1fr;
        border: round $secondary;
        padding: 0 1;
    }
    .section-title {
        text-style: bold;
        color: $accent;
        margin-top: 1;
    }
    .field-label {
        margin-top: 1;
    }
    .hint {
        color: $text-muted;
        height: auto;
    }
    .warning {
        color: $warning;
        height: auto;
        margin-top: 0;
    }
    .error {
        color: $error;
        height: auto;
    }
    Input, Select {
        margin-bottom: 0;
    }
    #subtitles-list {
        height: 6;
        border: solid $border;
        margin-bottom: 0;
    }
    Checkbox {
        height: auto;
        margin-top: 0;
    }
    #actions {
        height: auto;
        margin-top: 1;
        margin-bottom: 1;
    }
    #actions Button {
        margin-right: 1;
    }
    #progress-head {
        width: 100%;
        height: auto;
    }
    #progress-title {
        width: 1fr;
        text-style: bold;
    }
    #elapsed {
        width: auto;
    }
    #status-text {
        height: auto;
        margin-bottom: 1;
    }
    #idle-hint {
        color: $text-muted;
        height: auto;
        margin-bottom: 1;
    }
    ProgressBar {
        margin-bottom: 1;
    }
    #result-box {
        height: auto;
        border: round $border;
        padding: 0 1;
        margin-bottom: 1;
    }
    #result-title {
        text-style: bold;
    }
    #result-detail, #result-hint, #result-summary {
        height: auto;
    }
    #result-box.result-done {
        border: round $success;
    }
    #result-box.result-failed {
        border: round $error;
    }
    #log-head {
        width: 100%;
        height: auto;
    }
    #log-title {
        width: 1fr;
        text-style: bold;
    }
    #log {
        height: 1fr;
        border: solid $border;
        padding: 0 1;
    }
    #footer {
        height: auto;
        padding: 0 1;
        color: $text-muted;
        background: $panel;
    }
    """

    def __init__(self, *, controller=None, prefs=None):
        super().__init__()
        self.controller = controller or JobController()
        self.prefs = prefs or PrefsStore()
        self._events = queue.Queue()
        self._listener = self._on_controller_event
        self.controller.add_listener(self._listener)
        self._cancel_requested = False
        self._last_log_len = 0
        self._closing = False

    def _on_controller_event(self, event):
        self._events.put(event)

    def compose(self) -> ComposeResult:
        with Horizontal(id='topbar'):
            yield Static('dl_coursera', id='app-title')
            yield Static('Ready', id='status-pill')
        with Horizontal(id='main'):
            with Vertical(id='config-panel'):
                with VerticalScroll(id='config-scroll'):
                    yield Static('Access', classes='section-title')
                    yield Label('Cookies file', classes='field-label')
                    yield Input(
                        placeholder='/path/to/cookies.txt',
                        id='cookies',
                        compact=True,
                    )
                    yield Static(messages.COOKIES_HELP, classes='hint')
                    yield Static('Course', classes='section-title')
                    yield Label('Slug', classes='field-label')
                    yield Input(
                        placeholder='learning-how-to-learn',
                        id='slug',
                        compact=True,
                    )
                    yield Label('Type', classes='field-label')
                    yield Select(
                        options=[
                            ('Course', 'course'),
                            ('Specialization', 'spec'),
                        ],
                        value='course',
                        allow_blank=False,
                        id='mode',
                        compact=True,
                    )
                    yield Static('Output & options', classes='section-title')
                    yield Label('Output directory', classes='field-label')
                    yield Input(id='outdir', compact=True)
                    yield Label('Subtitles (optional)', classes='field-label')
                    yield SelectionList(
                        *[
                            Selection(
                                '%s (%s)' % (option.name, option.code),
                                option.code,
                            )
                            for option in LANGUAGES
                        ],
                        id='subtitles-list',
                    )
                    yield Label('Other languages (optional)', classes='field-label')
                    yield Input(
                        placeholder='e.g. cs, ro, Swedish',
                        id='subtitles-custom',
                        compact=True,
                    )
                    yield Static(messages.SUBTITLES_HELP, classes='hint')
                    yield Checkbox('Include quizzes', id='quiz')
                    yield Static(
                        messages.QUIZ_WARNING,
                        id='quiz-warning',
                        classes='warning',
                    )
                    yield Checkbox('Force re-download', id='force')
                    yield Static('', id='form-errors', classes='error')
                with Horizontal(id='actions'):
                    yield Button(
                        messages.START_LABEL,
                        variant='primary',
                        id='start',
                    )
                    yield Button(
                        messages.CANCEL_LABEL,
                        variant='error',
                        id='cancel',
                        disabled=True,
                    )
                    yield Button(messages.QUIT_LABEL, id='quit')

            with Vertical(id='progress-panel'):
                with Horizontal(id='progress-head'):
                    yield Static('Progress', id='progress-title')
                    yield Static('00:00', id='elapsed')
                yield Static('Ready when you are.', id='status-text')
                yield Static(
                    'Fill in the form and press Enter or Start download.',
                    id='idle-hint',
                )
                yield Label('Crawl', classes='field-label')
                yield ProgressBar(
                    total=100,
                    show_percentage=False,
                    show_eta=False,
                    id='crawl-progress',
                )
                yield Static('0 / 0', id='crawl-text')
                yield Label('Download', classes='field-label')
                yield ProgressBar(
                    total=100,
                    show_percentage=False,
                    show_eta=False,
                    id='download-progress',
                )
                yield Static('0 / 0', id='download-text')
                yield Label('Current: —', id='activity')
                with Vertical(id='result-box'):
                    yield Static('', id='result-title')
                    yield Static('', id='result-detail')
                    yield Static('', id='result-hint')
                    yield Static('', id='result-summary')
                with Horizontal(id='log-head'):
                    yield Static('Activity log', id='log-title')
                    yield Checkbox(
                        'Auto-scroll',
                        value=True,
                        id='autoscroll',
                    )
                yield RichLog(
                    id='log',
                    max_lines=1000,
                    auto_scroll=True,
                    markup=False,
                    highlight=False,
                    wrap=True,
                    min_width=1,
                )
        yield Static(
            'Tab focus · Enter submit · Esc cancel · F1 help · Ctrl+Q quit',
            id='footer',
        )

    def on_mount(self):
        form = FormState.from_prefs(self.prefs)
        self._set_form(form)
        self._update_quiz_warning()
        self.query_one('#result-box', Vertical).display = False
        self.set_interval(0.25, self._refresh_view)
        self.query_one('#cookies', Input).focus()

    def on_unmount(self):
        self._closing = True
        self.controller.remove_listener(self._listener)

    def _set_form(self, form):
        self.query_one('#cookies', Input).value = form.cookies_file
        self.query_one('#slug', Input).value = form.slug
        self.query_one('#outdir', Input).value = form.outdir
        self.query_one('#mode', Select).value = 'spec' if form.is_spec else 'course'
        self.query_one('#quiz', Checkbox).value = bool(form.include_quiz)
        self.query_one('#force', Checkbox).value = bool(form.force)

        subtitles_list = self.query_one('#subtitles-list', SelectionList)
        for code in list(subtitles_list.selected):
            subtitles_list.deselect(code)
        custom_codes = []
        for raw in [
            part.strip() for part in form.subtitle_langs_text.split(',') if part.strip()
        ]:
            resolved = resolve_language(raw)
            if resolved is not None:
                subtitles_list.select(resolved)
            else:
                custom_codes.append(raw)
        self.query_one('#subtitles-custom', Input).value = ', '.join(custom_codes)

    def _collect_form(self):
        selected_subtitles = list(
            self.query_one('#subtitles-list', SelectionList).selected
        )
        custom_subtitles = self.query_one('#subtitles-custom', Input).value.strip()
        if custom_subtitles:
            selected_subtitles.append(custom_subtitles)
        return FormState(
            cookies_file=self.query_one('#cookies', Input).value.strip(),
            slug=self.query_one('#slug', Input).value.strip(),
            outdir=self.query_one('#outdir', Input).value.strip(),
            is_spec=self.query_one('#mode', Select).value == 'spec',
            include_quiz=self.query_one('#quiz', Checkbox).value,
            subtitle_langs_text=','.join(selected_subtitles),
            force=self.query_one('#force', Checkbox).value,
        )

    def _update_quiz_warning(self):
        show = self.query_one('#quiz', Checkbox).value
        warning = self.query_one('#quiz-warning', Static)
        warning.display = show
        if show:
            warning.update(messages.QUIZ_WARNING)

    def _focus_error_field(self, errors):
        mapping = {
            'cookies_file': '#cookies',
            'slug': '#slug',
            'outdir': '#outdir',
            'subtitle_langs': '#subtitles-custom',
        }
        for field in mapping:
            if field in errors:
                self.query_one(mapping[field], Input).focus()
                return

    def _show_form_errors(self, errors):
        lines = [error for error in errors.values()]
        self.query_one('#form-errors', Static).update('\n'.join(lines))
        self._focus_error_field(errors)

    def _clear_form_errors(self):
        self.query_one('#form-errors', Static).update('')

    def _submit_form(self):
        if self.controller.is_running:
            return
        form = self._collect_form()
        config = form.to_config()
        if config is None:
            self._show_form_errors(form.errors)
            return
        self._clear_form_errors()
        if form.include_quiz:
            self.push_screen(
                ConfirmScreen(messages.QUIZ_CONFIRM),
                lambda confirmed: (
                    self._start_job(form, config) if confirmed else None
                ),
            )
        else:
            self._start_job(form, config)

    def _start_job(self, form, config):
        self.prefs.update(**form.to_prefs())
        self._cancel_requested = False
        self.query_one('#log', RichLog).clear()
        self._last_log_len = 0
        while True:
            try:
                self._events.get_nowait()
            except queue.Empty:
                break
        try:
            self.controller.start(config)
        except RuntimeError as exc:
            self._show_form_errors({'job': str(exc)})
            return
        self._refresh_view()

    def _cancel_job(self):
        if self.controller.is_running:
            self._cancel_requested = True
            self.controller.cancel()
            self.query_one('#cancel', Button).disabled = True
            self.query_one('#status-text', Static).update(messages.CANCELING_LABEL)

    @on(Button.Pressed, '#start')
    def _start_button(self):
        self._submit_form()

    @on(Button.Pressed, '#cancel')
    def _cancel_button(self):
        self._cancel_job()

    @on(Button.Pressed, '#quit')
    def _quit_button(self):
        self.action_request_quit()

    @on(Input.Submitted)
    def _input_submitted(self, event):
        event.stop()
        self._submit_form()

    @on(Checkbox.Changed, '#quiz')
    def _quiz_changed(self, event):
        self._update_quiz_warning()

    @on(Checkbox.Changed, '#autoscroll')
    def _autoscroll_changed(self, event):
        self.query_one('#log', RichLog).auto_scroll = event.value

    def action_help(self):
        self.push_screen(HelpScreen())

    def action_cancel_job(self):
        self._cancel_job()

    def action_request_quit(self):
        if self.controller.is_running:

            def _confirmed(confirmed):
                if confirmed:
                    self.controller.cancel()
                    self.exit()

            self.push_screen(
                ConfirmScreen('A download is running. Cancel it and quit?'),
                _confirmed,
            )
        else:
            self.exit()

    def _drain_events(self):
        log = self.query_one('#log', RichLog)
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            if isinstance(event, LogEvent):
                log.write(event.line)

    def _set_form_disabled(self, disabled):
        for widget_id, widget_type in [
            ('#cookies', Input),
            ('#slug', Input),
            ('#outdir', Input),
            ('#subtitles-list', SelectionList),
            ('#subtitles-custom', Input),
            ('#mode', Select),
            ('#quiz', Checkbox),
            ('#force', Checkbox),
            ('#start', Button),
        ]:
            self.query_one(widget_id, widget_type).disabled = disabled

    def _render_view(self, view):
        state = view.state
        running = state == 'running'

        status_pill = self.query_one('#status-pill', Static)
        status_pill.update(view.status_label)
        for class_name in [
            'state-idle',
            'state-crawling',
            'state-downloading',
            'state-done',
            'state-failed',
            'state-cancelled',
        ]:
            status_pill.remove_class(class_name)
        status_pill.add_class('state-' + state)

        self.query_one('#elapsed', Static).update(view.elapsed_text)

        if running:
            if view.phase == 'downloading':
                status_text = 'Downloading course materials...'
            else:
                status_text = 'Crawling course structure...'
        elif state == 'done':
            status_text = 'Download complete.'
        elif state == 'failed':
            status_text = 'Download failed.'
        elif state == 'cancelled':
            status_text = 'Download cancelled.'
        else:
            status_text = 'Ready when you are.'

        self.query_one('#status-text', Static).update(status_text)
        idle_hint = self.query_one('#idle-hint', Static)
        idle_hint.display = state == 'idle'

        crawl_percent = (
            min(100.0, 100.0 * view.crawl_done / view.crawl_total)
            if view.crawl_total
            else 0.0
        )
        self.query_one('#crawl-progress', ProgressBar).update(progress=crawl_percent)
        self.query_one('#crawl-text', Static).update(view.crawl_progress_text)
        self.query_one('#download-progress', ProgressBar).update(
            progress=float(view.download_percent)
        )
        self.query_one('#download-text', Static).update(view.download_progress_text)
        activity = view.current_activity or '—'
        self.query_one('#activity', Label).update('Current: ' + activity)

        result_box = self.query_one('#result-box', Vertical)
        if running or state == 'idle':
            result_box.display = False
        else:
            result_box.display = True
            result_box.remove_class('result-done', 'result-failed')
            if state == 'done':
                result_box.add_class('result-done')
            elif state == 'failed':
                result_box.add_class('result-failed')

            if state == 'done':
                title = 'Download complete'
                detail = 'All requested files are up to date.'
                hint = ''
            else:
                error = view.error or {}
                if state == 'cancelled':
                    title = 'Download cancelled'
                else:
                    title = error.get('title') or 'Download failed'
                detail = error.get('detail') or ''
                hint = error.get('hint') or ''

            self.query_one('#result-title', Static).update(title)
            self.query_one('#result-detail', Static).update(detail)
            self.query_one('#result-hint', Static).update(hint)

            summary_lines = []
            summary = view.summary
            if summary:
                summary_lines.append(
                    'Completed %d of %d download(s) in %s.'
                    % (
                        summary['completed_downloads'],
                        summary['total_downloads'],
                        summary['elapsed_text'],
                    )
                )
                if summary.get('output_dir'):
                    summary_lines.append('Output: ' + summary['output_dir'])
                for failure in summary.get('failed_downloads', []):
                    label = failure.get('filename') or failure.get('url') or ''
                    summary_lines.append('Failed: ' + label)
            self.query_one('#result-summary', Static).update('\n'.join(summary_lines))

        self._set_form_disabled(running)
        cancel_button = self.query_one('#cancel', Button)
        cancel_button.disabled = (not view.can_cancel) or self._cancel_requested
        if not running:
            self._cancel_requested = False

    def _refresh_view(self):
        if self._closing:
            return
        if len(self.screen_stack) > 1:
            return
        try:
            self._drain_events()
            snapshot = self.controller.snapshot()
            view = ViewState.from_snapshot(snapshot)
            self._render_view(view)
        except NoMatches:
            return


def main():
    TuiApp().run()


if __name__ == '__main__':
    main()

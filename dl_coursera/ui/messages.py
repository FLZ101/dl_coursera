import os

APP_TITLE = 'dl_coursera'

TROUBLESHOOTING_URL = 'https://github.com/FLZ101/dl_coursera#troubleshooting'

QUIZ_WARNING = (
    'Crawling quizzes may start a real quiz attempt on your Coursera account. '
    'Leave unchecked unless you need quiz content.'
)

QUIZ_CONFIRM = (
    'Include quizzes?\n\n'
    'Crawling quizzes may start a real quiz attempt on your Coursera account. '
    'Do you want to continue?'
)

SUBTITLES_HELP = (
    'Comma-separated language codes without spaces, e.g. en,zh-CN. '
    'Leave empty for the default: the only available language, or English if available.'
)

COOKIES_HELP = (
    'Sign in to Coursera in your browser, export cookies with a browser extension, '
    'then select the exported file.'
)

START_LABEL = 'Start download'
CANCEL_LABEL = 'Cancel'
QUIT_LABEL = 'Quit app'
CANCELING_LABEL = 'Canceling...'

STATUS_LABELS = {
    'idle': 'Ready',
    'crawling': 'Crawling...',
    'downloading': 'Downloading...',
    'done': 'Complete',
    'failed': 'Failed',
    'cancelled': 'Cancelled',
}


def default_outdir():
    return os.path.join(os.path.expanduser('~'), 'Downloads', 'dl_coursera')

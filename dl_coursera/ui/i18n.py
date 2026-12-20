"""Translations for the web GUI and shared user-facing messages.

Add a new language by adding an entry to SUPPORTED_UI_LANGUAGES and a
translation dictionary to _TRANSLATIONS.
"""

SUPPORTED_UI_LANGUAGES = (
    {'code': 'en', 'label': 'English'},
    {'code': 'zh-CN', 'label': '简体中文'},
)

DEFAULT_UI_LANGUAGE = 'en'


def normalize_ui_language(value):
    if not value:
        return None
    text = str(value).strip().lower().replace('_', '-')
    if text.startswith('zh'):
        return 'zh-CN'
    if text.startswith('en'):
        return 'en'
    return None


def language_from_accept_header(header):
    if not header:
        return None
    for part in str(header).split(','):
        tag = part.split(';', 1)[0].strip()
        language = normalize_ui_language(tag)
        if language is not None:
            return language
    return None


_EN = {
    'theme.to_dark': 'Dark mode',
    'theme.to_light': 'Light mode',
    'quit_app': 'Quit app',
    'language_label': 'Language',
    'access.heading': 'Access',
    'cookies_file': 'Cookies file',
    'cookies_placeholder': '/path/to/cookies.txt',
    'upload': 'Upload',
    'cookies_status_none': 'No cookies file selected',
    'cookies_status_upload': 'Selected for upload: {name}',
    'cookies_status_path': 'Using path: {path}',
    'cookies_help': (
        'Sign in to Coursera in your browser, export cookies with a browser '
        'extension, then select the exported file.'
    ),
    'course.heading': 'Course',
    'slug_label': 'Slug',
    'slug_placeholder': 'learning-how-to-learn',
    'type_label': 'Type',
    'mode.course': 'Course',
    'mode.spec': 'Specialization',
    'output.heading': 'Output & options',
    'outdir_label': 'Output directory',
    'subtitles_label': 'Subtitles (optional)',
    'subtitles_other_label': 'Other languages (optional)',
    'subtitles_other_placeholder': 'e.g. cs, ro, Swedish',
    'subtitles_help': (
        'Choose one or more languages, or leave empty for the default: '
        'the only available language, or English if available. '
        'You can also type language names or codes such as English, Swedish, or zh-CN.'
    ),
    'include_quiz': 'Include quizzes',
    'quiz_warning': (
        'Crawling quizzes may start a real quiz attempt on your Coursera account. '
        'Leave unchecked unless you need quiz content.'
    ),
    'quiz_confirm': (
        'Include quizzes?\n\n'
        'Crawling quizzes may start a real quiz attempt on your Coursera account. '
        'Do you want to continue?'
    ),
    'force_download': 'Force re-download',
    'force_hint': 'Ignore existing files and download everything again.',
    'start_download': 'Start download',
    'cancel': 'Cancel',
    'progress.heading': 'Progress',
    'connection_lost': (
        'Connection to the local app was lost. Is the executable still running?'
    ),
    'idle_hint': 'Fill in the form and click Start download.',
    'crawl_label': 'Crawl',
    'download_label': 'Download',
    'current_label': 'Current:',
    'log.heading': 'Activity log',
    'auto_scroll': 'Auto-scroll',
    'status.ready': 'Ready when you are.',
    'status.crawling': 'Crawling course structure...',
    'status.downloading': 'Downloading course materials...',
    'status.done': 'Download complete.',
    'status.failed': 'Download failed.',
    'status.cancelled': 'Download cancelled.',
    'status.canceling': 'Canceling...',
    'status.pill.idle': 'Ready',
    'status.pill.crawling': 'Crawling...',
    'status.pill.downloading': 'Downloading...',
    'status.pill.done': 'Complete',
    'status.pill.failed': 'Failed',
    'status.pill.cancelled': 'Cancelled',
    'status.fix_fields': 'Please fix the highlighted fields.',
    'status.could_not_start': 'Could not start the download.',
    'status.local_server_unreachable': 'Could not reach the local server.',
    'server_stopped': 'Server stopped. You can close this tab.',
    'could_not_open_folder': 'Could not open folder',
    'result.done_title': 'Download complete',
    'result.done_detail': 'All requested files are up to date.',
    'result.cancelled_title': 'Download cancelled',
    'result.failed_title': 'Download failed',
    'copy_path': 'Copy path',
    'open_folder': 'Open folder',
    'troubleshooting_link': 'Troubleshooting guide',
    'troubleshooting_url': 'https://github.com/FLZ101/dl_coursera#troubleshooting',
    'summary.completed': 'Completed {completed} of {total} download(s) in {elapsed}.',
    'failure.unknown': 'Unknown failure',
    'validation.cookies_missing': 'Select a cookies file',
    'validation.cookies_not_exist': 'Cookies file does not exist',
    'validation.slug_missing': 'Enter a course or specialization slug',
    'validation.slug_separator': 'Slug must not contain path separators',
    'validation.outdir_missing': 'Choose an output directory',
    'validation.subtitle_unknown': (
        "Unknown subtitle language '{language}'. "
        'Use a language name like English or a code like en.'
    ),
    'errors.cookies.title': 'Cookies expired',
    'errors.cookies.detail': 'The cookies.txt expired',
    'errors.cookies.hint': (
        'Export a fresh cookies file from your browser while signed in to Coursera.'
    ),
    'errors.spec.title': 'Specialization not found',
    'errors.spec.detail': 'The specialization {slug} does not exist',
    'errors.spec.hint': (
        'Check the specialization slug in the Coursera URL and make sure you are enrolled.'
    ),
    'errors.course.title': 'Course not found',
    'errors.course.detail': 'The course {slug} does not exist',
    'errors.course.hint': (
        'Check the course slug in the Coursera URL and make sure you are enrolled.'
    ),
    'errors.crawl.title': 'Crawling incomplete',
    'errors.crawl.detail': 'Crawling failed: {count} task(s) failed',
    'errors.crawl.hint': (
        'Some course items could not be fetched. Check the log and try again.'
    ),
    'errors.timeout.title': 'Network timeout',
    'errors.timeout.hint': 'Check your internet connection and try again.',
    'errors.network.title': 'Network error',
    'errors.network.hint': (
        'Check your internet connection, enrollment, and cookies file.'
    ),
    'errors.failed.title': 'Download failed',
    'errors.failed.hint': (
        'See the log for details and the troubleshooting guide in the README.'
    ),
    'errors.download_detail': '{count} download(s) failed. See the log for details.',
    'errors.download_hint': (
        'Check your connection, cookies, and the failed URLs below.'
    ),
    'errors.unexpected.title': 'Unexpected error',
    'errors.unexpected.hint': (
        'See the log for details and the troubleshooting guide in the README.'
    ),
    'language.en': 'English',
    'language.zh-CN': 'Chinese (Simplified)',
    'language.zh-TW': 'Chinese (Traditional)',
    'language.es': 'Spanish',
    'language.fr': 'French',
    'language.de': 'German',
    'language.pt-BR': 'Portuguese (Brazil)',
    'language.ja': 'Japanese',
    'language.ko': 'Korean',
    'language.ru': 'Russian',
    'language.it': 'Italian',
    'language.ar': 'Arabic',
    'language.hi': 'Hindi',
    'language.tr': 'Turkish',
    'language.nl': 'Dutch',
    'language.pl': 'Polish',
    'language.id': 'Indonesian',
    'language.vi': 'Vietnamese',
    'language.uk': 'Ukrainian',
    'language.cs': 'Czech',
    'language.sv': 'Swedish',
    'language.ro': 'Romanian',
    'language.el': 'Greek',
    'language.he': 'Hebrew',
}

_ZH_CN = {
    'theme.to_dark': '深色模式',
    'theme.to_light': '浅色模式',
    'quit_app': '退出应用',
    'language_label': '语言',
    'access.heading': '访问',
    'cookies_file': 'Cookies 文件',
    'cookies_placeholder': '/path/to/cookies.txt',
    'upload': '上传',
    'cookies_status_none': '未选择 Cookies 文件',
    'cookies_status_upload': '已选择上传：{name}',
    'cookies_status_path': '使用路径：{path}',
    'cookies_help': '在浏览器中登录 Coursera，使用浏览器扩展导出 Cookies，然后选择导出的文件。',
    'course.heading': '课程',
    'slug_label': 'Slug',
    'slug_placeholder': 'learning-how-to-learn',
    'type_label': '类型',
    'mode.course': '课程',
    'mode.spec': '专项课程',
    'output.heading': '输出与选项',
    'outdir_label': '输出目录',
    'subtitles_label': '字幕（可选）',
    'subtitles_other_label': '其他语言（可选）',
    'subtitles_other_placeholder': '例如：cs, ro, Swedish',
    'subtitles_help': (
        '选择一个或多个语言，留空则使用默认：唯一可用的语言，或英语（如可用）。'
        '也可以输入语言名称或代码，例如 English、Swedish 或 zh-CN。'
    ),
    'include_quiz': '包含测验',
    'quiz_warning': '抓取测验可能会在你的 Coursera 账户中开始一次真实的测验尝试。除非需要测验内容，否则请不要勾选。',
    'quiz_confirm': '包含测验？\n\n抓取测验可能会在你的 Coursera 账户中开始一次真实的测验尝试。是否继续？',
    'force_download': '强制重新下载',
    'force_hint': '忽略已有文件并重新下载全部内容。',
    'start_download': '开始下载',
    'cancel': '取消',
    'progress.heading': '进度',
    'connection_lost': '与本地应用的连接已断开。可执行程序是否仍在运行？',
    'idle_hint': '填写表单并点击“开始下载”。',
    'crawl_label': '抓取',
    'download_label': '下载',
    'current_label': '当前：',
    'log.heading': '活动日志',
    'auto_scroll': '自动滚动',
    'status.ready': '准备就绪。',
    'status.crawling': '正在抓取课程结构...',
    'status.downloading': '正在下载课程资料...',
    'status.done': '下载完成。',
    'status.failed': '下载失败。',
    'status.cancelled': '下载已取消。',
    'status.canceling': '正在取消...',
    'status.pill.idle': '就绪',
    'status.pill.crawling': '抓取中...',
    'status.pill.downloading': '下载中...',
    'status.pill.done': '完成',
    'status.pill.failed': '失败',
    'status.pill.cancelled': '已取消',
    'status.fix_fields': '请修正高亮显示的字段。',
    'status.could_not_start': '无法开始下载。',
    'status.local_server_unreachable': '无法连接到本地服务器。',
    'server_stopped': '服务器已停止，可以关闭此标签页。',
    'could_not_open_folder': '无法打开文件夹',
    'result.done_title': '下载完成',
    'result.done_detail': '所有请求的文件均已是最新。',
    'result.cancelled_title': '下载已取消',
    'result.failed_title': '下载失败',
    'copy_path': '复制路径',
    'open_folder': '打开文件夹',
    'troubleshooting_link': '故障排除指南',
    'troubleshooting_url': 'https://github.com/FLZ101/dl_coursera#troubleshooting',
    'summary.completed': '已完成 {completed}/{total} 个下载，用时 {elapsed}。',
    'failure.unknown': '未知失败',
    'validation.cookies_missing': '请选择 Cookies 文件',
    'validation.cookies_not_exist': 'Cookies 文件不存在',
    'validation.slug_missing': '请输入课程或专项课程 slug',
    'validation.slug_separator': 'Slug 不能包含路径分隔符',
    'validation.outdir_missing': '请选择输出目录',
    'validation.subtitle_unknown': (
        '未知字幕语言“{language}”。请使用语言名称（如 English）或代码（如 en）。'
    ),
    'errors.cookies.title': 'Cookies 已过期',
    'errors.cookies.detail': 'Cookies 文件已过期',
    'errors.cookies.hint': '请在登录 Coursera 后从浏览器重新导出 Cookies 文件。',
    'errors.spec.title': '未找到专项课程',
    'errors.spec.detail': '专项课程 {slug} 不存在',
    'errors.spec.hint': '请检查 Coursera URL 中的专项课程 slug，并确认已报名。',
    'errors.course.title': '未找到课程',
    'errors.course.detail': '课程 {slug} 不存在',
    'errors.course.hint': '请检查 Coursera URL 中的课程 slug，并确认已报名。',
    'errors.crawl.title': '抓取未完成',
    'errors.crawl.detail': '抓取失败：{count} 个任务失败',
    'errors.crawl.hint': '部分课程内容无法获取。请查看日志后重试。',
    'errors.timeout.title': '网络超时',
    'errors.timeout.hint': '请检查网络连接后重试。',
    'errors.network.title': '网络错误',
    'errors.network.hint': '请检查网络连接、报名状态和 Cookies 文件。',
    'errors.failed.title': '下载失败',
    'errors.failed.hint': '请查看日志详情和 README 中的故障排除指南。',
    'errors.download_detail': '{count} 个下载失败。详情请查看日志。',
    'errors.download_hint': '请检查网络连接、Cookies 以及下方失败的 URL。',
    'errors.unexpected.title': '意外错误',
    'errors.unexpected.hint': '请查看日志详情和 README 中的故障排除指南。',
    'language.en': '英语',
    'language.zh-CN': '中文（简体）',
    'language.zh-TW': '中文（繁體）',
    'language.es': '西班牙语',
    'language.fr': '法语',
    'language.de': '德语',
    'language.pt-BR': '葡萄牙语（巴西）',
    'language.ja': '日语',
    'language.ko': '韩语',
    'language.ru': '俄语',
    'language.it': '意大利语',
    'language.ar': '阿拉伯语',
    'language.hi': '印地语',
    'language.tr': '土耳其语',
    'language.nl': '荷兰语',
    'language.pl': '波兰语',
    'language.id': '印尼语',
    'language.vi': '越南语',
    'language.uk': '乌克兰语',
    'language.cs': '捷克语',
    'language.sv': '瑞典语',
    'language.ro': '罗马尼亚语',
    'language.el': '希腊语',
    'language.he': '希伯来语',
}

_TRANSLATIONS = {
    'en': _EN,
    'zh-CN': _ZH_CN,
}


def translate(lang, key, **kwargs):
    normalized = normalize_ui_language(lang) or DEFAULT_UI_LANGUAGE
    table = _TRANSLATIONS.get(normalized, {})
    template = table.get(key)
    if template is None:
        template = _EN.get(key, key)
    if kwargs:
        return template.format(**kwargs)
    return template


def get_strings(language):
    normalized = normalize_ui_language(language) or DEFAULT_UI_LANGUAGE
    strings = dict(_EN)
    strings.update(_TRANSLATIONS.get(normalized, {}))
    return strings


def ui_languages():
    return [dict(item) for item in SUPPORTED_UI_LANGUAGES]

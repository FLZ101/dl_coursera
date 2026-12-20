[![](https://img.shields.io/pypi/v/dl_coursera)](https://pypi.org/project/dl-coursera/)[![](https://github.com/FLZ101/dl_coursera/actions/workflows/test-single.yml/badge.svg)](https://github.com/FLZ101/dl_coursera/actions/workflows/test-single.yml)[![](https://img.shields.io/github/license/FLZ101/dl_coursera)](https://github.com/FLZ101/dl_coursera/blob/master/LICENSE.txt)[![](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## Features

- Lectures (videos, subtitles, slides)
- Reading materials
- Quizzes
- Subtitle language selection
- Course playlists (`playlist.m3u`) for VLC, mpv, or other video players
- Local web GUI, terminal UI, and CLI
- Standalone executables for Linux, macOS, and Windows

## Install

Python **⩾3.10**:

```
$ pip install -U dl_coursera
$ dl_coursera --version
```

Or download a standalone executable from [releases](https://github.com/FLZ101/dl_coursera/releases/):

* `dl_coursera`: CLI + TUI
* `dl_coursera_gui`: web GUI

**Note**: may not work on outdated OSes; Windows SmartScreen may warn.

## Before you start

1. **Export cookies** — sign in to [Coursera](https://www.coursera.org/), then use
   **Cookie-Editor** (Chrome/Edge/Firefox) to export a cookies file. It expires in
   about two weeks.

   ![](doc/cookies.png)

2. **Find the slug** — open an enrolled course/specialization. The slug is the
   last part of the URL.

   ![](doc/enroll.png)

## Usage

### Web GUI (recommended)

```
$ dl_coursera_gui
```

![](doc/gui-light-en.png)

1. Select the **cookies file** (path or **Upload**; uploads are deleted after the run).
2. Enter the **slug** and choose **Course** or **Specialization**.
3. Choose the **output directory**.
4. Optionally pick **subtitles**, enable **Include quizzes**, or **Force re-download**.
5. Click **Start download**. **Cancel** stops a running job.

### Terminal UI

```
$ dl_coursera --tui
```

![](doc/tui.png)

Running `dl_coursera` with no arguments in an interactive terminal also opens the TUI.

### CLI

```
$ dl_coursera --cookies cookies.txt --outdir out slug
$ dl_coursera --cookies cookies.txt --outdir out --spec slug
```

Options:

* `--quiz`: include quizzes
* `--force`: re-download existing files
* `--subtitles <languages>`: comma-separated language names or codes, e.g. `en, zh-CN` or `English, Chinese (Simplified)`. Leave out for the default: the only available language, or English if available.

![](doc/cli.png)

**Quizzes**: crawling quizzes may start a real quiz attempt on your Coursera account.

## Output notes

* Each course gets a `playlist.m3u` for VLC, mpv, or other video players.
* **Broken images or math in downloaded HTML**: downloaded pages load assets from
  the `resource/` folder at the root of the course/specialization output directory.
  Flatpak browsers may be unable to read that folder. Open the HTML files with a
  non-Flatpak browser, or make the `resource/` folder accessible to your browser.

## Troubleshooting

1. Check your network.
2. Make sure you are enrolled.
3. Export fresh cookies if they may have expired.
4. Upgrade to the latest version.
5. Remove `<output-directory>/<slug>/.cache` and retry.
6. Check [issues](https://github.com/FLZ101/dl_coursera/issues?q=is:issue), or open a
   new one with `<output-directory>/<slug>/.cache/main.log` attached.

## Star History

[![Star History Chart](https://api.star-history.com/chart?repos=flz101/dl_coursera&type=date&legend=top-left)](https://www.star-history.com/?repos=flz101%2Fdl_coursera&type=date&legend=top-left)

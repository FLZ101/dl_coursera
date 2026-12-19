[![](https://img.shields.io/pypi/v/dl_coursera)](https://pypi.org/project/dl-coursera/)[![](https://github.com/FLZ101/dl_coursera/actions/workflows/test-single.yml/badge.svg)](https://github.com/FLZ101/dl_coursera/actions/workflows/test-single.yml)[![](https://img.shields.io/github/license/FLZ101/dl_coursera)](https://github.com/FLZ101/dl_coursera/blob/master/LICENSE.txt)[![](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## Todo

- [x] Lectures (videos, subtitles, slides)
- [x] Reading materials
- [ ] Jupyter notebooks
- [x] Quizzes

## Install

Python **⩾3.10** is required.

Install the `dl_coursera` package in a virtual environment.

```
$ pip install -U dl_coursera
$ dl_coursera --version
```

Alternatively, you can download `dl_coursera` as a single executable (and
`dl_coursera_gui` for the web GUI) from [https://github.com/FLZ101/dl_coursera/releases/](https://github.com/FLZ101/dl_coursera/releases/). **Note**:

* This may not work if your OS is outdated
* On Windows, SmartScreen may prevent execution of the executable

## GUI and TUI

In addition to the CLI, `dl_coursera` includes a local web GUI and a terminal UI.
All web UI assets (HTML/CSS/JS) are bundled with the package and executables; no
internet connection is required to load the interface.

* Launch the web GUI and open it in your default browser:

  ```
  $ dl_coursera --gui
  # or
  $ dl_coursera_gui
  ```

  Useful options: `--no-browser`, `--port PORT`, `--host 127.0.0.1`. The server
  binds to a loopback address only and stops when you quit the app or press
  Ctrl+C in the terminal.

* Launch the terminal UI:

  ```
  $ dl_coursera --tui
  ```

  Running `dl_coursera` with no arguments from an interactive terminal also opens
  the TUI. In the TUI, use `Tab` to move between fields, `Enter` to submit,
  `Esc` to cancel a running job, `F1` for help, and `Ctrl+Q` to quit.

* Existing CLI usage with `--cookies` and a slug continues to work unchanged.

The GUI and TUI both support choosing a cookies file, course/specialization mode,
output directory, subtitle languages, quiz inclusion, and force re-download. Both
warn when quizzes are enabled because crawling quizzes may start a real quiz
attempt on your Coursera account.

## How-to

1. Get the cookies file

   Sign into [Coursera](https://www.coursera.org/), then use a browser extension to export cookies as a cookies file which will expire in about two weeks.

   For Chrome/Edge/Firefox, you can use the **Cookie-Editor** extension.

   ![](doc/cookies.png)

2. Enroll

   Navigate to homepage of the **specialization**/**course** you'd like to download, you can see its **slug** at the address bar. **Enroll** in.

   ![](doc/enroll.png)

3. Download

   To download a specialization:

   ```
   dl_coursera --cookies path_of_the_cookies_file --outdir output_directory --spec slug
   ```

   To download a course:

   ```
   dl_coursera --cookies path_of_the_cookies_file --outdir output_directory slug
   ```

   For each course, a `playlist.m3u` file is generated in the course directory. It lists the downloaded videos and can be opened with VLC, mpv, or mplayer.

   ---

   Extra options:

   * `--quiz`: include quizzes
   * `--subtitles <languages>`: comma-separated subtitle language names or codes, e.g. `en, zh-CN` or `English, Chinese (Simplified)`. Spaces around commas are allowed; matching is case-insensitive and common names/aliases are accepted. Use `auto` (or omit) to download the default: the only available language, or English if available. In the GUI and TUI you can pick languages from a list instead of typing codes.

   ![](doc/run.png)

## Note

* If math symbols do not render or images do not show in downloaded HTML files, the browser may be opening them from a Flatpak sandbox path such as `file:///run/user/1000/doc/...`, which prevents loading the local `resource/` files. Open the files with a non-Flatpak browser, drag the directory containing `resource/` into the browser window, or make the output directory accessible to the Flatpak sandbox.

## Troubleshooting

1. Check your network

2. Make sure you have enrolled in the specialization/course

3. If the cookies file might have expired, try getting a new one

4. Try upgrading to the latest version

5. Remove the directory `<output-directory>/<slug>/.cache` and try again

6. Visit [the issues page](https://github.com/FLZ101/dl_coursera/issues?q=is:issue). You may find a solution if others has encountered similar issues.

   Or you could create a new issue describing what is going wrong and the steps to reproduce it. Don't forget to attach the file `<output-directory>/<slug>/.cache/main.log` if it exists.

## Star History

[![Star History Chart](https://api.star-history.com/chart?repos=flz101/dl_coursera&type=date&legend=top-left)](https://www.star-history.com/?repos=flz101%2Fdl_coursera&type=date&legend=top-left)

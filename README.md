# Yonder

Yonder is a small desktop-friendly YouTube downloader with a local web interface. Paste a video or playlist link, choose a quality and destination, and follow downloads in the queue.

Yonder runs on your computer at `http://127.0.0.1:8765`. Video metadata and downloads are handled by [yt-dlp](https://github.com/yt-dlp/yt-dlp). An internet connection is needed to install dependencies the first time and to access YouTube.

## Features

- Preview video or playlist details and an estimated download size.
- Choose the best available quality or a supported resolution up to 2160p.
- Ignore playlists to download one video, or include the linked playlist.
- Queue downloads and choose how many run simultaneously (up to five).
- Choose a download folder and keep that preference between launches.
- Monitor progress and see download errors in the queue.
- Bundled FFmpeg support for combining separate video and audio streams.

Download estimates are approximate and depend on the format information YouTube provides.

## Download a release

Open the repository’s **Releases** page and download the ZIP for your operating system:

- **Windows:** `Yonder-Windows-v1.0.zip`
- **macOS:** `Yonder-macOS-v1.0.zip`

Extract the ZIP before launching the app. Each archive contains the app, its launcher, and these instructions.

## Windows installation

1. Install [Python 3.10 or later](https://www.python.org/downloads/windows/) and enable the Python launcher (`py`) during setup.
2. Download and extract `Yonder-Windows-v1.0.zip`.
3. Double-click `start.bat`. On first launch, it installs yt-dlp and bundled FFmpeg if needed, then opens Yonder in your browser.
4. Paste a YouTube video or playlist URL, choose your options, analyze the link, and add it to the queue.

Downloads go to `%USERPROFILE%\Downloads\YT Downloads` by default. Choose **Choose folder** in the app to change the destination. The setting is saved in `%LOCALAPPDATA%\Yonder`.

Close the console window or press Ctrl+C to stop the server.

## macOS installation

1. Install [Python 3.10 or later](https://www.python.org/downloads/macos/) if it is not already available as `python3`.
2. Download and extract `Yonder-macOS-v1.0.zip`.
3. Double-click `start.command`. On first launch, it creates a private `.venv` folder beside the app and installs yt-dlp and bundled FFmpeg. Keep an internet connection available.
4. If Gatekeeper blocks the launcher, Control-click `start.command`, select **Open**, and confirm.

Downloads go to `~/Downloads/YT Downloads` by default. The folder chooser uses the native macOS dialog, and the saved destination is kept in `~/Library/Application Support/Yonder`.

Close the Terminal window or press Ctrl+C to stop the server. The macOS package has not yet been smoke-tested on a Mac; please report platform-specific problems in the repository’s Issues page.

## Troubleshooting

- **Python is not found:** Install Python 3.10+ and reopen the launcher. On Windows, ensure the `py` launcher is installed; on macOS, make sure `python3` is available.
- **Dependency installation fails:** Check your internet connection, then launch again. Windows installs the packages for the selected Python installation; macOS keeps them in the app’s `.venv`.
- **Port 8765 is already in use:** Close any other Yonder console window and retry.
- **A video cannot be analyzed or downloaded:** Check that the video is available to you and that yt-dlp is current. YouTube changes can occasionally require a newer yt-dlp release.
- **macOS will not open `start.command`:** Control-click it and choose **Open**. Extract the ZIP first rather than running the launcher from inside the archive.

## Development

The app requires Python 3.10 or later.

```text
python -m pip install -r requirements.txt
python server.py
```

On Windows, use `py` in place of `python` if needed. Open <http://127.0.0.1:8765>; the server also attempts to open the browser automatically.

## Responsible use

Only download content you own or have permission to save. Follow YouTube's terms and applicable laws. Yonder uses yt-dlp; see the [yt-dlp project](https://github.com/yt-dlp/yt-dlp) for its documentation and licensing information.

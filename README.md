# Yonder

Yonder is a small desktop-friendly YouTube downloader with a local web interface. Paste a video or playlist link, choose a quality and destination, and follow downloads in the queue.

Yonder runs on your computer at `http://127.0.0.1:8765`. Video metadata and downloads are handled by [yt-dlp](https://github.com/yt-dlp/yt-dlp). The Windows and macOS standalone executables bundle their dependencies, including FFmpeg. Python is not required on either target computer. An internet connection is required to access YouTube.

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

- **Windows:** `Yonder-Windows.zip` (ready-to-run executable; Python is not required)
- **macOS Apple Silicon:** `Yonder-macOS-Apple-Silicon.zip` (M1/M2/M3/M4 and newer)
- **macOS Intel:** `Yonder-macOS-Intel.zip` (Intel Macs)

Extract the ZIP before launching the app. Each archive contains the app, its launcher, and these instructions.

## Windows installation

1. Download and extract `Yonder-Windows-v1.0.zip`.
2. Double-click `Yonder.exe`. It opens Yonder in your browser; no separate Python installation is needed.
3. Paste a YouTube video or playlist URL, choose your options, analyze the link, and add it to the queue.

Downloads go to `%USERPROFILE%\Downloads\YT Downloads` by default. Choose **Choose folder** in the app to change the destination. The setting is saved in `%LOCALAPPDATA%\Yonder`.

The executable includes the app dependencies and FFmpeg. You still need an internet connection to access YouTube. Close the console window or press Ctrl+C to stop the server. Windows may show a SmartScreen warning because the release is not code-signed; only run executables downloaded from a release source you trust.

## macOS installation

Choose the download that matches your Mac:

- **Apple Silicon:** `Yonder-macOS-Apple-Silicon.zip` for Macs with Apple M-series chips.
- **Intel:** `Yonder-macOS-Intel.zip` for older Intel-based Macs.

1. Download the matching ZIP from the [latest GitHub Release](https://github.com/Spendichan/YT-Downloader/releases/latest).
2. In Finder, open **Downloads** and double-click the ZIP to extract it. Do not launch Yonder from inside the ZIP preview.
3. Open the extracted `package` folder and double-click `start-macos.command`.
4. The first time, macOS may ask you to confirm that you want to open a file downloaded from the internet. If it blocks the launcher, Control-click `start-macos.command`, choose **Open**, and confirm **Open** again.
5. A Terminal window will stay open while Yonder runs. Your browser should open automatically at <http://127.0.0.1:8765>. If it does not, copy that address into Safari or another browser.

No separate Python or FFmpeg installation is required. The ZIP contains the standalone Yonder executable and its bundled dependencies. An internet connection is still required to access YouTube.

Downloads are saved to `~/Downloads/YT Downloads` by default. Use **Choose folder** in Yonder to select another destination. Your setting is saved in `~/Library/Application Support/Yonder`.

To stop Yonder, return to its Terminal window and press **Ctrl+C**. Keep that window open while using the app.

**Compatibility note:** Use the Apple Silicon archive on M-series Macs and the Intel archive on Intel Macs. These builds are not universal binaries. The release workflow completed successfully, but the packages have not yet been confirmed by a hands-on launch test on physical Macs. If macOS still refuses to launch the executable after you approve the launcher, report the exact macOS message in the repository’s [Issues](https://github.com/Spendichan/YT-Downloader/issues).

## Troubleshooting

- **Python is not found:** Neither standalone release requires Python on the target computer.
- **Dependency or FFmpeg errors:** Download the matching release archive again. The standalone packages include yt-dlp and FFmpeg; an internet connection is still required to access YouTube.
- **Port 8765 is already in use:** Close any other Yonder console window and retry.
- **A video cannot be analyzed or downloaded:** Check that the video is available to you and that yt-dlp is current. YouTube changes can occasionally require a newer yt-dlp release.
- **macOS blocks the launcher:** Extract the ZIP first, then Control-click `start-macos.command` and choose **Open**. Keep the Terminal window open while Yonder is running.

## Development

The app requires Python 3.10 or later.

```text
python -m pip install -r requirements.txt
python server.py
```

On Windows, use `py` in place of `python` if needed. Open <http://127.0.0.1:8765>; the server also attempts to open the browser automatically. Set `YONDER_PORT` to use a different local port.

### Build the Windows executable

On Windows, install Python 3.10 or later with the `py` launcher, then run `build_windows.bat`. The script installs build dependencies, creates `dist\Yonder.exe`, and packages the executable, README, and third-party notices into `Yonder-Windows-v1.0.zip`. This build requires an internet connection the first time.

The Windows ZIP includes bundled FFmpeg; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for its license and upstream source information.

## Responsible use

Only download content you own or have permission to save. Follow YouTube's terms and applicable laws. Yonder uses yt-dlp; see the [yt-dlp project](https://github.com/yt-dlp/yt-dlp) for its documentation and licensing information.

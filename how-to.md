# Make a FollowTheLyrics add-on

An add-on is a ZIP file. There are two kinds:

- **ftl**: Python code that runs inside FollowTheLyrics. It's told when the song changes and gets the lyrics.
- **external**: files the user puts somewhere else, like a mod for a game. The app downloads the ZIP and shows your install notes.

## An ftl add-on

Put these two files at the **root** of the ZIP (not inside a folder):

`manifest.json`

```json
{
  "id": "my-cool-addon",
  "name": "My Cool Add-on",
  "version": "1.0.0",
  "type": "ftl",
  "api_version": 1,
  "entry": "addon.py",
  "author": "your-github-name",
  "description": "What it does."
}
```

`addon.py`

```python
api = None


def on_enable(app_api):
    global api
    api = app_api
    api.log("started")


def on_track(track):
    if track:
        api.log(f"{track['artist']} - {track['title']}")


def on_lyrics(key, lines):
    api.log(f"{len(lines)} lines")


def on_disable():
    api.log("stopped")
```

All four functions are optional.

| Function | When | What you get |
| --- | --- | --- |
| `on_enable(api)` | The add-on starts | `api.log(text)`, `api.addon_id`, `api.app_version`, `api.data_dir` (a folder where you can save your settings) |
| `on_track(track)` | The song changes, or play / pause | A dict with `title`, `artist`, `album`, `duration`, `position`, `playing`, `app`, `key`, or `None` when nothing plays |
| `on_lyrics(key, lines)` | Lyrics are found | A list of dicts with `time`, `text`, `end` (seconds) |
| `on_disable()` | The add-on stops | |

Keep these functions quick. If you need to wait for something (network, a file), use a thread.

The app is a packaged program, so your add-on can use Python's standard library and nothing else. If you need a library, copy the pure-Python files into your ZIP and import them relatively.

## Rules

- Your `id` is lowercase letters, numbers, `-` and `_`. It can't change later.
- The version is numbers only (`1.0.0`, `1.2`). Raise it for each new release.
- Only use the network for your add-on's feature. Don't collect personal data.
- If you reuse someone's code, credit them in the description.

## Publish it

1. Zip the files, for example `my-cool-addon-1.0.0.zip`.
2. Upload the ZIP with an https link. The easiest is a release in your own GitHub repository.
3. Fill in the [submission form](https://github.com/War3l/FollowTheLyrics-Addons/issues/new?template=submit-addon.yml).

The bot downloads your ZIP, checks it, saves its SHA-256 hash in the catalogue and opens a pull request. If your ZIP changes after that, the app refuses it, so publish a new version instead.

Add a few tags in the form, like `discord, profile` or `game, cyberpunk-2077`. People search and filter add-ons with them, in the app and on the website. Download counts come from your GitHub release, so host the ZIP in a release to show them.

## Test it before publishing

In the app, **Add-ons → Install a ZIP** installs your ZIP directly. The log of the app (in its data folder, `logs`) shows what `api.log` writes.

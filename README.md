# rss pilot

small, dependency-free python/tkinter widget for managing personal rss feeds.

![rss pilot running](docs/rss-pilot-demo.png)

![rss pilot boot animation](docs/rss-pilot-boot.gif)

## run

```bash
python3 rss_widget.py
```

the first run creates `feeds.json` with starter profiles for `numbpilled.neocities.org` and `nolove.neocities.org`. add an entry, then use **publish** to write valid rss xml to the configured output path. publishing is local by default. if you already have a deploy script, put its command in **feeds → optional deploy command**; it runs only after the confirmation dialog.

no credentials are stored by this app. for neocities, the deploy command should be a separate script or authenticated tool you already trust.

it is also installed locally as **rss pilot** in the desktop application menu. the menu entry is at `~/.local/share/applications/rss-pilot.desktop` and uses the included `rss-pilot.svg` icon.

the interface uses a monochrome 90s terminal/bbs look, starts with a short ascii boot sequence, prefers ms gothic when installed, and falls back to a fixed-width system font. the feed dropdown and popup list use bright text against a dark field for readability.

## features

- manage multiple personal feed profiles
- save drafts locally as json
- preview rss 2.0 xml
- publish to a configured local rss path
- optionally run a user-supplied deploy command after confirmation
- no third-party python dependencies

## notes

the screenshots and animation in `docs/` show the local widget running. credentials and private feed data are intentionally excluded from the repository.

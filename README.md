# FollowTheLyrics Add-ons

The add-on catalogue of [FollowTheLyrics](https://github.com/War3l/FollowTheLyrics). Everything listed here shows up in the **Add-ons** tab of the app, and on the [add-ons website](https://war3l.github.io/FollowTheLyrics-Addons/).

## Get an add-on

Open FollowTheLyrics, go to **Add-ons**, pick one and click **Install**. That's it.

## Publish your add-on

1. Make your add-on with the [creator guide](how-to.md) and upload its ZIP somewhere with an https link (a GitHub release of your own repository is perfect).
2. Fill in the [submission form](https://github.com/War3l/FollowTheLyrics-Addons/issues/new?template=submit-addon.yml) with your GitHub account.
3. A bot checks your ZIP and opens a pull request. Your GitHub account is shown as the author.
   - **Verified authors**: the add-on is published right away.
   - **Everyone else**: the add-on is reviewed first, then published.

To publish a new version, fill in the form again with the same ID and a higher version number.

## Verified authors

Verified authors are people whose add-ons are trusted. They get a green ★ Verified user badge in the app and on the website, and their submissions go live without waiting for a review. The list is in [verified.json](verified.json) and only the owner can change it.

| Author | |
| --- | --- |
| [@War3l](https://github.com/War3l) | Creator of FollowTheLyrics |
| [@ValleryJS](https://github.com/ValleryJS) | Creator of FTL Cat's Edition |

## Safety

Add-ons run on the user's PC. Every ZIP is checked against the SHA-256 hash stored in the catalogue, so nobody can swap a file after it's published. Add-ons from authors who aren't verified show a warning before they're installed.

If you find an add-on that misbehaves, [open an issue](https://github.com/War3l/FollowTheLyrics-Addons/issues/new).

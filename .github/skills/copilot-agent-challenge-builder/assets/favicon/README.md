# Challenge builder icon (favicon set)

An original hexagon icon (blue-to-purple gradient, white code brackets and a sparkle) for the
copilot-agent-challenge-builder tool and its GitHub Copilot integration.

| File | Use |
|---|---|
| favicon.ico | Browser tab icon (16, 32 and 48 px inside one file) |
| favicon-16.png, favicon-32.png, favicon-48.png, favicon-64.png | PNG favicons |
| apple-touch-icon.png | 180 x 180, white background, for iPhone/iPad home screens |
| icon-192.png, icon-512.png | App and web manifest icons, and README or repo art |

## Add it to a page

Put the files next to the page (or in an `assets/` folder and change the paths), then add to `<head>`:

```html
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="favicon-16.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
```

For a self-contained page with no separate files, embed the 32 px PNG as a data URI instead.

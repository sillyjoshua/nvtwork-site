# nvtwork site

A static site for nvtwork. Tool data lives in one JSON file. `build.py` turns it into plain HTML in `dist/`. The only JavaScript is in `assets/app.js`, and it handles the tool filter, copy buttons, and dark mode toggle.

## Build and preview

```sh
python3 build.py                      # writes dist/
python3 -m http.server -d dist 8000   # open http://localhost:8000
```

Python 3.8 or newer. No packages to install.

Pages are linked with root-based paths (`/tools/`, `/assets/style.css`), so preview through a web server, not by opening the files directly.

## Add a tool

1. Open `data/tools.json`.
2. Copy an existing object, change every field, and add it to the list.
3. Run `python3 build.py`.

The tool page, its card on the tools grid, its entry in the 404 list, the contact sidebar, and its sitemap entry are all generated.

| Field | What to write |
| --- | --- |
| `slug` | URL name, lowercase with hyphens. Must be unique. |
| `name` | Display name, usually the command name. |
| `category` | Filter label, such as `monitoring`, `configuration`, `diagnostics`, or `learning`. New categories appear as filter buttons automatically. |
| `summary` | One line, what it does. |
| `use_when` | The rest of the sentence after "Use this when…". Start lowercase. |
| `details` | A short paragraph on what it does and how. |
| `who` | Who it's for. |
| `version`, `status` | Current version and a word such as `stable` or `beta`. |
| `example` | One copyable command. Concrete, not a placeholder. |
| `install` | List of commands. Each becomes a copyable "Step N" block. |
| `usage` | List of `{ "command", "description" }` objects. |
| `demo` | Plain-text example output. Shown in a labeled block. |
| `changelog` | Newest first. Each entry has `version`, `date` (YYYY-MM-DD), and `changes`. |

The first three tools in the file appear on the home page as featured tools.

## Change colors

All colors are CSS variables at the top of `assets/style.css`.

- The `:root` block is the light theme.
- The `@media (prefers-color-scheme: dark)` block is the dark theme when the visitor has no saved choice.
- The `:root[data-theme="dark"]` block is the dark theme when the visitor picks it.

Keep the two dark blocks identical. To change the accent, edit `--accent` in each block. It is used only for links, primary buttons, status dots, and the logo node. Keep text contrast at WCAG AA or better (4.5:1 for body text). Check new colors with a contrast tool before shipping.

## Change copy

- Tool text: `data/tools.json`.
- Home, About, Contact, and 404 text: the functions `home()`, `about()`, `contact()`, and `not_found()` in `build.py`. Edit the strings there.
- Site name, domain, and form endpoint: the constants at the top of `build.py`. Set `SITE_URL` to your real domain and `FORM_ACTION` to your form service endpoint.
- The "Community" links are in `contact()`. Point them at your real repositories and forum.

## Copy buttons

Every code block is built by `code_block()` in `build.py`. It renders a `<figure>` with a `<pre><code>` block and a Copy button. `assets/app.js` finds the nearest `<code>` and copies its text. Labels such as "Run this" and "Step 1" are set in the same function.

## Contact form

The form posts to `FORM_ACTION`. The default is a Formspree placeholder. Create a form at your provider and paste its endpoint into `build.py`. The hidden `_gotcha` field is a honeypot against bots.

## Deploy

Upload the contents of `dist/` to any static host. Rebuild after every change to `data/tools.json` or `build.py`. The build removes and recreates `dist/` each time, so do not edit files there.

## Checks before release

- Run through the site on a phone-width viewport and confirm nothing scrolls sideways.
- Tab through every page. Focus should be visible at every stop.
- Test dark mode with the system setting and with the toggle.
- Run Lighthouse on the home page and one tool page. Target 95 or higher for performance and accessibility.
- Submit `sitemap.xml` to your search console.

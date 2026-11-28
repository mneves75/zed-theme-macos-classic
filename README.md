# macOS Classic Theme for Zed

[![Zed Extension](https://img.shields.io/badge/-Zed_Extension-blue?style=flat&logo=zedindustries&logoColor=%23FFFFFF&logoSize=auto&labelColor=%23111111&color=%23084CCF)](https://zed.dev/extensions/macos-classic)

A macOS native style theme for [Zed](https://zed.dev). Since 0.5 it follows Apple's
[Liquid Glass](https://developer.apple.com/documentation/technologyoverviews/liquid-glass)
design: the title bar, tab bar, sidebars and status bar are one blurred glass layer over the
desktop, and the editor and terminal stay solid.

## Themes

| Theme | Window | For |
|---|---|---|
| macOS Classic Light | Blurred glass | Default light appearance |
| macOS Classic Dark | Blurred glass | Default dark appearance |
| macOS Classic Light (Increased Contrast) | Opaque | Reduce Transparency or Increase Contrast |
| macOS Classic Dark (Increased Contrast) | Opaque | Reduce Transparency or Increase Contrast |

## Usage

Follow the system appearance. In `~/.config/zed/settings.json`:

```json
{
  "theme": {
    "mode": "system",
    "light": "macOS Classic Light",
    "dark": "macOS Classic Dark"
  }
}
```

Zed cannot read the macOS Reduce Transparency or Increase Contrast settings. If you use
either, pick the Increased Contrast themes instead.

## How the theme maps Liquid Glass

| Liquid Glass guidance | In this theme |
|---|---|
| Glass is for the navigation layer, which floats above content | `background.appearance` is `blurred`. The window background, title bar and status bar carry one translucent tint (86% light, 88% dark), and the tab bar and panels drawn on it are clear, so layers never stack. |
| No glass in the content layer | The editor, gutter, terminal, toolbar, active tab and file headers are opaque. |
| Floating surfaces stay legible | Menus, popovers and the project panel's sticky rows are opaque. Zed blurs only the desktop, so text behind a translucent popover would show through sharp. |
| Reduce custom backgrounds in bars | The tab bar has no fill of its own; the title and status bars carry only the shared glass tint. |
| Use system colors with light, dark and increased-contrast variants | The cursor, text selection and selected rows use Apple's system blue exactly. Text accents, focus rings and status colors (error, warning, success, git) start from the matching system color, and the Increased Contrast themes start from Apple's increased-contrast column. |
| Text stays legible over any backdrop | Text, status, syntax and focus colors are checked on the editor, popovers, the glass composited over both a black and a white desktop, and hovered and selected rows on each, and code on search highlights and on the text selection (over the editor and over a search highlight, as Zed paints the active match): 4.5:1 for text, 3:1 for placeholders, line numbers, edit predictions, hidden files, focus rings, syntax in outlines and syntax on highlights and selections. The Increased Contrast themes need 7:1 and 4.5:1. A color that falls short is darkened (light) or lightened (dark) until it passes, so on glass the accents are deeper (light) or paler (dark) than the system color. |
| Support Reduce Transparency and Increase Contrast | The two opaque Increased Contrast themes. |
| Refraction, specular highlights, morphing, concentric corners, scroll edge effects | Not possible here: Zed themes set colors only. Shapes, motion and effects belong to Zed itself. |

### Known limits of the glass themes

Zed reuses a few theme colors in places a theme cannot tell apart, so with a translucent
window background:

- A zoomed panel or pane, the git panel, and the project panel's drag label and rename
  error are painted with the window background, so what is under them shows through
  faintly (about 14% light, 12% dark). The Increased Contrast themes don't have this.
- Things Zed draws with the panel or bar color — the split-diff spacer, Markdown table
  header fills, knockouts behind small icons — are clear over the glass.
- The project panel's sticky rows are an opaque band, slightly different from the live glass.
- Search highlights in the dark themes are a thin yellow wash, so code on them keeps
  its contrast; they are subtler than in the light themes, and nearly invisible in
  Increased Contrast dark. The text selection there is thinner for the same reason.
- Terminal ANSI colors are kept from 0.4 and are not contrast-checked.

## Screenshots

These screenshots show the 0.4 look. New ones are pending.

### Light

<img width="1346" height="1076" alt="image" src="https://github.com/user-attachments/assets/9e137fe8-a0b1-4ccf-a59d-173571e850bb" />

### Dark

<img width="1346" height="1076" alt="image" src="https://github.com/user-attachments/assets/b0d48cb5-9316-41e8-87f4-84f18035be90" />

## Other Tools Themes

- [Zed Theme](https://github.com/huacnlee/zed-theme-macos-classic)
- [VS Code Theme](https://github.com/huacnlee/vscode-macos-classic.theme)
- [Warp Theme](https://github.com/huacnlee/warp-theme-macos-classic)

## License

MIT

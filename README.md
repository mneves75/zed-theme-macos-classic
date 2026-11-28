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
| Glass is for the navigation layer, which floats above content | `background.appearance` is `blurred`. The navigation layer is one translucent tint (86% light, 88% dark), and the bars and panels drawn on it are clear, so layers never stack. |
| No glass in the content layer | The editor, gutter, terminal, toolbar, active tab and file headers are opaque. |
| Floating surfaces stay legible | Menus, popovers and the project panel's sticky rows are opaque. Zed blurs only the desktop, so text behind a translucent popover would show through sharp. |
| Reduce custom backgrounds in bars | The title bar, tab bar and status bar have no fill of their own. |
| Use system colors with light, dark and increased-contrast variants | Focus rings, the cursor, selection and accents use Apple's system blue. Status colors (error, warning, success, git) start from the matching system color. The Increased Contrast themes start from Apple's increased-contrast column. |
| Text stays legible over any backdrop | Every text color is checked on every surface it can sit on, with the glass composited over both a black and a white desktop: 4.5:1 for text and 3:1 for placeholders and line numbers. The Increased Contrast themes need 7:1 and 4.5:1. A color that falls short is darkened (light) or lightened (dark) until it passes. |
| Support Reduce Transparency and Increase Contrast | The two opaque Increased Contrast themes. |
| Refraction, specular highlights, morphing, concentric corners, scroll edge effects | Not possible here: Zed themes set colors only. Shapes, motion and effects belong to Zed itself. |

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

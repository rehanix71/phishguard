# CLAUDE.md

## Product
- Name: **LureLens** (renamed from PhishGuard). A phishing URL checker: the user pastes a URL
  and gets a verdict, a calibrated probability, the top model reasons and separate
  rule-based warnings.
- Backend: `app/` (FastAPI). Website: `docs/` (static, GitHub Pages).

## Working rules
- After every step, update PROGRESS.md to match the current repo. Remove anything that no longer
  exists or was replaced. Never keep old history there.

## Feature plan (build in this order)
1. **Live URL checker**: verdict band (safe / suspicious / likely phishing), confidence and the
   top 3 reasons, with the API deployed on a free host.
2. **Explain panel**: a simple chart of feature contributions for the checked URL.
3. **Browser extension** that warns on links. Start only after the website works.

Maybe later: history, share.

## Design rules for the website (`docs/`)
Apply these in the design step. Do not change the site until that step starts.

### Style: minimalism
- Lots of white space, one accent colour, clean typography.
- Few borders and no heavy shadows or gradients. Let spacing and type create the structure.

### Colour scheme: Forest
| Token | Hex | Use | Contrast on background |
|---|---|---|---|
| background | `#FAF7F0` | page background | – |
| surface | `#FFFFFF` | cards, inputs | – |
| text | `#1C2B24` | body text and headings | 13.8 : 1 |
| text-muted | `#5F6F67` | secondary text, captions | 5.0 : 1 |
| border | `#E6E0D2` | dividers, input borders | decorative only |
| primary | `#0F3D2E` | buttons, links, headings accent | 11.4 : 1 |
| accent | `#34D399` | the ONE accent: highlights, focus ring, icons, fills | 1.8 : 1, never for text on light backgrounds |
| safe | `#15803D` | "Looks safe" verdict text and icon | 4.7 : 1 |
| warning | `#B45309` | "Suspicious" verdict, medium warnings | 4.7 : 1 |
| danger | `#B91C1C` | "Likely phishing" verdict, high warnings | 6.1 : 1 |

- Keep every colour as a CSS variable on `:root`.
- The accent is fine for text only on the dark primary (`#34D399` on `#0F3D2E` = 6.3 : 1).
- A verdict never relies on colour alone: always show an icon and a text label next to it.

### Typography
- **Geist** (Google Fonts) for all text; **Geist Mono** for URLs and numbers.
- Set a clear type scale (sizes, weights, line heights) and consistent spacing tokens.
  Do not rely on system default fonts.

### Icons
- **Lucide**, outline only, one consistent stroke width.
- No emoji icons anywhere on the site.

### Page structure (it should feel like a real product)
1. **Hero** with the URL checker as the main element
2. **How it works**
3. **Features**
4. **Model & limits**: honest. State the dataset shortcut and the real limits. Never present
   test metrics as real-world accuracy.
5. **About / Project**, linking the GitHub repository
6. Clean **footer**

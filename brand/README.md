# Masar Brand Assets Reference

This folder contains the master brand identity assets for **Masar Barra** (Task `DD-01`), serving as the reference for design, web frontend (`web/`), and marketing decks.

---

## 1. Logo Assets

| File | Description | Usage |
|---|---|---|
| `masar-02.svg` | **Primary Brand Logo** (Gradient mark `#1A3FD6` → `#26304F` + Navy wordmark `#26304F`) | Main light backgrounds, headers, decks |
| `masar-03.svg` | **Monochrome Dark Logo** (Solid `#26304F`) | High-contrast single-color print or dark-ink needs |
| `masar-04.svg` | **Accent Brand Blue Logo** (Solid `#6F92FF`) | Dark backgrounds, tinted containers, inverted headers |
| `masar.ai` | **Master Vector Artwork** (Adobe Illustrator) | Source file for print, vector scaling, and modifications |
| *(Web mark)* | `web/public/brand/masar-mark.svg` | App shell mark rendered by `web/components/shared/brand.tsx` |

---

## 2. Color Palette

Mirrored from the Figma design tokens into `web/app/globals.css` (`@theme`). Visual reference provided in `Color.png`.

### Brand Primary (`brand`)
- **Brand 50**: `#F3F6FF`
- **Brand 100**: `#E6EDFF`
- **Brand 200**: `#C7D5FF`
- **Brand 400**: `#6F92FF`
- **Brand 500**: `#3D6BFF`
- **Brand 600**: `#2453FF`
- **Brand 700**: `#1A3FD6` *(Logo gradient start)*

### Ink & Neutral Text (`ink`)
- **Ink 200**: `#D5DAE8`
- **Ink 400**: `#8A93AE`
- **Ink 500**: `#5B6585`
- **Ink 700**: `#26304F` *(Logo wordmark & mark base)*
- **Ink 900**: `#0B1533` *(Primary body text)*

### Surfaces & Accents
- **Surface Background**: `#F5F7FC`
- **Surface Card**: `#FFFFFF`
- **Surface Border/Line**: `#E6EAF4`
- **Success**: `#12B76A` (`#E7F8F0` bg)
- **Warning**: `#F79009` (`#FEF4E6` bg)
- **Danger**: `#F04438` (`#FEECEB` bg)

---

## 3. Typography

- **Latin Display / Headings**: Montserrat (`Montserrat-Medium.ttf`, `Montserrat-BoldItalic.ttf`, SemiBold).
- **Latin Sans / Body**: Inter.
- **Arabic Display / Headings**: Cairo (`--font-cairo`).
- **Arabic Sans / Body**: Noto Sans Arabic (`--font-noto-arabic`).

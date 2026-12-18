"""Build the source artwork for the Android app from the Shy Games logo and banner.

Run from the frontend folder (needs: pip install pillow numpy):

    python scripts/make_app_assets.py
    npx capacitor-assets generate --android

Why the logo is cropped from the banner: public/assets/Shy Logo.png is only 173x175 px,
far too small for a sharp 1024 px app icon. Shy_Banner_New.png (1900x828) contains the same
logo at roughly three times the resolution, on the same navy background.

Outputs
  assets/                      inputs for @capacitor/assets (icons + splash)
  store-assets/google-play/    Play Store listing graphics
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BANNER = ROOT / "public" / "assets" / "Shy_Banner_New.png"
ASSETS_DIR = ROOT / "assets"
STORE_DIR = ROOT / "store-assets" / "google-play"

# Where the logo sits inside the 1900x828 banner (left, top, right, bottom).
LOGO_BOX = (40, 35, 600, 450)

NAVY = (2, 19, 70)  # background used for icon/splash; matches the banner's navy
KEY_LOW, KEY_HIGH = 16.0, 64.0  # colour distance from navy: <=LOW transparent, >=HIGH opaque


def extract_logo(banner: Image.Image) -> Image.Image:
    """Return the logo as RGBA with the navy background removed (transparent)."""
    crop = np.asarray(banner.crop(LOGO_BOX).convert("RGB"), dtype=np.float64)
    bg = np.array(NAVY, dtype=np.float64)

    distance = np.sqrt(((crop - bg) ** 2).sum(axis=2))
    alpha = np.clip((distance - KEY_LOW) / (KEY_HIGH - KEY_LOW), 0.0, 1.0)

    # Un-blend edge pixels from the navy so semi-transparent edges keep their true colour.
    safe_alpha = np.maximum(alpha, 1e-3)[..., None]
    colour = (crop - (1.0 - safe_alpha) * bg) / safe_alpha
    colour = np.clip(colour, 0, 255)

    rgba = np.dstack([colour, alpha * 255.0]).astype(np.uint8)
    image = Image.fromarray(rgba, "RGBA")
    bbox = image.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return image.crop(bbox) if bbox else image


def place_logo(canvas_size: int, logo: Image.Image, width_fraction: float, background=None) -> Image.Image:
    """Centre the logo on a square canvas, scaled to a fraction of the canvas width."""
    canvas = Image.new("RGBA", (canvas_size, canvas_size), background or (0, 0, 0, 0))
    target_width = round(canvas_size * width_fraction)
    scale = target_width / logo.width
    resized = logo.resize((target_width, round(logo.height * scale)), Image.LANCZOS)
    x = (canvas_size - resized.width) // 2
    y = (canvas_size - resized.height) // 2
    canvas.alpha_composite(resized, (x, y))
    return canvas


def feature_graphic(banner: Image.Image) -> Image.Image:
    """1024x500 Play Store feature graphic: banner scaled to height, trimmed on the right."""
    target_w, target_h = 1024, 500
    scale = target_h / banner.height
    resized = banner.resize((round(banner.width * scale), target_h), Image.LANCZOS)
    left = 12  # keep the logo's left margin; trim the remainder from the right edge
    return resized.crop((left, 0, left + target_w, target_h)).convert("RGB")


def main() -> None:
    ASSETS_DIR.mkdir(exist_ok=True)
    STORE_DIR.mkdir(parents=True, exist_ok=True)

    banner = Image.open(BANNER).convert("RGB")
    logo = extract_logo(banner)
    navy_rgba = NAVY + (255,)

    # Legacy / full-bleed icon (also the basis of the Play Store icon).
    icon_only = place_logo(1024, logo, 0.80, navy_rgba)
    icon_only.convert("RGB").save(ASSETS_DIR / "icon-only.png")

    # Adaptive icon layers. @capacitor/assets already insets these layers by 16.7% (the 72 of 108 dp
    # that stay visible), so the logo can use most of this canvas and still sit inside the safe zone.
    place_logo(1024, logo, 0.74).save(ASSETS_DIR / "icon-foreground.png")
    Image.new("RGB", (1024, 1024), NAVY).save(ASSETS_DIR / "icon-background.png")

    # Splash screen (2732 is what @capacitor/assets expects); logo kept small and centred.
    splash = place_logo(2732, logo, 0.42, navy_rgba).convert("RGB")
    splash.save(ASSETS_DIR / "splash.png")
    splash.save(ASSETS_DIR / "splash-dark.png")

    # Google Play listing graphics.
    icon_only.convert("RGB").resize((512, 512), Image.LANCZOS).save(STORE_DIR / "icon-512x512.png")
    feature_graphic(banner).save(STORE_DIR / "feature-graphic-1024x500.png")

    print("Wrote", ASSETS_DIR)
    print("Wrote", STORE_DIR)


if __name__ == "__main__":
    main()

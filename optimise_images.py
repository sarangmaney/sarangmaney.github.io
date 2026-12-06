"""Make web-sized WebP copies of every photo in img/ and record image sizes.

Run after adding photos:  python3 optimise_images.py   (needs Pillow)

For each .jpg/.jpeg it writes, next to the original (which is kept):
  name.webp      at most 1000 px wide
  name-640.webp  640 px wide, for phones
It also writes img/_sizes.json (width and height of every image), which
build.py reads to add width/height and srcset to <img> tags.
"""
import json
import os

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ROOT, "img")
SKIP_PREFIX = ("og-",)  # share cards stay JPEG for social sites


def save_webp(im, path, width):
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    for q in (76, 66, 56):  # step down quality for very detailed photos
        im.save(path, "WEBP", quality=q, method=6)
        if os.path.getsize(path) <= 180_000 * width / 1000:
            break


def main():
    sizes = {}
    for dirpath, _, files in os.walk(IMG):
        for name in sorted(files):
            path = os.path.join(dirpath, name)
            rel = "/" + os.path.relpath(path, ROOT).replace(os.sep, "/")
            base, ext = os.path.splitext(name)
            ext = ext.lower()
            if ext in (".jpg", ".jpeg") and not name.startswith(SKIP_PREFIX):
                im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
                big = os.path.join(dirpath, base + ".webp")
                small = os.path.join(dirpath, base + "-640.webp")
                if not os.path.exists(big) or os.path.getmtime(big) < os.path.getmtime(path):
                    save_webp(im, big, 1000)
                    if im.width > 640:
                        save_webp(im, small, 640)
                    print("webp  %s  %d KB -> %d KB" % (rel, os.path.getsize(path) // 1024,
                                                        os.path.getsize(big) // 1024))
            if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
                with Image.open(path) as im:
                    sizes[rel] = list(ImageOps.exif_transpose(im).size)
    # second pass picks up WebP files made above
    for dirpath, _, files in os.walk(IMG):
        for name in files:
            if name.lower().endswith(".webp"):
                path = os.path.join(dirpath, name)
                rel = "/" + os.path.relpath(path, ROOT).replace(os.sep, "/")
                with Image.open(path) as im:
                    sizes[rel] = list(im.size)
    with open(os.path.join(IMG, "_sizes.json"), "w") as f:
        json.dump(dict(sorted(sizes.items())), f, indent=1)
    print("recorded sizes for %d images" % len(sizes))


if __name__ == "__main__":
    main()

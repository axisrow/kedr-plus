#!/usr/bin/env python3
"""Download Kedr-Plus public assets into the local project."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import mimetypes
import re
import shutil
import subprocess
import time
import unicodedata
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSETS_ROOT = PROJECT_ROOT / "assets"
RAW_ROOT = ASSETS_ROOT / "raw"
YANDEX_ROOT = RAW_ROOT / "yandex"
CURRENT_SITE_ROOT = RAW_ROOT / "current-site"
DOWNLOAD_ROOT = ASSETS_ROOT / ".downloads"
EXTRACT_ROOT = ASSETS_ROOT / ".extract"
MANIFEST_PATH = ASSETS_ROOT / "manifest.json"

USER_AGENT = "Mozilla/5.0 (compatible; kedr-plus-asset-import/1.0)"

YANDEX_CATEGORIES = {
    "interior-doors": {
        "title": "Межкомнатные двери",
        "public_key": "https://disk.yandex.ru/d/JHtqeDdtixdOFg",
    },
    "entrance-doors": {
        "title": "Входные двери",
        "public_key": "https://disk.yandex.ru/d/OBs2sE0Vyiaxiw",
    },
    "windows": {
        "title": "Деревянные окна",
        "public_key": "https://disk.yandex.ru/d/qIB6gX7wm1GXyQ",
    },
    "interiors": {
        "title": "Интерьеры",
        "public_key": "https://disk.yandex.ru/d/rBLA718_2zAmVA",
    },
}

CURRENT_SITE_IMAGES = [
    {
        "name": "logs-v3.jpg",
        "url": "https://kedr-plus.ru/images/logs.jpg?v=3",
        "alt": "Производство Кедр-Плюс: сушка и подготовка древесины",
    },
    {
        "name": "door-interior.jpg",
        "url": "https://kedr-plus.ru/images/door-interior.jpg",
        "alt": "Межкомнатные двери из массива",
    },
    {
        "name": "door-entrance.jpg",
        "url": "https://kedr-plus.ru/images/door-entrance.jpg",
        "alt": "Входные деревянные двери",
    },
    {
        "name": "windows.jpg",
        "url": "https://kedr-plus.ru/images/windows.jpg",
        "alt": "Деревянные евроокна",
    },
    {
        "name": "stairs-spiral.jpg",
        "url": "https://kedr-plus.ru/images/stairs-spiral.jpg",
        "alt": "Деревянные лестницы",
    },
    {
        "name": "stairs-wooden.jpg",
        "url": "https://kedr-plus.ru/images/stairs-wooden.jpg",
        "alt": "Деревянные интерьеры",
    },
    {
        "name": "logs-v2.jpg",
        "url": "https://kedr-plus.ru/images/logs.jpg?v=2",
        "alt": "Производство Кедр-Плюс",
    },
    {
        "name": "portfolio-bank-v2.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-bank.jpg?v=2",
        "alt": "Национальный Банк",
    },
    {
        "name": "portfolio-tnu-v2.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-tnu.jpg?v=2",
        "alt": "ТНУ им. Вернадского",
    },
    {
        "name": "portfolio-zvezdnoe.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-zvezdnoe.jpg",
        "alt": "Отель Звёздное небо",
    },
    {
        "name": "portfolio-victoria.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-victoria.jpg",
        "alt": "Гостиница Виктория",
    },
    {
        "name": "portfolio-spa-kedr.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-spa-kedr.jpg",
        "alt": "SPA-центр",
    },
    {
        "name": "portfolio-intourist.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-intourist.jpg",
        "alt": "Ялта-Интурист",
    },
    {
        "name": "portfolio-saki-v2.jpg",
        "url": "https://kedr-plus.ru/images/portfolio-saki.jpg?v=2",
        "alt": "Санаторий Саки",
    },
    {
        "name": "workshop-01.png",
        "url": "https://kedr-plus.ru/images/workshop-01.png",
        "alt": "Работа в цеху",
    },
    {
        "name": "workshop-02.png",
        "url": "https://kedr-plus.ru/images/workshop-02.png",
        "alt": "Сушильная камера",
    },
    {
        "name": "workshop-03.png",
        "url": "https://kedr-plus.ru/images/workshop-03.png",
        "alt": "Шлифовка дверного полотна",
    },
    {
        "name": "workshop-08.png",
        "url": "https://kedr-plus.ru/images/workshop-08.png",
        "alt": "Контроль качества",
    },
    {
        "name": "workshop-10.png",
        "url": "https://kedr-plus.ru/images/workshop-10.png",
        "alt": "Фрезеровка",
    },
    {
        "name": "workshop-11.png",
        "url": "https://kedr-plus.ru/images/workshop-11.png",
        "alt": "Работа мастеров",
    },
    {
        "name": "workshop-13.png",
        "url": "https://kedr-plus.ru/images/workshop-13.png",
        "alt": "Калибровка древесины",
    },
    {
        "name": "workshop-14.png",
        "url": "https://kedr-plus.ru/images/workshop-14.png",
        "alt": "Строгание заготовок",
    },
]


def request_json(url: str) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=60) as response:
        return json.load(response)


def safe_slug(value: str) -> str:
    translit = str.maketrans(
        {
            "а": "a",
            "б": "b",
            "в": "v",
            "г": "g",
            "д": "d",
            "е": "e",
            "ё": "e",
            "ж": "zh",
            "з": "z",
            "и": "i",
            "й": "y",
            "к": "k",
            "л": "l",
            "м": "m",
            "н": "n",
            "о": "o",
            "п": "p",
            "р": "r",
            "с": "s",
            "т": "t",
            "у": "u",
            "ф": "f",
            "х": "h",
            "ц": "ts",
            "ч": "ch",
            "ш": "sh",
            "щ": "sch",
            "ъ": "",
            "ы": "y",
            "ь": "",
            "э": "e",
            "ю": "yu",
            "я": "ya",
        }
    )
    value = value.lower().translate(translit)
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    ascii_value = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return ascii_value or "image"


def extension_for(item: dict[str, Any], content_type: str = "") -> str:
    source_name = item.get("name") or ""
    suffix = Path(source_name).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
        return ".jpg" if suffix == ".jpeg" else suffix

    mime_type = item.get("mime_type") or content_type
    guessed = mimetypes.guess_extension(mime_type or "")
    if guessed == ".jpe":
        return ".jpg"
    return guessed or ".jpg"


def relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def download_file(url: str, path: Path, expected_size: int | None = None) -> tuple[int, str]:
    if path.exists() and (expected_size is None or path.stat().st_size == expected_size):
        return path.stat().st_size, mimetypes.guess_type(path.name)[0] or ""

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(f"{path.suffix}.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    command = [
        "curl",
        "-4",
        "--http1.1",
        "-L",
        "--fail",
        "--silent",
        "--show-error",
        "--connect-timeout",
        "15",
        "--max-time",
        "120",
        "--retry",
        "3",
        "--retry-delay",
        "1",
        "--speed-time",
        "20",
        "--speed-limit",
        "1024",
        "-A",
        USER_AGENT,
        "-o",
        str(tmp_path),
        url,
    ]
    subprocess.run(command, check=True)
    tmp_path.replace(path)
    return path.stat().st_size, mimetypes.guess_type(path.name)[0] or ""


def fetch_yandex_items(public_key: str) -> list[dict[str, Any]]:
    api_url = "https://cloud-api.yandex.net/v1/disk/public/resources"
    limit = 1000
    offset = 0
    items: list[dict[str, Any]] = []

    while True:
        query = urlencode(
            {
                "public_key": public_key,
                "limit": limit,
                "offset": offset,
                "fields": "_embedded.items.name,_embedded.items.type,_embedded.items.mime_type,_embedded.items.size,_embedded.items.file,_embedded.items.preview,_embedded.items.path,_embedded.total,name,type",
            }
        )
        data = request_json(f"{api_url}?{query}")
        embedded = data.get("_embedded") or {}
        page_items = embedded.get("items") or []
        items.extend(page_items)
        total = embedded.get("total") or len(items)
        if len(items) >= total or not page_items:
            return items
        offset += len(page_items)


def fetch_yandex_archive_url(public_key: str) -> str:
    api_url = "https://cloud-api.yandex.net/v1/disk/public/resources/download"
    query = urlencode({"public_key": public_key})
    data = request_json(f"{api_url}?{query}")
    href = data.get("href")
    if not href:
        raise RuntimeError(f"Yandex Disk did not return archive href for {public_key}")
    return href


def extracted_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and not any(part.startswith("__MACOSX") for part in path.parts)
    )


def download_yandex_assets() -> list[dict[str, Any]]:
    manifest_items: list[dict[str, Any]] = []

    for category, config in YANDEX_CATEGORIES.items():
        target_dir = YANDEX_ROOT / category
        items = [item for item in fetch_yandex_items(config["public_key"]) if item.get("type") == "file"]
        archive_url = fetch_yandex_archive_url(config["public_key"])
        archive_path = DOWNLOAD_ROOT / f"{category}.zip"
        extract_dir = EXTRACT_ROOT / category

        print(f"{category}: {len(items)} files")
        DOWNLOAD_ROOT.mkdir(parents=True, exist_ok=True)
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        extract_dir.mkdir(parents=True, exist_ok=True)
        if target_dir.exists():
            shutil.rmtree(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)

        print(f"  archive {archive_path.name}")
        download_file(archive_url, archive_path)
        with zipfile.ZipFile(archive_path) as archive:
            archive.extractall(extract_dir)

        extracted = extracted_files(extract_dir)
        extracted_by_name = {path.name: path for path in extracted}
        if len(extracted) != len(items):
            print(f"  warning: metadata has {len(items)} files, archive has {len(extracted)} files")

        for index, item in enumerate(items, start=1):
            original_name = item.get("name") or f"image-{index}"
            extracted_path = extracted_by_name.get(original_name)
            if not extracted_path:
                candidates = [path for path in extracted if path.name.casefold() == original_name.casefold()]
                extracted_path = candidates[0] if candidates else None
            if not extracted_path:
                print(f"  skip without archive file: {original_name}")
                continue

            ext = extension_for(item)
            filename = f"{index:03d}-{safe_slug(Path(original_name).stem)}{ext}"
            target_path = target_dir / filename
            shutil.copyfile(extracted_path, target_path)
            size = target_path.stat().st_size
            manifest_items.append(
                {
                    "source": "yandex-disk",
                    "category": category,
                    "categoryTitle": config["title"],
                    "originalName": original_name,
                    "file": relative(target_path),
                    "size": size,
                    "declaredSize": item.get("size"),
                    "mimeType": item.get("mime_type") or mimetypes.guess_type(target_path.name)[0],
                    "publicKey": config["public_key"],
                    "sourceUrl": config["public_key"],
                    "sourcePath": item.get("path"),
                }
            )
            print(f"  {index:03d}/{len(items):03d} {filename}")

    return manifest_items


def download_current_site_assets() -> list[dict[str, Any]]:
    CURRENT_SITE_ROOT.mkdir(parents=True, exist_ok=True)

    print(f"current-site: {len(CURRENT_SITE_IMAGES)} images")

    def download_one(index: int, item: dict[str, str]) -> tuple[int, dict[str, Any]]:
        target_path = CURRENT_SITE_ROOT / item["name"]
        size, content_type = download_file(item["url"], target_path)
        return index, (
            {
                "source": "current-site",
                "category": "current-site",
                "originalName": Path(urlparse(item["url"]).path).name,
                "file": relative(target_path),
                "size": size,
                "mimeType": content_type or mimetypes.guess_type(target_path.name)[0],
                "url": item["url"],
                "alt": item["alt"],
            }
        )

    completed: list[tuple[int, dict[str, Any]]] = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = [
            executor.submit(download_one, index, item)
            for index, item in enumerate(CURRENT_SITE_IMAGES, start=1)
        ]
        for future in as_completed(futures):
            index, manifest_item = future.result()
            completed.append((index, manifest_item))
            print(f"  {index:02d}/{len(CURRENT_SITE_IMAGES):02d} {Path(manifest_item['file']).name}")

    return [item for _, item in sorted(completed, key=lambda pair: pair[0])]


def write_manifest(items: list[dict[str, Any]]) -> None:
    categories: dict[str, dict[str, Any]] = {}
    for item in items:
        key = item["category"]
        bucket = categories.setdefault(
            key,
            {
                "count": 0,
                "title": item.get("categoryTitle") or key,
                "sources": sorted({x["source"] for x in items if x["category"] == key}),
            },
        )
        bucket["count"] += 1

    manifest = {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "counts": {
            "total": len(items),
            "yandexTotal": sum(1 for item in items if item["source"] == "yandex-disk"),
            "currentSiteTotal": sum(1 for item in items if item["source"] == "current-site"),
            "byCategory": categories,
        },
        "items": items,
    }
    ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest: {relative(MANIFEST_PATH)}")


def main() -> None:
    items = []
    items.extend(download_yandex_assets())
    items.extend(download_current_site_assets())
    write_manifest(items)
    if EXTRACT_ROOT.exists():
        shutil.rmtree(EXTRACT_ROOT)


if __name__ == "__main__":
    main()

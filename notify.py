#!/usr/bin/env python3
"""Post Epic Games Store free games (name + link) to a Discord webhook.

Data source: Epic's public JSON endpoint behind the store's "Free Games" page.
No API key needed. Standard library only.

Env vars:
  DRY_RUN=1            print instead of posting, don't touch state
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"
STATE_FILE = Path(__file__).with_name("state.json")
STORE = "https://store.epicgames.com"
UA = "Mozilla/5.0 (epic-free-discord)"


def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def fetch_elements(locale, country):
    url = f"{API}?locale={locale}&country={country}&allowCountries={country}"
    data = json.loads(http(url))
    return data["data"]["Catalog"]["searchStore"]["elements"]


def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def page_slug(el):
    for m in (el.get("catalogNs") or {}).get("mappings") or []:
        if m.get("pageSlug"):
            return m["pageSlug"]
    for m in el.get("offerMappings") or []:
        if m.get("pageSlug"):
            return m["pageSlug"]
    return el.get("productSlug") or el.get("urlSlug")


def free_offers(el):
    """Yield (start, end) for 100%-off windows that are live-or-scheduled."""
    for group in ((el.get("promotions") or {}).get("promotionalOffers") or []):
        for o in group.get("promotionalOffers") or []:
            if (o.get("discountSetting") or {}).get("discountPercentage") == 0:
                yield parse_dt(o["startDate"]), parse_dt(o["endDate"])


def collect(elements, now):
    """Games that are free right now."""
    games = []
    for el in elements:
        slug = page_slug(el)
        if not slug:
            continue
        for start, end in free_offers(el):
            if not (start <= now < end):   # skip anything not live at this moment
                continue
            games.append({
                "id": f"{el['id']}|{start.isoformat()}",
                "title": el["title"],
                "url": f"{STORE}/p/{slug}",
            })
    return games


def format_game(g):
    # <url> stops Discord from adding a big preview card; remove the <> to get one.
    return f"**{g['title']}**\n<{g['url']}>"


def post_discord(webhook, games):
    for i in range(0, len(games), 10):
        chunk = games[i:i + 10]
        content = "🎁 **Free on Epic Games Store now!**\n\n" + "\n\n".join(format_game(g) for g in chunk)
        http(webhook, json.dumps({"content": content}).encode(), {"Content-Type": "application/json"})


def main():
    dry = os.environ.get("DRY_RUN") == "1"
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "")
    if not webhook and not dry:
        sys.exit("DISCORD_WEBHOOK_URL is not set")

    src = os.environ.get("EPIC_FIXTURE")  # local testing only
    if src:
        elements = json.loads(Path(src).read_text())["data"]["Catalog"]["searchStore"]["elements"]
    else:
        elements = fetch_elements(os.environ.get("EPIC_LOCALE", "ja"), os.environ.get("EPIC_COUNTRY", "JP"))

    games = collect(elements, datetime.now(timezone.utc))

    seen = set(json.loads(STATE_FILE.read_text())) if STATE_FILE.exists() else set()
    new = [g for g in games if g["id"] not in seen]

    if not new:
        print("Nothing new.")
        return

    if dry:
        print("\n\n".join(format_game(g) for g in new))
        return

    post_discord(webhook, new)

    seen = (seen & {g["id"] for g in games}) | {g["id"] for g in new}
    STATE_FILE.write_text(json.dumps(sorted(seen), indent=2))
    print(f"Posted {len(new)} game(s).")


if __name__ == "__main__":
    main()
# Epic free games -> Discord

Posts to a Discord channel when Epic Games Store has a new free game (and when one is announced as upcoming).
Runs on GitHub Actions, so it costs nothing and needs no server.

## How it works

- `notify.py` calls Epic's public endpoint (the one the store's Free Games page uses):
  `store-site-backend-static.ak.epicgames.com/freeGamesPromotions`
- A game counts as free when it has a promotion with `discountPercentage == 0`.
  `promotionalOffers` = free now, `upcomingPromotionalOffers` = free soon.
- `state.json` remembers what was already posted (committed back by the workflow), so no duplicates.
- Hourly cron catches the Thursday rotation and the daily December giveaways.

## Config

Edit `EPIC_LOCALE` / `EPIC_COUNTRY` in `.github/workflows/epic.yml` (default `ja` / `JP`).

## Test locally

    ./tests/run.sh                                   # mock Discord + fixture
    DRY_RUN=1 python3 notify.py                      # real Epic data, print only

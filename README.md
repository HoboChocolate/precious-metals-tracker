# Precious Metals Tracker

A small desktop app that shows live spot prices for **gold, silver, platinum, and palladium** in a clean window with dark and light themes. No account, no API key, nothing to install beyond Python.

🔗 **Project page:** [hobochocolate.com/metals-tracker](https://hobochocolate.com/metals-tracker)

![Dark theme](screenshots/DARK.png)
![Light theme](screenshots/LIGHT.png)

## Features

- Live prices for gold (Au), silver (Ag), platinum (Pt), and palladium (Pd)
- **19 currencies**, from US dollars to euros, pounds, yen, rupees and rand
- Show prices per troy ounce, gram, kilogram, or pound — or, strictly for daydreaming, by the **ton**
- **Which way it moved:** each metal shows the change since the last reading, with an arrow, an amount and a percentage, in green or red
- **Track your stack:** enter how many troy ounces of each metal you own, and the app shows what each pile is worth plus a running total
- **Remembers everything** between runs: theme, currency, unit, refresh rate and your holdings
- Auto-refresh every 1, 5, 15 (the default), or 30 minutes, or every hour
- A modern look: gradient background and rounded cards, in dark and light themes you can switch on the fly
- Stays responsive while fetching prices (the network work runs in the background)
- Picks the nicest font your system has, so it doesn't look like a 1995 dialog box
- A launcher and an icon, so it lives in the applications menu like anything else
- One file, no third-party packages

## Requirements

- Python 3 (with Tkinter, which comes with Python on most systems)
- An internet connection

Developed and tested on Linux Mint.

## Running it

1. Download `metals.py`
2. Open a terminal in the folder where you saved it
3. Run:

```
python3 metals.py
```

If you get an error about `tkinter` on Debian, Ubuntu, or Mint, install it with:

```
sudo apt install python3-tk
```

## Putting it in the menu

A launcher and an icon come with it. From the folder you keep the app in:

```
bash install.sh
```

That puts **Metals Tracker** in the applications menu, with its icon at every
size the desktop might ask for. Nothing needs root and nothing lands outside
your home folder: the menu entry points back at wherever `metals.py` already
lives, so if you move the folder later, run it again from the new spot.

To take it back out:

```
bash install.sh --uninstall
```

Either way the app itself is left alone.

## Using it

**Holdings.** Click **Edit holdings...** and type how many **troy ounces** of each metal you own. Leave a box empty for none. Holdings are always in troy ounces, whatever you've picked in the Unit dropdown, since that's how metal is actually sold. A "Your holdings" card appears at the bottom once you own something.

**The ton.** A ton here is the American short ton, 2,000 pounds, which works out to 29,166.67 troy ounces. It is not a useful unit for buying precious metals. It is a very good unit for finding out that a ton of gold costs about as much as a decent apartment building.

**Currency.** Changing the currency fetches fresh prices, because the price service does the converting. Changing the *unit* doesn't fetch anything, since that's just arithmetic on a price already in hand.

**The change arrows.** These compare against the previous reading, not against yesterday's close. Your last prices are saved when you quit, so the first reading after you reopen the app shows how things moved while you were away.

## How it works

The app asks [gold-api.com](https://gold-api.com) for each metal's price, using a free public endpoint that needs no key. Adding a currency code to the URL (`/price/XAU/EUR`) makes the service return that currency, along with the sign to print in front of it. Fetching happens in a background thread and hands its results to the window through a queue, so the window never freezes while it waits on the internet. Each refresh pauses briefly between requests to stay friendly to the free service.

Prices always arrive per troy ounce; the app converts that to the unit you pick, so switching units is instant and doesn't fetch anything new.

The whole window is drawn on a Tkinter canvas, which is what lets the gradient show behind everything. The dropdowns and buttons are real widgets sitting on top of it, each one sitting on a rounded "pill" drawn on the canvas behind it, so their square corners never show. Each pill is measured from the widget it sits behind rather than guessed at, so the layout still holds together if your system draws text bigger or smaller than mine does.

Tkinter can't fall back from one font to another the way a web page can, so on startup the app asks your system which fonts it has and takes the first one it recognises from a short list. Mint always has DejaVu Sans, so it always lands somewhere.

Your settings live in a small JSON file at:

```
~/.config/metals-tracker/settings.json
```

Delete it to start over with the defaults. If it's missing or damaged the app shrugs and uses the defaults, and if it can't be written the app keeps running without complaint.

Colors, fonts, layout sizes and spacing, metals, units, currencies, and refresh options all sit in clearly labeled blocks at the top of `metals.py`, so they're easy to change.

## Data source and disclaimer

Prices come from [gold-api.com](https://gold-api.com) and are used under its [terms of service](https://gold-api.com/terms).

Prices may be delayed or inaccurate. The holdings total is a rough idea of what your metal is worth at spot, not an offer, an appraisal, or what a dealer would pay you. **This is not financial advice. Don't make financial decisions based on this app.**

## Built with

Designed and directed by **HoboChocolate**, built with help from [Claude](https://claude.ai) (Anthropic). Every feature started as a plain-English request, then was read, tested, and tweaked by hand.

## Ideas for later

- Price alerts: tell me when silver crosses a number I pick
- A small chart of the last few hours or days (the service has history and OHLC endpoints)
- More from the same source: copper (HG), and bitcoin and ether if the mood strikes
- Record what you paid, so the holdings card can show gain and loss, not just value
- A phone version. Tkinter doesn't run on Android, so this means rebuilding the window in something like BeeWare's Toga; the price-fetching and conversion code would carry over as is

## License

MIT. See the `LICENSE` file for details.

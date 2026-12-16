import json
import os
import queue
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from urllib.request import Request, urlopen


# Precious Metals Tracker. Designed by HoboChocolate
# Built with help from Claude.
# I wanted a simple and free Precious Metals Tracker for my desktop.
# Couldn't find one, so here it is.
# Functionality and simplicity now. Bells and whistles later on.

# AU is that Gold?!
# Ag it's just Silver.

# Later on arrived: it remembers your settings, shows which way prices
# moved, totals up the stack you own, and talks in 19 currencies.


# ---- Make it Pretty

# ---- Themes ----
# The window is one big canvas. The background is a gradient that fades
# from "bg_top" to "bg_bottom", and each metal sits on a rounded "card".
THEMES = {
    "Dark": {
        "bg_top": "#232a3d",       # gradient color at the top of the window
        "bg_bottom": "#0e1018",    # gradient color at the bottom
        "card": "#1c2130",         # background of each metal card
        "text": "#e8eaf0",         # default text
        "muted": "#8b91a5",        # small, quiet text
        "up": "#4ecb8d",           # price went up
        "down": "#f0646a",         # price went down
        "menu_bg": "#262c3e",      # the pill behind a dropdown
        "menu_hover": "#343c55",   # that pill, hovered
        "menu_edge": "#3a4260",    # outline on the holdings input boxes
        "card_border": "#9aa3b8",  # silver, around the cards
        "pill_border": "#c9a24a",  # gold, around the dropdowns
        "metals": {
            "XAU": "#ffd166",      # warm gold
            "XAG": "#d0d4dc",      # bright silver
            "XPT": "#7fd4f0",      # icy blue
            "XPD": "#c9a0e8",      # soft violet
        },
    },
    "Light": {
        "bg_top": "#f4f7fb",
        "bg_bottom": "#d6dfec",
        "card": "#ffffff",
        "text": "#1f2430",
        "muted": "#6a7185",
        "up": "#1e8e5a",
        "down": "#c0392b",
        "menu_bg": "#ffffff",
        "menu_hover": "#e6ebf3",
        "menu_edge": "#c6cfdd",
        "card_border": "#9fa8b8",  # silver, a touch darker so it shows on white
        "pill_border": "#b8860b",  # gold, the same one the Gold card uses
        "metals": {
            "XAU": "#b8860b",      # deep gold
            "XAG": "#6b6f78",      # medium grey
            "XPT": "#1f7fa8",      # steel blue
            "XPD": "#7b4fa6",      # purple
        },
    },
}

# ---- Fonts ----
# Tkinter can't fall back from one font to the next the way a web page can,
# so we ask the system what it actually has and take the first of these it
# knows. DejaVu Sans ships with Mint, so the list always lands somewhere.
FONT_CHOICES = ["Inter", "Ubuntu", "Cantarell", "Noto Sans", "Open Sans",
                "Segoe UI", "DejaVu Sans", "Arial", "Helvetica"]

# These get their real values from choose_fonts(), once the window exists.
FONT_TITLE = FONT_SUBTITLE = FONT_BADGE = FONT_NAME = FONT_PRICE = None
FONT_PRICE_LONG = FONT_SMALL = FONT_TINY = FONT_LABEL = None
FONT_DROPDOWN = FONT_MENU = None


def choose_fonts():
    """Pick the nicest font that's installed, and build every size from it."""
    global FONT_TITLE, FONT_SUBTITLE, FONT_BADGE, FONT_NAME, FONT_PRICE
    global FONT_PRICE_LONG, FONT_SMALL, FONT_TINY, FONT_LABEL
    global FONT_DROPDOWN, FONT_MENU
    installed = set(tkfont.families())
    family = next((name for name in FONT_CHOICES if name in installed),
                  "TkDefaultFont")
    FONT_TITLE = (family, scaled(23, 11), "bold")   # at the top
    FONT_SUBTITLE = (family, scaled(10, 7))         # the line under it
    FONT_BADGE = (family, scaled(12, 7), "bold")    # "Au" in the circle
    FONT_NAME = (family, scaled(14, 8), "bold")     # Gold, Silver, ...
    FONT_PRICE = (family, scaled(21, 10), "bold")   # the big number
    FONT_PRICE_LONG = (family, scaled(15, 8), "bold")  # ...when it is huge
    FONT_SMALL = (family, scaled(10, 7))   # "per troy ounce", the change
    FONT_TINY = (family, scaled(9, 7))     # the "you own this much" line
    FONT_LABEL = (family, scaled(8, 6), "bold")     # REFRESH, UNIT, ...
    FONT_DROPDOWN = (family, scaled(12, 8), "bold")  # dropdowns, button
    FONT_MENU = (family, scaled(11, 7))    # the list that drops down
    return family


# ---- Fitting the window to the screen ----
# The window is laid out at 540 x 785. That is taller than some laptop
# screens, and a window taller than the desktop puts its own bottom edge
# out of reach, where no amount of dragging will get it back. So the
# screen is measured first, and every size below - the fonts as well as
# the spacing - goes through scaled(). One number sets the whole thing.
DESIGN_WIDTH, DESIGN_HEIGHT = 540, 785
SCREEN_MARGIN_W = 60       # left for the desktop's own edges
SCREEN_MARGIN_H = 110      # left for the panel and the title bar
SMALLEST_SCALE = 0.6       # past this it would be too small to read


def screen_size():
    """How big the screen is, in pixels.

    The real window does not exist yet, so this makes one of its own,
    never shows it, asks it, and throws it away.
    """
    probe = tk.Tk()
    probe.withdraw()
    size = (probe.winfo_screenwidth(), probe.winfo_screenheight())
    probe.destroy()
    return size


def pick_scale():
    """How much of the full-size design this screen has room for.

    1.0 is the full size and 0.8 is four fifths of it. Never more than
    1.0: a roomy screen gets the design exactly as it was drawn.
    """
    try:
        screen_w, screen_h = screen_size()
    except tk.TclError:
        return 1.0        # no screen to ask, as under a test
    across = (screen_w - SCREEN_MARGIN_W) / DESIGN_WIDTH
    down = (screen_h - SCREEN_MARGIN_H) / DESIGN_HEIGHT
    return max(SMALLEST_SCALE, min(1.0, across, down))


SCALE = pick_scale()


def scaled(pixels, least=1):
    """A measurement from the full-size design, shrunk to this screen."""
    return max(least, round(pixels * SCALE))


WINDOW_WIDTH = scaled(DESIGN_WIDTH)
WINDOW_HEIGHT = scaled(DESIGN_HEIGHT)

# ---- Layout (pixels) ----
PAD = scaled(20)      # space between the window edge and the cards
CARD_HEIGHT = scaled(82)
CARD_GAP = scaled(8)  # space between cards
CARD_RADIUS = scaled(14)   # how round the card corners are
CARDS_TOP = scaled(96)     # where the first card starts
TOTAL_HEIGHT = scaled(54)  # the "Your holdings" card at the bottom
SETTINGS_GAP = scaled(26)  # space above the first row of captions
CAPTION_GAP = scaled(15)   # from a caption down to the TOP of its pill, so
                      # they can never overlap however big the font gets
ROW_GAP = scaled(22)  # from one row's pills down to the next row's captions
BUTTON_GAP = scaled(30)    # from the last pills down to the button's pill
PILL_PAD_X = scaled(8)     # how far the pill sticks out past the widget
PILL_PAD_Y = scaled(5)
PILL_RADIUS = scaled(12)
CARD_BORDER = 2       # thickness of the silver edge on the cards
PILL_BORDER = 2       # thickness of the gold edge on the dropdowns

CHEVRON = "▾"    # the small arrow on the right of each dropdown

# What the desktop calls this window. The launcher's StartupWMClass has
# to match it, or the taskbar treats the running app as a stranger and
# shows it a blank icon of its own instead of ours.
APP_ID = "MetalsTracker"

# short symbol, full name, symbol used to ask for the price
METALS = [
    ("Au", "Gold", "XAU"),
    ("Ag", "Silver", "XAG"),
    ("Pt", "Platinum", "XPT"),
    ("Pd", "Palladium", "XPD"),
]

# Dropdown choices: label -> seconds
INTERVALS = {
    "1 minute": 60,
    "5 minutes": 300,
    "15 minutes": 900,
    "30 minutes": 1800,
    "1 hour": 3600,
}
DEFAULT_INTERVAL = "15 minutes"

# Weight units: label -> how many grams are in one of them.
# The price service always answers per troy ounce, and we convert.
GRAMS_PER_TROY_OUNCE = 31.1034768
UNITS = {
    "Troy ounce": GRAMS_PER_TROY_OUNCE,
    "Gram": 1,
    "Kilogram": 1000,
    "Pound": 453.59237,             # an everyday (avoirdupois) pound
    "Ton": 907184.74,               # 2,000 lb. Purely for daydreaming.
}
DEFAULT_UNIT = "Troy ounce"

# Currencies the price service can answer in: code -> the sign to show.
# Unlike units, changing this means asking the service again, because it
# does the converting on its end.
CURRENCIES = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "CAD": "CA$",
    "AUD": "A$",
    "CHF": "Fr",
    "CNY": "¥",
    "HKD": "HK$",
    "SGD": "S$",
    "SEK": "kr",
    "NOK": "kr",
    "DKK": "kr",
    "NZD": "NZ$",
    "MXN": "$",
    "INR": "₹",
    "BRL": "R$",
    "ZAR": "R",
    "KRW": "₩",
}
DEFAULT_CURRENCY = "USD"

# Settings live here, in the usual spot for Linux config files.
SETTINGS_PATH = os.path.expanduser("~/.config/metals-tracker/settings.json")

result_queue = queue.Queue()  # the "mailbox" the worker drops results into
refresh_id = None             # remembers the pending timer so we can cancel it
is_fetching = False           # True while the worker is busy
prices = {}                   # latest price per troy ounce, or None if it failed
previous_prices = {}          # the reading before this one, for the arrows
price_currency = DEFAULT_CURRENCY   # what currency `prices` is actually in
currency_sign = "$"           # the sign to put in front of an amount
holdings = {}                 # symbol -> troy ounces you own
last_updated = ""             # text shown at the bottom of the window
redraw_id = None              # pending redraw while the window is being resized


# ---- Remembering things between runs


def load_settings():
    """Read the saved settings. A missing or damaged file just means defaults."""
    try:
        with open(SETTINGS_PATH) as settings_file:
            return json.load(settings_file)
    except Exception:
        return {}


def save_settings(*args):
    """Write everything worth remembering. Called whenever something changes."""
    data = {
        "theme": theme_choice.get(),
        "interval": interval_choice.get(),
        "unit": unit_choice.get(),
        "currency": currency_choice.get(),
        "holdings": holdings,
        "last_prices": prices,
        "last_prices_currency": price_currency,
    }
    try:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, "w") as settings_file:
            json.dump(data, settings_file, indent=2)
    except Exception:
        pass  # not being able to save settings is no reason to stop


def saved_choice(saved, key, choices, default):
    """Use a saved setting only if it's still one of the real choices."""
    value = saved.get(key)
    return value if value in choices else default


# ---- Do Some Work


def get_price(symbol, currency):
    """Ask gold-api.com for one metal's price, per troy ounce, in `currency`."""
    url = f"https://api.gold-api.com/price/{symbol}/{currency}"
    request = Request(url, headers={"User-Agent": "metals-tracker"})
    with urlopen(request, timeout=10) as response:
        answer = json.load(response)
    return answer["price"], answer.get("currencySymbol")


def fetch_all(currency):
    """WORKER: runs in the background. Never touches the window."""
    results = {}
    sign = None
    for short, name, symbol in METALS:
        try:
            results[symbol], sign_from_service = get_price(symbol, currency)
            sign = sign_from_service or sign
        except Exception:
            results[symbol] = None
        time.sleep(0.5)  # be polite: no more than ~2 requests per second
    result_queue.put((currency, sign, results))


def in_chosen_unit(troy_ounce_price):
    """Convert a per-troy-ounce price into the unit picked in the dropdown."""
    return troy_ounce_price / GRAMS_PER_TROY_OUNCE * UNITS[unit_choice.get()]


def money(amount):
    """Format an amount with the current currency's sign."""
    return f"{currency_sign}{amount:,.2f}"


def trim(number):
    """Show 10 instead of 10.0000, but keep 12.5 as 12.5."""
    return f"{number:,.4f}".rstrip("0").rstrip(".")


def price_text(symbol):
    """Turn the stored troy-ounce price into text for the chosen unit."""
    if symbol not in prices:
        return "loading..."
    if prices[symbol] is None:
        return "unavailable"
    return money(in_chosen_unit(prices[symbol]))


def price_font(text):
    """Shrink the big number when it gets silly long. Hello, Ton."""
    return FONT_PRICE if len(text) <= 14 else FONT_PRICE_LONG


def change_text(symbol):
    """How far this metal moved since the reading before this one."""
    now = prices.get(symbol)
    before = previous_prices.get(symbol)
    if now is None or before is None or before == 0:
        return "", "muted"
    difference = now - before
    percent = difference / before * 100
    if abs(percent) < 0.005:
        return "no change", "muted"
    arrow = "▲" if difference > 0 else "▼"
    sign = "+" if difference > 0 else "-"
    amount = money(abs(in_chosen_unit(difference)))
    mood = "up" if difference > 0 else "down"
    return f"{arrow} {amount}  ({sign}{abs(percent):.2f}%)", mood


def holding_value(symbol):
    """What your stack of this metal is worth, or None if you own none."""
    ounces = holdings.get(symbol)
    price = prices.get(symbol)
    if not ounces or price is None:
        return None
    return ounces * price  # holdings are kept in troy ounces, same as the price


def total_value():
    """Everything you own, added up."""
    total = 0
    for short, name, symbol in METALS:
        value = holding_value(symbol)
        if value is not None:
            total += value
    return total


def any_holdings():
    """True if you've told the app you own anything at all."""
    return any(holdings.get(symbol) for short, name, symbol in METALS)


def refresh():
    """Start a background fetch, then begin watching the mailbox."""
    global is_fetching, last_updated
    if is_fetching:
        return
    is_fetching = True
    last_updated = "Updating..."
    draw()
    threading.Thread(target=fetch_all, args=(currency_choice.get(),),
                     daemon=True).start()
    window.after(100, check_results)


def check_results():
    """Check the mailbox. If results arrived, show them and set the next timer."""
    global is_fetching, refresh_id, last_updated, price_currency, currency_sign
    try:
        currency, sign, results = result_queue.get_nowait()
    except queue.Empty:
        window.after(100, check_results)
        return

    is_fetching = False

    if currency != currency_choice.get():
        refresh()  # the currency changed mid-fetch, so these prices are no use
        return

    # Remember what we had before, so the arrows have something to compare to
    for symbol, price in results.items():
        if price is not None and prices.get(symbol) is not None:
            previous_prices[symbol] = prices[symbol]

    price_currency = currency
    currency_sign = sign or CURRENCIES.get(currency, "")
    prices.update(results)
    last_updated = "Last updated: " + time.strftime("%I:%M:%S %p %Z")
    draw()
    save_settings()

    seconds = INTERVALS[interval_choice.get()]
    refresh_id = window.after(seconds * 1000, refresh)


def on_interval_change(*args):
    """When the refresh dropdown changes, cancel the old timer and refresh now."""
    save_settings()
    if refresh_id is not None:
        window.after_cancel(refresh_id)
    refresh()


def on_currency_change(*args):
    """The service does the converting, so a new currency means a new fetch."""
    global currency_sign
    currency_sign = CURRENCIES.get(currency_choice.get(), "")
    prices.clear()           # old prices are in the old currency
    previous_prices.clear()  # and so is anything we'd compare them to
    save_settings()
    if refresh_id is not None:
        window.after_cancel(refresh_id)
    refresh()


def redraw_and_save(*args):
    """For the unit and theme dropdowns: nothing to fetch, just redraw."""
    draw()
    save_settings()


def on_resize(event):
    """Redraw once the window stops changing size, not on every pixel."""
    global redraw_id
    if redraw_id is not None:
        window.after_cancel(redraw_id)
    redraw_id = window.after(50, draw)


def on_close():
    """Save one last time on the way out."""
    save_settings()
    window.destroy()


# ---- The holdings window


def open_holdings_window():
    """A little window for typing in how much of each metal you own."""
    t = THEMES[theme_choice.get()]
    dialog = tk.Toplevel(window)
    dialog.title("Your holdings")
    dialog.configure(bg=t["card"])
    dialog.resizable(False, False)
    dialog.transient(window)   # keep it on top of the main window
    dialog.grab_set()          # and don't let the main window be clicked

    tk.Label(dialog, text="How many troy ounces do you own?", font=FONT_NAME,
             bg=t["card"], fg=t["text"]).grid(row=0, column=0, columnspan=2,
                                              padx=26, pady=(20, 16))

    boxes = {}
    for row, (short, name, symbol) in enumerate(METALS, start=1):
        tk.Label(dialog, text=name, font=FONT_SMALL, bg=t["card"], fg=t["text"],
                 anchor="w", width=10).grid(row=row, column=0, padx=(26, 10),
                                            pady=6, sticky="w")
        box = tk.Entry(dialog, font=FONT_MENU, width=12, justify="right",
                       bg=t["menu_bg"], fg=t["text"], insertbackground=t["text"],
                       relief="flat", highlightthickness=1,
                       highlightbackground=t["menu_edge"],
                       highlightcolor=t["metals"][symbol])
        owned = holdings.get(symbol)
        if owned:
            box.insert(0, trim(owned))
        box.grid(row=row, column=1, padx=(0, 26), pady=6, ipady=4)
        boxes[symbol] = box

    tk.Label(dialog, text="Leave a box empty for none.", font=FONT_LABEL,
             bg=t["card"], fg=t["muted"]).grid(row=len(METALS) + 1, column=0,
                                               columnspan=2, pady=(14, 0))

    def save_and_close(*args):
        for symbol, box in boxes.items():
            try:
                ounces = float(box.get().replace(",", "").strip())
            except ValueError:
                ounces = 0            # anything that isn't a number counts as none
            if ounces > 0:
                holdings[symbol] = ounces
            else:
                holdings.pop(symbol, None)
        save_settings()
        dialog.destroy()
        draw()

    buttons = tk.Frame(dialog, bg=t["card"])
    buttons.grid(row=len(METALS) + 2, column=0, columnspan=2, pady=20)
    tk.Button(buttons, text="Save", font=FONT_MENU, relief="flat", width=9,
              bd=0, highlightthickness=0, pady=5, bg=t["menu_hover"],
              fg=t["text"], activebackground=t["menu_bg"],
              activeforeground=t["text"],
              command=save_and_close).pack(side="left", padx=7)
    tk.Button(buttons, text="Cancel", font=FONT_MENU, relief="flat", width=9,
              bd=0, highlightthickness=0, pady=5, bg=t["menu_bg"],
              fg=t["muted"], activebackground=t["menu_hover"],
              activeforeground=t["text"],
              command=dialog.destroy).pack(side="left", padx=7)

    first_box = boxes[METALS[0][2]]
    first_box.focus_set()
    first_box.selection_range(0, "end")
    dialog.bind("<Return>", save_and_close)
    dialog.bind("<Escape>", lambda event: dialog.destroy())


# ---- Drawing helpers


def blend(color_a, color_b, amount):
    """Mix two "#rrggbb" colors. amount 0 gives color_a, 1 gives color_b."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * amount) for x, y in zip(a, b)]
    return "#{:02x}{:02x}{:02x}".format(*mixed)


def draw_gradient(width, height, top, bottom):
    """Paint the background one thin line at a time, fading top to bottom."""
    for y in range(height):
        color = blend(top, bottom, y / max(height - 1, 1))
        canvas.create_line(0, y, width, y, fill=color)


def rounded_polygon(x1, y1, x2, y2, radius, fill):
    """A rounded rectangle: two straight bars crossed, plus a quarter circle
    in each corner.

    The tempting way is create_polygon(..., smooth=True), and that was how
    this worked at first. But a smoothed polygon isn't a rounded rectangle:
    Tkinter runs a B-spline through the points, which only approximates the
    corners and bows the straight edges a little. Nest two of them to make a
    border and the two curves don't stay the same distance apart, so the
    border comes out a wobbly one to three pixels thick. Rectangles and arcs
    land on exact coordinates, so the border stays even the whole way round.
    """
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    span = radius * 2
    # A bar across and a bar down, which between them cover everything
    # except the four corners.
    canvas.create_rectangle(x1 + radius, y1, x2 - radius, y2,
                            fill=fill, outline="", width=0)
    canvas.create_rectangle(x1, y1 + radius, x2, y2 - radius,
                            fill=fill, outline="", width=0)
    # Then a quarter circle to round off each corner. The four numbers are
    # the box the full circle would sit in; "start" is the angle it begins
    # at, counting counter-clockwise from east, and each sweeps 90 degrees.
    corners = ((x1, y1, 90),              # top left
               (x2 - span, y1, 0),        # top right
               (x1, y2 - span, 180),      # bottom left
               (x2 - span, y2 - span, 270))   # bottom right
    for left, top, start in corners:
        canvas.create_arc(left, top, left + span, top + span,
                          start=start, extent=90, style="pieslice",
                          fill=fill, outline="", width=0)


def draw_rounded_rect(x1, y1, x2, y2, radius, fill, border_color="", border=0):
    """A rounded rectangle, with an optional border.

    The border is a second rounded rectangle drawn underneath and a little
    bigger all round, rather than an outline on the shape itself. Tkinter
    strokes a smoothed polygon along a spline, and that stroke drifts a pixel
    off the fill here and there, which leaves hairline gaps in the line. Two
    filled shapes nest inside each other cleanly every time.
    """
    if border_color and border > 0:
        rounded_polygon(x1, y1, x2, y2, radius, border_color)
        rounded_polygon(x1 + border, y1 + border, x2 - border, y2 - border,
                        max(radius - border, 1), fill)
    else:
        rounded_polygon(x1, y1, x2, y2, radius, fill)


def pill_size(widget):
    """Half the width and half the height of the pill that fits this widget.

    Measured from the widget itself, so the layout still holds together if
    the font changes or your system draws things bigger than mine does.
    """
    return (max(widget.winfo_reqwidth(), 100) / 2 + PILL_PAD_X,
            max(widget.winfo_reqheight(), 26) / 2 + PILL_PAD_Y)


def draw_pill(x, y, widget, t):
    """Put a rounded pill behind a widget, so its square corners never show.

    The pill is measured from the widget itself rather than guessed, so it
    still fits if the font changes or your system draws things bigger.
    Returns the pill's bottom edge, so whatever comes next can sit below it.
    """
    half_width, half_height = pill_size(widget)
    draw_rounded_rect(x - half_width, y - half_height,
                      x + half_width, y + half_height,
                      PILL_RADIUS, t["menu_bg"], t["pill_border"], PILL_BORDER)
    canvas.create_window(x, y, window=widget)
    return y + half_height


def draw_card(top, short, name, symbol, t):
    """One metal: a rounded card with a badge, the price, and how it moved."""
    width = canvas.winfo_width()
    color = t["metals"][symbol]
    middle = top + CARD_HEIGHT / 2

    draw_rounded_rect(PAD, top, width - PAD, top + CARD_HEIGHT,
                      CARD_RADIUS, t["card"], t["card_border"], CARD_BORDER)

    # Colored circle with the chemical symbol inside
    badge_x = PAD + scaled(36)
    radius = scaled(20)
    canvas.create_oval(badge_x - radius, middle - radius,
                       badge_x + radius, middle + radius,
                       fill=color, outline="")
    canvas.create_text(badge_x, middle, text=short, font=FONT_BADGE, fill=t["card"])

    # Left: the metal's name, with the change since last check underneath
    canvas.create_text(badge_x + scaled(34), middle - scaled(12), text=name,
                       font=FONT_NAME, fill=t["text"], anchor="w")
    moved, mood = change_text(symbol)
    if moved:
        canvas.create_text(badge_x + scaled(34), middle + scaled(12),
                           text=moved, font=FONT_SMALL, fill=t[mood],
                           anchor="w")

    # Right: price, the unit, and what your own stack of it is worth
    right = width - PAD - scaled(18)
    shown = price_text(symbol)
    canvas.create_text(right, middle - scaled(16), text=shown,
                       font=price_font(shown), fill=color, anchor="e")
    canvas.create_text(right, middle + scaled(6),
                       text="per " + unit_choice.get().lower(),
                       font=FONT_SMALL, fill=t["muted"], anchor="e")
    value = holding_value(symbol)
    if value is not None:
        canvas.create_text(right, middle + scaled(25), font=FONT_TINY,
                           anchor="e",
                           fill=t["text"],
                           text=f"{trim(holdings[symbol])} ozt = {money(value)}")


def draw_total(top, t):
    """A card at the bottom with everything you own added up."""
    width = canvas.winfo_width()
    middle = top + TOTAL_HEIGHT / 2
    draw_rounded_rect(PAD, top, width - PAD, top + TOTAL_HEIGHT,
                      CARD_RADIUS, t["card"], t["card_border"], CARD_BORDER)
    canvas.create_text(PAD + scaled(18), middle, text="Your holdings",
                       font=FONT_NAME, fill=t["text"], anchor="w")
    shown = money(total_value())
    canvas.create_text(width - PAD - scaled(18), middle, text=shown,
                       font=price_font(shown), fill=t["text"], anchor="e")


def draw_settings(top, t):
    """Two rows of dropdowns, then the holdings button, each sat on a pill.

    Every row starts below wherever the row above actually ended, instead of
    a fixed step, so a bigger font pushes things down rather than on top of
    the captions.
    """
    width = canvas.winfo_width()
    column = (width - 2 * PAD) / 2
    rows = [(("REFRESH", interval_dropdown), ("UNIT", unit_dropdown)),
            (("CURRENCY", currency_dropdown), ("THEME", theme_dropdown))]
    y = top
    bottom = top
    for row in rows:
        for i, (caption, dropdown) in enumerate(row):
            x = PAD + column * i + column / 2
            canvas.create_text(x, y, text=caption, font=FONT_LABEL,
                               fill=t["muted"])
            half_height = pill_size(dropdown)[1]
            bottom = draw_pill(x, y + CAPTION_GAP + half_height, dropdown, t)
        y = bottom + ROW_GAP
    draw_pill(width / 2, bottom + BUTTON_GAP + pill_size(holdings_button)[1],
              holdings_button, t)


def style_widgets(t):
    """The dropdowns and the button are real widgets, so they're colored here."""
    for dropdown in (interval_dropdown, unit_dropdown,
                     currency_dropdown, theme_dropdown):
        dropdown.configure(
            text=f"{dropdown.choice.get()}  {CHEVRON}", font=FONT_DROPDOWN,
            bg=t["menu_bg"], fg=t["text"],
            activebackground=t["menu_hover"], activeforeground=t["text"],
        )
        dropdown.popup.configure(
            font=FONT_MENU, bg=t["menu_bg"], fg=t["text"],
            activebackground=t["menu_hover"], activeforeground=t["text"],
        )
    holdings_button.configure(
        font=FONT_DROPDOWN, bg=t["menu_bg"], fg=t["text"],
        activebackground=t["menu_hover"], activeforeground=t["text"],
    )


def draw(*args):
    """Wipe the canvas and draw the whole window again with the current theme."""
    t = THEMES[theme_choice.get()]
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    canvas.delete("all")

    draw_gradient(width, height, t["bg_top"], t["bg_bottom"])

    canvas.create_text(width / 2, scaled(38), text="Precious Metals",
                       font=FONT_TITLE, fill=t["text"])
    canvas.create_text(width / 2, scaled(66), font=FONT_SUBTITLE,
                       fill=t["muted"],
                       text=f"Live spot prices in {currency_choice.get()} per "
                            f"{unit_choice.get().lower()}")

    y = CARDS_TOP
    for short, name, symbol in METALS:
        draw_card(y, short, name, symbol, t)
        y += CARD_HEIGHT + CARD_GAP

    if any_holdings():
        draw_total(y, t)
        y += TOTAL_HEIGHT + CARD_GAP

    style_widgets(t)          # pills are measured from the widgets, so size them first
    draw_settings(y + SETTINGS_GAP, t)

    canvas.create_text(width / 2, height - scaled(18), text=last_updated,
                       font=FONT_SMALL, fill=t["muted"])


def open_dropdown(dropdown):
    """Pop the list open centered under its button, not off to one side.

    A Menubutton always hangs its menu from its left edge, so instead we post
    the menu ourselves and work out the centered position first.
    """
    menu = dropdown.popup
    menu.update_idletasks()
    left = dropdown.winfo_rootx() + (dropdown.winfo_width()
                                     - menu.winfo_reqwidth()) // 2
    top = dropdown.winfo_rooty() + dropdown.winfo_height() + 4
    try:
        menu.tk_popup(left, top)
    finally:
        menu.grab_release()


def use_app_icon():
    """Put the app's own icon on the window and in the taskbar.

    Tk doesn't hold on to an image by itself: if Python throws the
    PhotoImage away the icon goes blank, so the list is handed back to be
    kept in a name. Missing or unreadable icons are no reason to stop, so
    this gives up quietly and you get Tk's plain default instead.
    """
    pictures = []
    try:
        beside_the_script = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return pictures      # no script on disk to look beside
    for size in (128, 64, 48, 32):
        path = os.path.join(beside_the_script, "icons",
                            f"metals-tracker-{size}.png")
        try:
            pictures.append(tk.PhotoImage(file=path))
        except Exception:
            pass
    if pictures:
        try:
            window.iconphoto(True, *pictures)
        except Exception:
            pass
    return pictures


def make_dropdown(variable, choices):
    """A flat dropdown. Tkinter's own OptionMenu still looks like 1995."""
    width = max(len(str(choice)) for choice in choices) + 3  # room for the chevron
    dropdown = tk.Button(window, width=width, relief="flat", overrelief="flat",
                         bd=0, highlightthickness=0, padx=6, pady=5)
    menu = tk.Menu(dropdown, tearoff=0, bd=0, relief="flat",
                   activeborderwidth=0)
    for choice in choices:
        menu.add_command(label=choice,
                         command=lambda picked=choice: variable.set(picked))
    dropdown.configure(command=lambda opened=dropdown: open_dropdown(opened))
    dropdown.choice = variable   # so style_widgets can show the current pick
    dropdown.popup = menu        # tk hands back only a name, so keep the widget
    return dropdown


# ---- Meat and Potatoes

# ---- Build the window ----
settings = load_settings()

window = tk.Tk(className=APP_ID)
window.title("Precious Metals Prices")
window.geometry("%dx%d" % (WINDOW_WIDTH, WINDOW_HEIGHT))
# The smallest the window may be made: in proportion to the screen, so it
# can always be shrunk far enough to fit on it.
window.minsize(scaled(520), scaled(760))

# Kept in a name on purpose: drop the images and the icon goes blank.
app_icon = use_app_icon()

ui_font = choose_fonts()   # needs the window to exist before it can ask

theme_choice = tk.StringVar(value=saved_choice(settings, "theme", THEMES, "Dark"))
interval_choice = tk.StringVar(
    value=saved_choice(settings, "interval", INTERVALS, DEFAULT_INTERVAL))
unit_choice = tk.StringVar(
    value=saved_choice(settings, "unit", UNITS, DEFAULT_UNIT))
currency_choice = tk.StringVar(
    value=saved_choice(settings, "currency", CURRENCIES, DEFAULT_CURRENCY))

price_currency = currency_choice.get()
currency_sign = CURRENCIES.get(price_currency, "$")

# How much of each metal you own, in troy ounces
for saved_symbol, saved_ounces in (settings.get("holdings") or {}).items():
    try:
        saved_ounces = float(saved_ounces)
    except (TypeError, ValueError):
        continue
    if saved_ounces > 0:
        holdings[saved_symbol] = saved_ounces

# Last run's prices, so the very first reading has something to compare to
if settings.get("last_prices_currency") == price_currency:
    for saved_symbol, saved_price in (settings.get("last_prices") or {}).items():
        if saved_price is not None:
            previous_prices[saved_symbol] = saved_price

# Everything is drawn on this canvas, so the gradient can show behind it all
canvas = tk.Canvas(window, highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)

interval_dropdown = make_dropdown(interval_choice, INTERVALS.keys())
unit_dropdown = make_dropdown(unit_choice, UNITS.keys())
currency_dropdown = make_dropdown(currency_choice, CURRENCIES.keys())
theme_dropdown = make_dropdown(theme_choice, THEMES.keys())

holdings_button = tk.Button(window, text="Edit holdings...", relief="flat",
                            overrelief="flat", bd=0, highlightthickness=0,
                            padx=14, pady=5, command=open_holdings_window)

# Measure the widgets now, so the pills behind them come out the right size
style_widgets(THEMES[theme_choice.get()])
window.update_idletasks()

# Hook up the dropdowns and resizing, then start
interval_choice.trace_add("write", on_interval_change)
unit_choice.trace_add("write", redraw_and_save)      # no new fetch, just convert
currency_choice.trace_add("write", on_currency_change)  # this one needs a fetch
theme_choice.trace_add("write", redraw_and_save)
canvas.bind("<Configure>", on_resize)
window.protocol("WM_DELETE_WINDOW", on_close)

window.after(100, refresh)  # first fetch, just after the window appears
window.mainloop()

# HoboChocolate (R. Johnson)/Claude 12/2026

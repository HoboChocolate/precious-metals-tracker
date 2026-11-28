import json
import queue
import threading
import time
import tkinter as tk
from urllib.request import Request, urlopen


# Precious Metals Tracker. Designed by HoboChocolate
# Built with help from Claude.
# I wanted a simple and free Precious Metals Tracker for my desktop.
# Couldn't find one, so here it is.
# Functionality and simplicity now. Bells and whistles later on.

# AU is that Gold?!
# Ag it's just Silver.


# ---- Make it Pretty

# ---- Themes ----
# The window is one big canvas. The background is a gradient that fades
# from "bg_top" to "bg_bottom", and each metal sits on a rounded "card".
THEMES = {
    "Dark": {
        "bg_top": "#232a3d",       # gradient color at the top of the window
        "bg_bottom": "#0e1018",    # gradient color at the bottom
        "card": "#1c2130",         # background of each metal card
        "card_edge": "#2f3650",    # thin outline around each card
        "text": "#e8eaf0",         # default text
        "muted": "#8b91a5",        # small, quiet text
        "menu_bg": "#262c3e",      # dropdown background
        "menu_hover": "#343c55",   # dropdown when hovered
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
        "card_edge": "#d3dae6",
        "text": "#1f2430",
        "muted": "#6a7185",
        "menu_bg": "#ffffff",
        "menu_hover": "#e6ebf3",
        "metals": {
            "XAU": "#b8860b",      # deep gold
            "XAG": "#6b6f78",      # medium grey
            "XPT": "#1f7fa8",      # steel blue
            "XPD": "#7b4fa6",      # purple
        },
    },
}

# ---- Fonts (name, size, style) ----
FONT_TITLE = ("Arial", 20, "bold")
FONT_SUBTITLE = ("Arial", 10)
FONT_BADGE = ("Arial", 12, "bold")    # the "Au" inside the colored circle
FONT_NAME = ("Arial", 14, "bold")
FONT_PRICE = ("Arial", 20, "bold")
FONT_SMALL = ("Arial", 10)
FONT_LABEL = ("Arial", 8, "bold")     # tiny captions above the dropdowns
FONT_MENU = ("Arial", 12)             # dropdown menus

# ---- Layout (pixels) ----
PAD = 20              # space between the window edge and the cards
CARD_HEIGHT = 70
CARD_GAP = 10         # space between cards
CARD_RADIUS = 14      # how round the card corners are
CARDS_TOP = 100       # where the first card starts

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
# The price service always answers in USD per troy ounce, and we convert.
GRAMS_PER_TROY_OUNCE = 31.1034768
UNITS = {
    "Troy ounce": GRAMS_PER_TROY_OUNCE,
    "Gram": 1,
    "Kilogram": 1000,
    "Pound": 453.59237,             # an everyday (avoirdupois) pound
}
DEFAULT_UNIT = "Troy ounce"

result_queue = queue.Queue()  # the "mailbox" the worker drops results into
refresh_id = None             # remembers the pending timer so we can cancel it
is_fetching = False           # True while the worker is busy
prices = {}                   # latest price per troy ounce, or None if it failed
last_updated = ""             # text shown at the bottom of the window
redraw_id = None              # pending redraw while the window is being resized


# ---- Do Some Work


def get_price(symbol):
    """Ask gold-api.com for one metal's price in USD per troy ounce."""
    url = f"https://api.gold-api.com/price/{symbol}"
    request = Request(url, headers={"User-Agent": "metals-tracker"})
    with urlopen(request, timeout=10) as response:
        return json.load(response)["price"]


def fetch_all():
    """WORKER: runs in the background. Never touches the window."""
    results = {}
    for short, name, symbol in METALS:
        try:
            results[symbol] = get_price(symbol)
        except Exception:
            results[symbol] = None
        time.sleep(0.5)  # be polite: no more than ~2 requests per second
    result_queue.put(results)


def price_text(symbol):
    """Turn the stored troy-ounce price into text for the chosen unit."""
    if symbol not in prices:
        return "loading..."
    if prices[symbol] is None:
        return "unavailable"
    grams = UNITS[unit_choice.get()]
    price = prices[symbol] / GRAMS_PER_TROY_OUNCE * grams
    return f"${price:,.2f}"


def refresh():
    """Start a background fetch, then begin watching the mailbox."""
    global is_fetching, last_updated
    if is_fetching:
        return
    is_fetching = True
    last_updated = "Updating..."
    draw()
    threading.Thread(target=fetch_all, daemon=True).start()
    window.after(100, check_results)


def check_results():
    """Check the mailbox. If results arrived, show them and schedule the next refresh."""
    global is_fetching, refresh_id, last_updated
    try:
        results = result_queue.get_nowait()
    except queue.Empty:
        window.after(100, check_results)
        return

    prices.update(results)
    last_updated = "Last updated: " + time.strftime("%I:%M:%S %p %Z")
    draw()

    is_fetching = False
    seconds = INTERVALS[interval_choice.get()]
    refresh_id = window.after(seconds * 1000, refresh)


def on_interval_change(*args):
    """When the refresh dropdown changes, cancel the old timer and refresh now."""
    if refresh_id is not None:
        window.after_cancel(refresh_id)
    refresh()


def on_resize(event):
    """Redraw once the window stops changing size, not on every pixel."""
    global redraw_id
    if redraw_id is not None:
        window.after_cancel(redraw_id)
    redraw_id = window.after(50, draw)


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


def draw_rounded_rect(x1, y1, x2, y2, radius, fill, outline):
    """Tkinter has no rounded rectangle, so we make one from a smoothed polygon."""
    points = [
        x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
    ]
    canvas.create_polygon(points, smooth=True, fill=fill, outline=outline)


def draw_card(top, short, name, symbol, t):
    """One metal: a rounded card with a colored badge, the name, and the price."""
    width = canvas.winfo_width()
    color = t["metals"][symbol]
    middle = top + CARD_HEIGHT / 2

    draw_rounded_rect(PAD, top, width - PAD, top + CARD_HEIGHT,
                      CARD_RADIUS, t["card"], t["card_edge"])

    # Colored circle with the chemical symbol inside
    badge_x = PAD + 36
    canvas.create_oval(badge_x - 20, middle - 20, badge_x + 20, middle + 20,
                       fill=color, outline="")
    canvas.create_text(badge_x, middle, text=short, font=FONT_BADGE, fill=t["card"])

    canvas.create_text(badge_x + 34, middle, text=name, font=FONT_NAME,
                       fill=t["text"], anchor="w")

    # Price on the right, with the unit underneath in small text
    right = width - PAD - 18
    canvas.create_text(right, middle - 7, text=price_text(symbol), font=FONT_PRICE,
                       fill=color, anchor="e")
    canvas.create_text(right, middle + 17, text="per " + unit_choice.get().lower(),
                       font=FONT_SMALL, fill=t["muted"], anchor="e")


def draw_settings(top, t):
    """Three dropdowns side by side, each with a tiny caption above it."""
    width = canvas.winfo_width()
    column = (width - 2 * PAD) / 3
    pairs = [("REFRESH", interval_dropdown), ("UNIT", unit_dropdown),
             ("THEME", theme_dropdown)]
    for i, (caption, dropdown) in enumerate(pairs):
        x = PAD + column * i + column / 2
        canvas.create_text(x, top, text=caption, font=FONT_LABEL, fill=t["muted"])
        canvas.create_window(x, top + 22, window=dropdown)


def style_dropdowns(t):
    """Dropdowns are real widgets, not drawings, so they get colored here."""
    for dropdown in (interval_dropdown, unit_dropdown, theme_dropdown):
        dropdown.configure(
            bg=t["menu_bg"], fg=t["text"],
            activebackground=t["menu_hover"], activeforeground=t["text"],
        )
        dropdown["menu"].configure(
            bg=t["menu_bg"], fg=t["text"],
            activebackground=t["menu_hover"], activeforeground=t["text"],
        )


def draw(*args):
    """Wipe the canvas and draw the whole window again with the current theme."""
    t = THEMES[theme_choice.get()]
    width = canvas.winfo_width()
    height = canvas.winfo_height()
    canvas.delete("all")

    draw_gradient(width, height, t["bg_top"], t["bg_bottom"])

    canvas.create_text(width / 2, 38, text="Precious Metals",
                       font=FONT_TITLE, fill=t["text"])
    canvas.create_text(width / 2, 66, font=FONT_SUBTITLE, fill=t["muted"],
                       text="Live spot prices in USD per " + unit_choice.get().lower())

    for i, (short, name, symbol) in enumerate(METALS):
        draw_card(CARDS_TOP + i * (CARD_HEIGHT + CARD_GAP), short, name, symbol, t)

    settings_top = CARDS_TOP + len(METALS) * (CARD_HEIGHT + CARD_GAP) + 14
    draw_settings(settings_top, t)
    style_dropdowns(t)

    canvas.create_text(width / 2, height - 20, text=last_updated,
                       font=FONT_SMALL, fill=t["muted"])


def make_dropdown(variable, choices):
    """A flat, modern-looking dropdown menu."""
    dropdown = tk.OptionMenu(window, variable, *choices)
    dropdown.config(highlightthickness=0, bd=0, relief="flat",
                    font=FONT_MENU, width=10, padx=8, pady=4)
    dropdown["menu"].config(font=FONT_MENU, bd=0, relief="flat")
    return dropdown


# ---- Meat and Potatoes

# ---- Build the window ----
window = tk.Tk()
window.title("Precious Metals Prices")
window.geometry("500x540")
window.minsize(480, 520)

theme_choice = tk.StringVar(value="Dark")
interval_choice = tk.StringVar(value=DEFAULT_INTERVAL)
unit_choice = tk.StringVar(value=DEFAULT_UNIT)

# Everything is drawn on this canvas, so the gradient can show behind it all
canvas = tk.Canvas(window, highlightthickness=0, bd=0)
canvas.pack(fill="both", expand=True)

interval_dropdown = make_dropdown(interval_choice, INTERVALS.keys())
unit_dropdown = make_dropdown(unit_choice, UNITS.keys())
theme_dropdown = make_dropdown(theme_choice, THEMES.keys())

# Hook up the dropdowns and resizing, then start
interval_choice.trace_add("write", on_interval_change)
unit_choice.trace_add("write", draw)    # no new fetch needed, just convert
theme_choice.trace_add("write", draw)
canvas.bind("<Configure>", on_resize)

window.after(100, refresh)  # first fetch, just after the window appears
window.mainloop()

# HoboChocolate (R. Johnson)/Claude 11/2026

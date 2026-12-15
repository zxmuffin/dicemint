"""Tkinter front end for Dicemint.

Builds the single-window interface around :mod:`dicemint_core`: the phrase
builder, the optional password-policy checkboxes, the length limit, the
strength counter with its tier bar, and the copy button. Importing this
module does not open anything; the window starts in :func:`main`.
"""
import os
import sys
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, font as tkfont
except ImportError as exc:  # pragma: no cover - platform dependent
    raise ImportError(
        "Dicemint needs Tkinter, which isn't installed in this Python.\n"
        "Debian/Ubuntu: sudo apt install python3-tk\n"
        "Fedora: sudo dnf install python3-tkinter\n"
        "Windows/macOS: use the python.org installer, it bundles Tk."
    ) from exc

import dicemint_core
from dicemint_core import (
    DEFAULT_SPECIALS,
    LimitFitError,
    WordlistError,
    generate_compliant_phrase,
    parse_wordlist,
    validate_wordmap,
)

# ====== Field settings ======
LABEL_GAP = 8        # px of air between the label column and its controls
NARROW_WIDTH = 4     # ~25 % of the former width: words, separator, limit
# The column is measured from the widest caption, not from a character
# count: DejaVu is wider than Segoe UI, and 19 chars starved the list.
COUNTER_INSET = 14   # border and padding the title text cannot use
WINDOW_WIDTH = 320   # window width is fixed (the left column only)
WINDOW_HEIGHT = 470  # provisional size; refined from the layout
BATCH_INDEX_WIDTH = 44      # px: the `#` column
BATCH_PASSWORD_CHARS = 64   # characters the pane promises to show
BATCH_COLUMN_PAD = 12       # px of slack past the longest line
# State shared by the mode switch, the pane and the pending regeneration.
BATCH_STATE = {"on": False, "rows": [], "masked": False}
BATCH_TIMER = {"id": None}

# ====== Wordlist loading ======
DICTIONARY_FILES = {
    dicemint_core.WORDLIST_LONG: "dictionary/eff_large_wordlist.txt",
    dicemint_core.WORDLIST_SHORT_1: "dictionary/eff_short_wordlist_1.txt",
    dicemint_core.WORDLIST_SHORT_2: "dictionary/eff_short_wordlist_2_0.txt",
}

# Ordered from largest dictionary to smallest: the default (Long) comes first.
DICTIONARY_LABELS = [
    ("EFF Long Wordlist", dicemint_core.WORDLIST_LONG),
    ("EFF Short Wordlist #1", dicemint_core.WORDLIST_SHORT_1),
    ("EFF Short Wordlist #2", dicemint_core.WORDLIST_SHORT_2),
]
DICT_LABEL_TO_KEY = dict(DICTIONARY_LABELS)
DICT_KEY_TO_LABEL = {key: label for label, key in DICTIONARY_LABELS}
DEFAULT_DICTIONARY = dicemint_core.WORDLIST_LONG

# Tier colours; thresholds come from the core so the bar cannot drift from the tier.
# Saturated shades: the fill must read as a signal, not as dirt.
TIER_COLOURS = {
    dicemint_core.TIER_BEST: "#9c27b0",
    dicemint_core.TIER_STRONG: "#1e88e5",
    dicemint_core.TIER_FAIR: "#43a047",
    dicemint_core.TIER_WEAK: "#f9a825",
    dicemint_core.TIER_FAIL: "#e53935",
}

# Strength scale: 40-160 bits, pale zones plus a saturated fill.
BAR_MIN_BITS = 40.0
BAR_MAX_BITS = 160.0
BAR_HEIGHT = 6
BAR_PAD_Y = 2
BAR_PAD_BOTTOM = 6
BAR_GAP_PX = 1
BAR_PALE_WEIGHT = 0.22
BAR_POLICY_WEIGHT = 0.60
BAR_MIN_FILL_PX = 4
BAR_ZONE_MIN_PX = 2
# Vertical offset of the bar inside the canvas: room for the protruding truth marker.
BAR_TOP = 3
BAR_MARKER_R = 5
BAR_MARKER_H = 5
BAR_MARKER_RING = "#ffffff"
# Zones in ascending order: (upper bound, tier key).
_BAR_BOUNDS = tuple(threshold for threshold, _tier
                    in reversed(dicemint_core.TIER_THRESHOLDS))
_BAR_TIERS = (dicemint_core.TIER_FAIL,) + tuple(
    tier for _threshold, tier in reversed(dicemint_core.TIER_THRESHOLDS)
) + (dicemint_core.TIER_BEST,)
BAR_ZONES = tuple(zip(_BAR_BOUNDS + (BAR_MAX_BITS,), _BAR_TIERS))


def load_wordlist_text(name):
    """Embedded bundle first, dictionary file second; never degrade silently."""
    try:
        import dicemint_words
        texts = dicemint_words.get_wordlist_texts()
        if name in texts:
            return texts[name]
    except Exception:
        pass
    try:
        with open(DICTIONARY_FILES[name], "r", encoding="utf-8") as f:
            return f.read()
    except OSError as exc:
        raise WordlistError(
            "Wordlist not found: %s / dicemint_words.py"
            % DICTIONARY_FILES[name]
        ) from exc


WORDMAPS = {}
WORDLIST_ERROR = None
try:
    for _name in DICTIONARY_FILES:
        WORDMAPS[_name] = validate_wordmap(
            parse_wordlist(load_wordlist_text(_name)),
            dicemint_core.WORDLIST_DICE[_name],
        )
except WordlistError as exc:
    WORDLIST_ERROR = str(exc)

# ====== Key and phrase generation ======
# Pure logic (keys, phrases, entropy) lives in dicemint_core.

def safe_int(val, default=0):
    try:
        return int(val)
    except Exception:
        return default

# Policy transforms are applied by dicemint_core.generate_compliant_phrase().

# ====== UI ======
# className sets WM_CLASS: the launcher and the taskbar find the window by it.
root = tk.Tk(className="dicemint")
root.withdraw()  # the window is shown once, after the final geometry
root.title("Dicemint")
root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
root.resizable(False, False) # resizing is not allowed

# Bar background before the first generation: frame colour, height preserved.
BAND_IDLE_BG = ttk.Style().lookup("TLabelframe", "background") or "#f0f0f0"


# The icon is optional: look next to the script or in the unpacked _MEIPASS
ICON_BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ICON_PATH = os.path.join(ICON_BASE, "icon.ico")
ICON_PNG_PATH = os.path.join(ICON_BASE, "icon256.png")
# Tk reads .ico on Windows only: PNG first, then the .ico fallback.
try:
    if os.path.isfile(ICON_PNG_PATH):
        _ICON_PHOTO = tk.PhotoImage(file=ICON_PNG_PATH)  # GC drops it without a reference
        root.iconphoto(True, _ICON_PHOTO)
    else:
        root.iconbitmap(ICON_PATH)
except tk.TclError:
    pass

# ====== User-facing messages ======
WORDLIST_USER_ERROR = (
    "Dicemint couldn't load its built-in wordlists. "
    "The installation looks incomplete or damaged.\n\n"
    "Reinstall Dicemint and try again."
)
FIT_USER_ERROR = (
    "Couldn't fit a passphrase with these settings. "
    "Raise the length limit or turn off a requirement."
)
SPECIALS_EMPTY_NOTICE = (
    "Special symbol is on, but the symbol field is empty. "
    "Enter at least one symbol or turn the requirement off."
)

if WORDLIST_ERROR:
    print(WORDLIST_ERROR, file=sys.stderr)
    messagebox.showerror("Wordlists unavailable", WORDLIST_USER_ERROR)
    root.destroy()
    sys.exit(1)

body = ttk.Frame(root)
body.pack(fill="both", expand=True)
body.rowconfigure(0, weight=1)
# The left column keeps its 320 px: it may absorb slack, never go below the anchor.
body.columnconfigure(0, minsize=WINDOW_WIDTH, weight=1)

main = ttk.Frame(body, padding=10)
main.grid(row=0, column=0, sticky="nsew")

# The batch pane: a read-only table on the right, hidden until the mode is on.
# The promised width is measured in the font that renders the table, so
# 64 characters stay 64 on every platform.
BATCH_PASSWORD_PX = (BATCH_PASSWORD_CHARS
                     * tkfont.Font(font="TkFixedFont").measure("0"))
batch_pane = ttk.Frame(body, padding=(0, 10, 10, 10))
batch_pane.grid(row=0, column=1, sticky="ns")
batch_pane.rowconfigure(0, weight=1)
batch_pane.columnconfigure(0, weight=1)
batch_scroll = ttk.Scrollbar(batch_pane, orient="vertical")
batch_scroll.grid(row=0, column=1, sticky="ns")
# The strip under the table is reserved; the bar itself appears only
# when the longest line does not fit.
batch_xscroll = ttk.Scrollbar(batch_pane, orient="horizontal")
batch_xscroll.grid(row=1, column=0, sticky="ew")
batch_xscroll.grid_remove()
ttk.Style().configure("Batch.Treeview", font="TkFixedFont")
batch_table = ttk.Treeview(
    batch_pane, columns=("index", "password"), show="headings",
    height=1, selectmode="extended", style="Batch.Treeview",
    yscrollcommand=batch_scroll.set,
    xscrollcommand=batch_xscroll.set)
batch_table.heading("index", text="#")
batch_table.heading("password", text="Passphrase")
batch_table.column("index", width=BATCH_INDEX_WIDTH, anchor="center",
                   stretch=False)
batch_table.column("password", width=BATCH_PASSWORD_PX, anchor="w",
                   stretch=False)
batch_table.grid(row=0, column=0, sticky="nsew")
batch_scroll.configure(command=batch_table.yview)
batch_xscroll.configure(command=batch_table.xview)
batch_pane.grid_remove()

# ====== Block 1: Phrase builder ======
block1 = ttk.LabelFrame(main, text="Phrase builder", padding=8)
block1.pack(fill="x", pady=(0, 8))
block1.columnconfigure(1, weight=1)  # every control shares one width

dict_label = ttk.Label(block1, text="Dictionary", anchor="w")
dict_label.grid(row=0, column=0, sticky="w")
dict_var = tk.StringVar(value=DICT_KEY_TO_LABEL[DEFAULT_DICTIONARY])
dict_spin = ttk.Combobox(
    block1, textvariable=dict_var, state="readonly",
    values=tuple(label for label, _key in DICTIONARY_LABELS))
dict_spin.grid(row=0, column=1, sticky="ew", padx=(6, 0))

length_label = ttk.Label(block1, text="Words", anchor="w")
length_label.grid(row=1, column=0, sticky="w", pady=(6, 0))
num_var = tk.StringVar(value=str(dicemint_core.DEFAULT_WORD_COUNT))
words_row = ttk.Frame(block1)
words_row.grid(row=1, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
words_spin_box = ttk.Frame(words_row)  # width is set at start-up
words_spin_box.pack(side="left")
words_spin_box.pack_propagate(False)
num_spin = ttk.Spinbox(
    words_spin_box, textvariable=num_var, width=NARROW_WIDTH,
    from_=dicemint_core.MIN_WORD_COUNT, to=dicemint_core.MAX_WORD_COUNT,
    increment=1)
num_spin.pack(fill="both", expand=True)
# The strength estimate is printed in the result block title.

sep_label = ttk.Label(block1, text="Separator", anchor="w")
sep_label.grid(row=2, column=0, sticky="w", pady=(6, 0))
sep_var = tk.StringVar(value=" ")
sep_box = ttk.Frame(block1)  # width matches the spinbox at start-up
sep_box.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
sep_entry = ttk.Entry(sep_box, textvariable=sep_var)
sep_entry.pack(fill="both", expand=True)

# ====== Block 2: Password requirements ======
block2 = ttk.LabelFrame(main, text="Password requirements", padding=8)
block2.pack(fill="x", pady=(0, 8))

# Checkboxes
upper_var = tk.BooleanVar(value=False)
digits_var = tk.BooleanVar(value=False)
special_var = tk.BooleanVar(value=False)

upper_cb = ttk.Checkbutton(block2, text="Uppercase letter", variable=upper_var)
upper_cb.grid(row=0, column=0, columnspan=2, sticky="w")
digits_cb = ttk.Checkbutton(block2, text="Digit (l33t)", variable=digits_var)
digits_cb.grid(row=1, column=0, columnspan=2, sticky="w")

block2.columnconfigure(1, weight=1)  # the field stretches to the right edge

# Special symbol
special_cb = ttk.Checkbutton(block2, text="Special symbol",
                             variable=special_var)
special_cb.grid(row=2, column=0, sticky="w")
specials_symbols_var = tk.StringVar(value=DEFAULT_SPECIALS)
specials_entry = ttk.Entry(block2, textvariable=specials_symbols_var)
specials_entry.grid(row=2, column=1, sticky="ew", padx=(6, 0))

# Password length cap
length_var = tk.BooleanVar(value=False)
length_cb = ttk.Checkbutton(block2, text="Length limit",
                            variable=length_var)
length_cb.grid(row=3, column=0, sticky="w", pady=(6, 0))
length_var_str = tk.StringVar(value=str(dicemint_core.DEFAULT_PASSWORD_LENGTH))
length_box = ttk.Frame(block2)  # width is set at start-up
length_box.grid(row=3, column=1, sticky="w", padx=(6, 0), pady=(6, 0))
length_box.pack_propagate(False)
length_spin = ttk.Spinbox(
    length_box, textvariable=length_var_str, width=NARROW_WIDTH,
    from_=dicemint_core.MIN_PASSWORD_LENGTH,
    to=dicemint_core.MAX_PASSWORD_LENGTH, increment=1,
    state="disabled")
length_spin.pack(fill="both", expand=True)

# Enable/disable logic for the special-symbol field
def on_special_check(*_):
    specials_entry.configure(state="normal" if special_var.get() else "disabled")

on_special_check()
special_var.trace_add("write", lambda *a: on_special_check())

# ====== Length-limit mode ======
SUPPRESS = {"on": False}


def set_var(var, value):
    """Set a control value without triggering the recalc traces."""
    if var.get() == str(value):
        return
    SUPPRESS["on"] = True
    var.set(str(value))
    SUPPRESS["on"] = False


def specials_cost():
    """Characters the special-symbol requirement adds to the phrase."""
    return 1 if special_var.get() and specials_symbols_var.get() else 0


def current_limit():
    """Length limit from the spinbox, clamped to the hard cap."""
    value = safe_int(length_var_str.get(),
                     dicemint_core.DEFAULT_PASSWORD_LENGTH)
    return min(max(value, dicemint_core.MIN_PASSWORD_LENGTH),
               dicemint_core.MAX_PASSWORD_LENGTH)


def render_counter(text):
    """Put the counter line into the result frame title."""
    if block3.cget("text") != text:
        block3.configure(text=text)


def counter_font():
    """The font the frame title is drawn with, for width measurement."""
    try:
        return tkfont.Font(font=block3.cget("font"))
    except tk.TclError:
        return tkfont.nametofont("TkDefaultFont")


def fit_counter_title(chars, bits, bonus):
    """Pick the longest counter form that fits the frame title."""
    LAST_TITLE["args"] = (chars, bits, bonus)
    available = block3.winfo_width() - COUNTER_INSET
    if available <= 1:
        # Before the first layout pass the width is unknown: full form,
        # then <Configure> re-fits it.
        render_counter(dicemint_core.format_counter(chars, bits, bonus))
        return
    metric = counter_font()
    for level in range(dicemint_core.COUNTER_LEVELS):
        title = dicemint_core.format_counter(chars, bits, bonus, level)
        if metric.measure(title) <= available:
            break
    render_counter(title)


LAST_TITLE = {"args": (0, 0.0, 0.0)}
LAST_BITS = {"value": (0.0, 0.0)}


def mix_colour(colour, weight):
    """Blend `colour` into the frame background: 0 = bg, 1 = colour."""
    fg = tier_bar.winfo_rgb(colour)
    bg = tier_bar.winfo_rgb(BAND_IDLE_BG)
    return "#%02x%02x%02x" % tuple(
        int((f * weight + b * (1 - weight)) // 256)
        for f, b in zip(fg, bg))


def draw_tier_bar(bits, bonus=0.0):
    """Paint pale zones, word fill, policy tail, seam and zone gaps."""
    LAST_BITS["value"] = (bits, bonus)
    width = tier_bar.winfo_width()
    if width <= 1:
        return
    span = BAR_MAX_BITS - BAR_MIN_BITS

    def x_at(value):
        value = min(max(value, BAR_MIN_BITS), BAR_MAX_BITS)
        return int(round((value - BAR_MIN_BITS) / span * width))

    def paint(start_x, end_x, weight):
        lower = BAR_MIN_BITS
        for upper, tier in BAR_ZONES:
            left = max(start_x, x_at(lower))
            right = min(x_at(upper), end_x)
            if right > left:
                tier_bar.create_rectangle(
                    left, BAR_TOP, right, BAR_TOP + BAR_HEIGHT,
                    fill=mix_colour(TIER_COLOURS[tier], weight),
                    outline="")
            if end_x <= x_at(upper):
                break
            lower = upper

    if bits > 0:
        word_tip = max(x_at(bits), BAR_MIN_FILL_PX)
        tip = max(x_at(min(bits + bonus, BAR_MAX_BITS)), word_tip)
        # A value exactly on a boundary gets 2 px of the next zone.
        if tip in [x_at(boundary) for boundary in _BAR_BOUNDS]:
            tip += BAR_ZONE_MIN_PX
    else:
        word_tip = tip = 0

    tier_bar.delete("all")
    lower = BAR_MIN_BITS
    for upper, tier in BAR_ZONES:
        tier_bar.create_rectangle(
            x_at(lower), BAR_TOP, x_at(upper), BAR_TOP + BAR_HEIGHT,
            fill=mix_colour(TIER_COLOURS[tier], BAR_PALE_WEIGHT),
            outline="")
        lower = upper
    if word_tip:
        paint(0, word_tip, 1.0)
    if bonus > 0 and tip > word_tip:
        paint(word_tip, tip, BAR_POLICY_WEIGHT)
    for boundary in _BAR_BOUNDS:
        left = x_at(boundary)
        if left >= tip:
            tier_bar.create_rectangle(
                left, BAR_TOP, left + BAR_GAP_PX,
                BAR_TOP + BAR_HEIGHT, fill=BAND_IDLE_BG,
                outline="")
    if word_tip and width >= 2 * BAR_MARKER_R:
        # Truth marker: position and tier come from the phrase bits alone.
        # The policy bonus runs right as a pale tail and never moves the marker.
        centre = min(max(word_tip, BAR_MARKER_R),
                     width - BAR_MARKER_R)
        mid = BAR_TOP + BAR_HEIGHT // 2
        for half_w, half_h, colour in (
            (BAR_MARKER_R, BAR_MARKER_H, BAR_MARKER_RING),
            (BAR_MARKER_R - 2, BAR_MARKER_H - 1,
             TIER_COLOURS[dicemint_core.strength_tier(bits)]),
        ):
            tier_bar.create_polygon(
                centre - half_w, mid,
                centre, mid - half_h,
                centre + half_w, mid,
                centre, mid + half_h,
                fill=colour, outline="")


def render_header(chars=0, bits=0.0, bonus=0.0):
    """Write the counter into the frame title and repaint the bar."""
    fit_counter_title(chars, bits, bonus)
    draw_tier_bar(bits, bonus)


def limit_notice_text(shortest, has_special):
    """Explain a limit that cannot fit the current settings."""
    if not shortest:
        return ("These settings can't fit within the limit. "
                "Choose a shorter wordlist or turn off a requirement.")
    suffix = " (special symbol included)" if has_special else ""
    return ("The limit is too low for this setup. "
            "Use at least %d characters%s." % (shortest, suffix))


def report_generation_error(exc):
    """Send the technical detail to stderr and show an actionable dialog."""
    print(exc, file=sys.stderr)
    if isinstance(exc, LimitFitError):
        messagebox.showerror("Generation error", FIT_USER_ERROR)
    else:
        messagebox.showerror("Wordlists unavailable", WORDLIST_USER_ERROR)


def specials_field_empty():
    """True when the symbol requirement is on but the field holds no symbols."""
    return bool(special_var.get()) and not specials_symbols_var.get()


def show_specials_empty_notice():
    """Point out the empty symbol field; generation stays blocked."""
    if BATCH_STATE["on"]:
        BATCH_STATE["rows"] = []
        _render_batch_pane([])
    show_notice(SPECIALS_EMPTY_NOTICE)


def render_limited():
    """Optimise the word count for the chosen dictionary, then generate."""
    sep = sep_var.get()
    limit = current_limit()
    dictionary = current_dictionary()
    selected = {dictionary: WORDMAPS[dictionary]}
    config = dicemint_core.best_configuration(
        selected, limit, sep, specials_cost())
    if config is None:
        render_header(0)
        shortest = dicemint_core.min_feasible_length(
            selected, sep, specials_cost())
        show_notice(limit_notice_text(shortest, specials_cost()))
        return
    set_var(num_var, config["num_words"])
    try:
        phrase = dicemint_core.build_limited_phrase(
            WORDMAPS[dictionary], config, sep,
            use_upper=upper_var.get(),
            use_digits=digits_var.get(),
            use_specials=special_var.get(),
            specials_symbols=specials_symbols_var.get())
    except WordlistError as exc:
        report_generation_error(exc)
        return
    show_result(phrase, config["bits"])


def render_current(*_):
    """Rebuild the phrase, the notice or the batch for the current mode."""
    if SUPPRESS["on"]:
        return
    if specials_field_empty():
        show_specials_empty_notice()
        return
    if batch_lines_var.get():
        schedule_batch()
        return
    if length_var.get():
        render_limited()
    else:
        render_manual()


def on_length_toggle(*_):
    """Lock only the word count; the dictionary stays the user's."""
    if SUPPRESS["on"]:
        return
    if length_var.get():
        length_spin.configure(state="normal")
        num_spin.configure(state="disabled")
        render_current()
        return
    length_spin.configure(state="disabled")
    num_spin.configure(state="normal")
    if batch_lines_var.get():
        schedule_batch()
        return
    clear_result()


def on_dictionary_change(*_):
    """A dictionary switch is a parameter change: rebuild the phrase."""
    if SUPPRESS["on"]:
        return
    render_current()


# ====== Block 2b: Batch generation ======
BATCH_LINES_DEFAULT = 10
BATCH_LINES_MIN = 1
BATCH_LINES_MAX = 999

block_batch = ttk.LabelFrame(main, text="Batch generation", padding=8)
block_batch.pack(fill="x", pady=(0, 8))
block_batch.columnconfigure(1, weight=1)

batch_lines_var = tk.BooleanVar(value=False)
batch_cb = ttk.Checkbutton(block_batch, text="Lines",
                           variable=batch_lines_var)
batch_cb.grid(row=0, column=0, sticky="w")

batch_count_var = tk.StringVar(value=str(BATCH_LINES_DEFAULT))
batch_box = ttk.Frame(block_batch)  # width is set at start-up
batch_box.grid(row=0, column=1, sticky="w", padx=(6, 0))
batch_box.pack_propagate(False)
batch_spin = ttk.Spinbox(
    batch_box, textvariable=batch_count_var, width=NARROW_WIDTH,
    from_=BATCH_LINES_MIN, to=BATCH_LINES_MAX, increment=1,
    state="disabled")
batch_spin.pack(fill="both", expand=True)


def on_batch_lines_toggle(*_):
    """Enable the count field and switch the whole mode on or off."""
    wanted = batch_lines_var.get()
    batch_spin.configure(state="normal" if wanted else "disabled")
    if wanted == BATCH_STATE["on"]:
        return
    if wanted:
        enter_batch_mode()
    else:
        exit_batch_mode()


def on_batch_count_change(*_):
    """A new line count regenerates the list while the mode is on."""
    if BATCH_STATE["on"]:
        schedule_batch()


on_batch_lines_toggle()
batch_lines_var.trace_add("write", lambda *a: on_batch_lines_toggle())
batch_count_var.trace_add("write", lambda *a: on_batch_count_change())

# ====== Dice button ======
def generate_action():
    """Dice roll: rebuild the phrase, or the whole list in batch mode."""
    if batch_lines_var.get():
        generate_batch()
        return
    render_current()

def render_manual():
    """Generate a phrase from the parameters the user selected."""
    num = min(max(safe_int(num_var.get(),
                           dicemint_core.DEFAULT_WORD_COUNT),
                  dicemint_core.MIN_WORD_COUNT),
              dicemint_core.MAX_WORD_COUNT)
    set_var(num_var, num)
    dictionary = current_dictionary()
    try:
        phrase = generate_compliant_phrase(
            num, sep_var.get(), WORDMAPS[dictionary],
            use_upper=upper_var.get(),
            use_digits=digits_var.get(),
            use_specials=special_var.get(),
            specials_symbols=specials_symbols_var.get(),
            dice_count=dicemint_core.WORDLIST_DICE[dictionary],
        )
    except WordlistError as exc:
        report_generation_error(exc)
        return
    show_result(phrase, dicemint_core.entropy_bits(
        num, len(WORDMAPS[dictionary])))

gen_btn = ttk.Button(main, text="Roll the dice", command=generate_action)
gen_btn.pack(fill="x", pady=(0,8))

# ====== Block 3: Result ======
# The frame title carries the counter: `N chars · ~M bits · +K bits`.
block3 = ttk.LabelFrame(main, text="", padding=4)
block3.pack(fill="x", pady=(0, 8))
# Re-fit the counter whenever the frame width changes.
block3.bind("<Configure>",
            lambda _event: fit_counter_title(*LAST_TITLE["args"]))

# Strength bar: pale zones, saturated fill and boundary gaps.
tier_bar = tk.Canvas(block3, height=BAR_HEIGHT + 2 * BAR_TOP, bd=0,
                     highlightthickness=0, bg=BAND_IDLE_BG)
tier_bar.pack(fill="x", pady=(BAR_PAD_Y, BAR_PAD_BOTTOM))
tier_bar.bind("<Configure>",
              lambda _event: draw_tier_bar(*LAST_BITS["value"]))

result_text = tk.Text(block3, height=5, width=1, wrap="word")
result_text.pack(fill="x", expand=True)
RESULT_STATE = {"kind": "empty"}
# The phrase is kept apart from what the field shows: the field may
# carry the mask while the secret stays copyable.
RESULT_PHRASE = {"text": ""}
RESULT_MASKED = {"on": False}
MASK_CHAR = "*"


def _render_result_text(text):
    """Replace the field contents without touching the widget state."""
    result_text.configure(state="normal")
    result_text.delete("1.0", "end")
    result_text.insert("1.0", text)
    result_text.configure(state="disabled")
    sync_copy_button()


def mask_result():
    """Hide the phrase behind one asterisk per character."""
    if not RESULT_PHRASE["text"] or RESULT_MASKED["on"]:
        return
    RESULT_MASKED["on"] = True
    _render_result_text(MASK_CHAR * len(RESULT_PHRASE["text"]))


def reveal_result(_event=None):
    """Bring the phrase back into view after a click on the field."""
    if not RESULT_MASKED["on"]:
        return
    RESULT_MASKED["on"] = False
    _render_result_text(RESULT_PHRASE["text"])


result_text.bind("<Button-1>", reveal_result)


def mask_batch():
    """Hide every password cell behind asterisks, row by row."""
    if not BATCH_STATE["rows"] or BATCH_STATE["masked"]:
        return
    BATCH_STATE["masked"] = True
    _render_batch_pane(BATCH_STATE["rows"])


def reveal_batch(_event=None):
    """Bring the passwords back into view after a click on the table."""
    if not BATCH_STATE["masked"]:
        return
    BATCH_STATE["masked"] = False
    _render_batch_pane(BATCH_STATE["rows"])


batch_table.bind("<Button-1>", reveal_batch)


def current_dictionary():
    return DICT_LABEL_TO_KEY.get(dict_var.get(), dicemint_core.WORDLIST_LONG)


def show_result(text, bits):
    """Show a phrase and its exact strength."""
    RESULT_PHRASE["text"] = text
    RESULT_MASKED["on"] = False
    _render_result_text(text)
    RESULT_STATE["kind"] = "result"
    bonus = dicemint_core.policy_entropy_bonus(
        text,
        use_upper=upper_var.get(),
        use_digits=digits_var.get(),
        use_specials=special_var.get(),
        specials_symbols=specials_symbols_var.get(),
        separator=sep_var.get())
    render_header(len(text), bits, bonus)
    copy_btn.state(["!disabled"])


def show_notice(text):
    """Explain why no phrase fits; copying stays locked."""
    RESULT_PHRASE["text"] = ""
    RESULT_MASKED["on"] = False
    _render_result_text(text)
    RESULT_STATE["kind"] = "notice"
    render_header(0)
    copy_btn.state(["disabled"])


def clear_result():
    """Empty the field: nothing generated yet, copying stays locked."""
    RESULT_PHRASE["text"] = ""
    RESULT_MASKED["on"] = False
    _render_result_text("")
    RESULT_STATE["kind"] = "empty"
    render_header(0)
    copy_btn.state(["disabled"])

# ====== Batch mode ======
BATCH_DELAY_MS = 200                    # waits for the last change
BATCH_NOTE = "The strength bar shows the weakest passphrase in this batch"
# Filled once the layout is measured: (width, height) per mode.
# The position belongs to the user: it is read from the window on resize.
GEOMETRY = {"normal": None, "batch": None}


def _apply_geometry(values):
    """Resize the window in place; the user's position survives a toggle."""
    width, height = values
    root.update_idletasks()
    x = root.winfo_x()
    y = root.winfo_y()
    x = max(0, min(x, root.winfo_screenwidth() - width))
    root.geometry("%dx%d+%d+%d" % (width, height, x, y))


def _password_column_width(rows):
    """The promised width, or the longest line in the mono font."""
    longest = max((len(phrase) for phrase in rows), default=0)
    char_width = tkfont.Font(font="TkFixedFont").measure("0")
    return max(BATCH_PASSWORD_PX,
               longest * char_width + BATCH_COLUMN_PAD)


def _render_batch_pane(rows):
    """Fill the table with number and password, masked or plain."""
    batch_table.delete(*batch_table.get_children())
    for position, phrase in enumerate(rows):
        shown = (MASK_CHAR * len(phrase) if BATCH_STATE["masked"]
                 else phrase)
        batch_table.insert("", "end", values=(position + 1, shown))
    width = _password_column_width(rows)
    batch_table.column("password", width=width, anchor="w",
                       stretch=False)
    if width > BATCH_PASSWORD_PX:
        batch_xscroll.grid()
    else:
        batch_xscroll.grid_remove()
    batch_table.yview_moveto(0.0)
    batch_table.xview_moveto(0.0)
    sync_copy_button()


def _batch_bonus(phrase):
    """Policy entropy the issued line carries, as in the single view."""
    return dicemint_core.policy_entropy_bonus(
        phrase,
        use_upper=upper_var.get(),
        use_digits=digits_var.get(),
        use_specials=special_var.get(),
        specials_symbols=specials_symbols_var.get(),
        separator=sep_var.get())


def batch_line_count():
    """Line count from the spinbox, clamped to the allowed range."""
    value = safe_int(batch_count_var.get(), BATCH_LINES_DEFAULT)
    return min(max(value, BATCH_LINES_MIN), BATCH_LINES_MAX)


def _batch_entries(count):
    """Generate `count` phrases with the current parameters."""
    dictionary = current_dictionary()
    sep = sep_var.get()
    entries = []
    if length_var.get():
        config = dicemint_core.best_configuration(
            {dictionary: WORDMAPS[dictionary]}, current_limit(), sep,
            specials_cost())
        if config is None:
            return None
        set_var(num_var, config["num_words"])
        for _index in range(count):
            entries.append((
                dicemint_core.build_limited_phrase(
                    WORDMAPS[dictionary], config, sep,
                    use_upper=upper_var.get(),
                    use_digits=digits_var.get(),
                    use_specials=special_var.get(),
                    specials_symbols=specials_symbols_var.get()),
                config["bits"]))
        return entries
    num = min(max(safe_int(num_var.get(), dicemint_core.DEFAULT_WORD_COUNT),
                  dicemint_core.MIN_WORD_COUNT),
              dicemint_core.MAX_WORD_COUNT)
    set_var(num_var, num)
    bits = dicemint_core.entropy_bits(num, len(WORDMAPS[dictionary]))
    for _index in range(count):
        entries.append((
            generate_compliant_phrase(
                num, sep, WORDMAPS[dictionary],
                use_upper=upper_var.get(),
                use_digits=digits_var.get(),
                use_specials=special_var.get(),
                specials_symbols=specials_symbols_var.get(),
                dice_count=dicemint_core.WORDLIST_DICE[dictionary]),
            bits))
    return entries


def generate_batch():
    """Build the whole list from the current parameters; never copies."""
    if BATCH_TIMER["id"] is not None:
        root.after_cancel(BATCH_TIMER["id"])
        BATCH_TIMER["id"] = None
    if specials_field_empty():
        show_specials_empty_notice()
        return
    try:
        entries = _batch_entries(batch_line_count())
    except WordlistError as exc:
        report_generation_error(exc)
        return
    if entries is None:
        BATCH_STATE["rows"] = []
        _render_batch_pane([])
        dictionary = current_dictionary()
        shortest = dicemint_core.min_feasible_length(
            {dictionary: WORDMAPS[dictionary]}, sep_var.get(),
            specials_cost())
        show_notice(limit_notice_text(shortest, specials_cost()))
        return
    BATCH_STATE["rows"] = [phrase for phrase, _bits in entries]
    BATCH_STATE["masked"] = False
    _render_batch_pane(BATCH_STATE["rows"])
    # The counter describes the weakest line: the batch floor.
    weakest_phrase, weakest_bits = min(
        entries, key=lambda item: item[1] + _batch_bonus(item[0]))
    RESULT_PHRASE["text"] = ""
    RESULT_MASKED["on"] = False
    _render_result_text(BATCH_NOTE)
    RESULT_STATE["kind"] = "batch"
    render_header(len(weakest_phrase), weakest_bits,
                  _batch_bonus(weakest_phrase))
    copy_btn.state(["!disabled"])


def schedule_batch():
    """Regenerate the list after the last parameter change."""
    if BATCH_TIMER["id"] is not None:
        root.after_cancel(BATCH_TIMER["id"])
    BATCH_TIMER["id"] = root.after(BATCH_DELAY_MS, generate_batch)


def enter_batch_mode():
    """Widen the window, show the pane and fill it."""
    BATCH_STATE["on"] = True
    batch_pane.grid()
    _apply_geometry(GEOMETRY["batch"])
    generate_batch()


def exit_batch_mode():
    """Collapse the window and return to a single phrase."""
    BATCH_STATE["on"] = False
    BATCH_STATE["rows"] = []
    BATCH_STATE["masked"] = False
    _render_batch_pane([])
    batch_pane.grid_remove()
    _apply_geometry(GEOMETRY["normal"])
    clear_result()
    render_current()

def _copy_rows(positions):
    """Copy the given row numbers to the clipboard and hide the list."""
    rows = BATCH_STATE["rows"]
    picked = [position for position in positions
              if 1 <= position <= len(rows)]
    if not picked:
        return
    root.clipboard_clear()
    root.clipboard_append(
        "\n".join(rows[position - 1] for position in picked))
    root.update()
    flash_copied()
    mask_batch()


def _selected_positions():
    """Row numbers selected in the table, in display order."""
    picked = []
    for item in batch_table.selection():
        values = batch_table.item(item, "values")
        if values:
            picked.append(int(values[0]))
    return sorted(picked)


def copy_selection():
    """Copy the selected rows, or the whole list when none are picked."""
    picked = _selected_positions()
    if picked:
        _copy_rows(picked)
    else:
        copy_action()


def copy_row_at_event(event):
    """Copy the password of the row under the pointer, then hide."""
    item = batch_table.identify_row(event.y)
    if not item:
        return None
    values = batch_table.item(item, "values")
    if not values:
        return None
    _copy_rows([int(values[0])])
    return "break"


batch_table.bind("<Double-1>", copy_row_at_event)

TABLE_MENU = {"open": None}


def _row_item(position):
    """The table item that shows the given row number."""
    for item in batch_table.get_children():
        values = batch_table.item(item, "values")
        if values and int(values[0]) == position:
            return item
    return None


def on_table_menu(event):
    """Right click: reveal the hidden rows and offer the copy entries."""
    item = batch_table.identify_row(event.y)
    position = None
    if item:
        values = batch_table.item(item, "values")
        if values:
            position = int(values[0])
    if BATCH_STATE["masked"]:
        reveal_batch()
        item = _row_item(position) if position else None
    if item and item not in batch_table.selection():
        batch_table.selection_set(item)
    picked = tuple(_selected_positions())
    if TABLE_MENU["open"] is not None:
        TABLE_MENU["open"].destroy()
    menu = tk.Menu(batch_table, tearoff=0)
    TABLE_MENU["open"] = menu
    menu.add_command(
        label="Copy Selected", command=lambda: _copy_rows(picked),
        state="normal" if picked else "disabled")
    menu.add_command(
        label="Copy All",
        command=lambda: _copy_rows(range(1, len(BATCH_STATE["rows"]) + 1)),
        state="normal" if BATCH_STATE["rows"] else "disabled")
    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()
    return "break"


batch_table.bind("<Button-3>", on_table_menu)


def _inside_pane(widget):
    """True when the widget belongs to the batch pane."""
    while widget is not None:
        if widget is batch_pane:
            return True
        widget = getattr(widget, "master", None)
    return False


def drop_table_selection(*_event):
    """Drop the row selection once pointer or focus leaves the pane."""
    picked = batch_table.selection()
    if picked:
        batch_table.selection_remove(*picked)


def on_window_click(event):
    """A click outside the pane drops the row selection."""
    if not _inside_pane(event.widget):
        drop_table_selection()


def on_window_focus(event):
    """Focus moving into another control drops the row selection."""
    if not _inside_pane(event.widget):
        drop_table_selection()


root.bind("<Button-1>", on_window_click, add="+")
root.bind("<FocusIn>", on_window_focus, add="+")

# ====== Copy button ======
def _view_hidden():
    """True when the secret on screen is under asterisks."""
    if BATCH_STATE["on"]:
        return BATCH_STATE["masked"]
    return RESULT_MASKED["on"]


def reveal_action():
    """Show the hidden secret: the table in batch mode, the phrase otherwise."""
    if RESULT_STATE["kind"] == "batch":
        reveal_batch()
    else:
        reveal_result()


def on_copy_button():
    """The cyclic button: copy and hide when shown, reveal when hidden."""
    if _view_hidden():
        reveal_action()
    else:
        copy_action()


def copy_action():
    """Copy the phrase or the whole list and confirm on the button."""
    if RESULT_STATE["kind"] == "batch":
        if not BATCH_STATE["rows"]:
            return
        txt = "\n".join(BATCH_STATE["rows"])
    elif RESULT_STATE["kind"] == "result":
        txt = RESULT_PHRASE["text"]
        if not txt:
            return
    else:
        return
    root.clipboard_clear()
    root.clipboard_append(txt)
    root.update()
    flash_copied()
    if RESULT_STATE["kind"] == "batch":
        mask_batch()
    else:
        mask_result()

copy_btn = ttk.Button(main, text="Copy & Hide", command=on_copy_button)
copy_btn.pack(fill="x", pady=(0,0))

COPY_RESTORE = {"id": None}


def sync_copy_button():
    """Caption follows the view unless the 'Copied' flash owns it."""
    if COPY_RESTORE["id"] is not None:
        return
    copy_btn.configure(text="Reveal" if _view_hidden() else "Copy & Hide")


def restore_copy_label():
    """Return the button to its state caption and state."""
    COPY_RESTORE["id"] = None
    sync_copy_button()
    copy_btn.state(["!disabled"]
                   if RESULT_STATE["kind"] in ("result", "batch")
                   else ["disabled"])


def flash_copied():
    """Show 'Copied' on the button for one second."""
    if COPY_RESTORE["id"] is not None:
        root.after_cancel(COPY_RESTORE["id"])
    copy_btn.configure(text="Copied")
    COPY_RESTORE["id"] = root.after(1000, restore_copy_label)


def on_return(_event):
    """Enter acts like the dice button."""
    generate_action()
    return "break"


def on_ctrl_c(_event):
    """Ctrl+C copies the list; input fields keep their own copy."""
    focus = root.focus_get()
    if focus is batch_table:
        copy_selection()
        return "break"
    if isinstance(focus, (ttk.Entry, ttk.Spinbox)):
        return None
    if focus is result_text and RESULT_STATE["kind"] != "batch":
        return None
    copy_action()
    return "break"


# The copy keystroke is matched by key symbol, so it must cover layouts
# that do not produce the Latin `c` (Cyrillic_es is the `c` position).
COPY_KEY_SYMBOLS = ("c", "cyrillic_es")


def is_copy_event(event):
    """True for Ctrl+C in a Latin or a Cyrillic keyboard layout."""
    if str(event.keysym).lower() in COPY_KEY_SYMBOLS:
        return True
    return getattr(event, "char", "") == "\x03"


def on_ctrl_key(event):
    """Route any layout's copy keystroke; let every other Ctrl key through."""
    if is_copy_event(event):
        return on_ctrl_c(event)
    return None


def align_control_columns():
    """Give every control block one column so the left edges line up."""
    block1.update_idletasks()
    block2.update_idletasks()
    block_batch.update_idletasks()
    # Widest caption wins; the checkbutton indicator is included, so
    # the control edges line up across all blocks.
    left = max(widget.winfo_reqwidth()
               for widget in (dict_label, length_label, sep_label,
                              special_cb, length_cb, batch_cb)) + LABEL_GAP
    block1.columnconfigure(0, minsize=left)
    block2.columnconfigure(0, minsize=left)
    block_batch.columnconfigure(0, minsize=left)


def match_control_widths():
    """One pixel width for the narrow controls, 25 % above natural."""
    num_spin.update_idletasks()
    sep_entry.update_idletasks()
    target = int(round(num_spin.winfo_reqwidth() * 1.25))
    for box, widget in ((words_spin_box, num_spin),
                        (length_box, length_spin),
                        (sep_box, sep_entry),
                        (batch_box, batch_spin)):
        box.pack_propagate(False)
        box.configure(width=target, height=widget.winfo_reqheight())


def _on_close():
    if BATCH_TIMER["id"] is not None:
        root.after_cancel(BATCH_TIMER["id"])
    root.destroy()

# Initial result state: empty field, the word count is the user's.
clear_result()
dict_var.trace_add("write", lambda *a: on_dictionary_change())
length_var.trace_add("write", lambda *a: on_length_toggle())
for _var in (num_var, sep_var, upper_var, digits_var, special_var,
             specials_symbols_var, length_var_str):
    _var.trace_add("write", lambda *a: render_current())

root.bind("<Return>", on_return)
root.bind("<Control-KeyPress>", on_ctrl_key)
root.protocol("WM_DELETE_WINDOW", _on_close)

# Alignment: one control column and an equal separator width.
align_control_columns()
match_control_widths()

# Centring: the width is fixed, the height comes from the layout.
root.update_idletasks()
# The pane asks for its own width: columns, borders, padding and scrollbar.
batch_pane.grid()
root.update_idletasks()
PANE_WIDTH = batch_pane.winfo_reqwidth()
batch_pane.grid_remove()
# Freeze it: the table must scroll inside, never widen the pane.
batch_pane.grid_propagate(False)
batch_pane.configure(width=PANE_WIDTH)
# Keep the horizontal scrollbar strip reserved: no vertical jump.
batch_pane.rowconfigure(1, minsize=batch_xscroll.winfo_reqheight())
root.update_idletasks()
WINDOW_HEIGHT = root.winfo_reqheight()
pos_x = (root.winfo_screenwidth() - WINDOW_WIDTH) // 2
pos_y = (root.winfo_screenheight() - WINDOW_HEIGHT) // 2
BATCH_WIDTH = WINDOW_WIDTH + PANE_WIDTH
GEOMETRY["normal"] = (WINDOW_WIDTH, WINDOW_HEIGHT)
GEOMETRY["batch"] = (BATCH_WIDTH, WINDOW_HEIGHT)
root.geometry("%dx%d+%d+%d" % (WINDOW_WIDTH, WINDOW_HEIGHT, pos_x, pos_y))

def main():
    """Show the window and run the Tk event loop (console-script target)."""
    # The first show: size and position are final, so there is no redraw.
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()

"""One loose key. n = 0 brass, round, 1 nickel, square, 2 brass with a blue sleeve. Lies flat, the blade towards -Y."""
import hl
from desk_common import move, prop, rest
from key_ring import key_form
META = {"id": "key", "size": [0.025, 0.056, 0.0022], "room": "f1_entry"}

def build(ctx, seed=0, n=0):
    root = ctx.root("key"); o = key_form(ctx, n % 3, ["m_brass", "m_nickel", "m_brass"][n % 3], seed); move(o, (0, 0.022, 0)); rest(o); o.parent = root; ctx.col(root, (0.0235, 0.0230, 0.0024), (0, 0.0150, 0.0012)); ctx.col(root, (0.0085, 0.0320, 0.0022), (0, -0.0110, 0.0011)); return prop(ctx, root, 0.0095, "metal", "key")

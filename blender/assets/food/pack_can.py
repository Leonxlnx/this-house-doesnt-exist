"""Food cans with paper labels: tomato28, blackbeans, northern, corn, soup_tomato, soup_chicken, tuna, paste. Printed art, forms and sizes: packaged_specs_common.py."""
from packaged_common import pack
META = {"id": "pack_can", "size": [0.076, 0.076, 0.113], "room": "f1_kitchen"}

def build(ctx, kind="blackbeans", seed=0, opened=None, level=None): return pack(ctx, kind, seed, opened=opened, level=level)

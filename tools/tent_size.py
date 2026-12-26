"""The measures of the tent, as in src/world/tent.gd, shaders/yard/tent.gdshaderinc and tools/yard_light.py. x to the right, y up, z towards the player."""
import numpy as np
LEFT, RIGHT, FRONT, BACK, EAVES, RIDGE = -6.8, 11., 1.6, 11.5, 5.95, 7.7
DROP, TONGUE = .27, .46       # the valance: how far it hangs down, and how wide one of its tongues is
POLES = [LEFT + .07, RIGHT - .1]
RAFTERS = [LEFT + 1.78 * i for i in range(1, 10)]
def hem(x): q = (np.asarray(x) / TONGUE) % 1. - .5; return DROP - .10 + .10 * np.sqrt(np.maximum(1 - 4 * q * q, 0))

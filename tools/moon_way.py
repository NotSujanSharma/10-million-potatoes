"""Where the rover drives on the Moon, for tools/moon.py: read from what tools/moon_ground.py wrote for the game."""
import os, re
_t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "world", "moon_way.gd")).read()
WAY = [(float(a), -float(b)) for a, b in re.findall(r"Vector4\((-?[\d.]+), (-?[\d.]+),", _t)]

"""Where the Tray Kid's clothes are cut, on the standing figure: planes, a point on each and which way it looks. Metres."""
import numpy as np
from timmy_act import unit
FLIP = np.array([-1., 1, 1]); SH = np.array([.149, -.014, 1.096]); ARM = unit([.130, -.001, -.145])
NECK, NECKN = np.array([0, -.080, 1.158]), unit([0, -.530, .848])
SLEEVE, HEM, WAIST, KNEE = .128, .745, .800, .432      # how long the sleeves are, where the shirt ends, the shorts begin and end
BIB, BIBTOP, SKIRT, SIDE = .098, 1.030, .500, .136     # the apron: half its bib, how high, how low, half its width
SOCK = .182                                           # how high the socks
def along(c): q = np.where(c[:, :1] < 0, c * FLIP, c); return (q - SH) @ ARM
def shirt(c): x = np.abs(c[:, 0]); a = along(c); return ((x < .162) | ((a > 0) | (c[:, 2] > 1.0)) & (a < SLEEVE) & (c[:, 2] > .85)) & ((c - NECK) @ NECKN < 0) & (c[:, 2] > HEM)
def shorts(c): return (c[:, 2] < WAIST) & (c[:, 2] > KNEE) & (np.abs(c[:, 0]) < .27) & ~((np.abs(c[:, 0]) > .17) & (c[:, 2] > .72))
def covered(c):      # skin that is under cloth and never seen: a little less than the clothes themselves
    x = np.abs(c[:, 0]); a = along(c); top = ((x < .160) | ((a > 0) | (c[:, 2] > 1.0)) & (a < SLEEVE - .022) & (c[:, 2] > .85)) & ((c - NECK) @ NECKN < -.050) & (c[:, 2] > .70); return top | (c[:, 2] < .78) & (c[:, 2] > KNEE + .030) & (x < .27)

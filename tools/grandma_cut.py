"""Where Grandma's clothes are cut, on the standing figure: planes, a point on each and which way it looks. Metres."""
import numpy as np
from timmy_act import unit
FLIP = np.array([-1., 1, 1])
SH = np.array([.153, -.056, 1.21]); ELBOW = np.array([.307, -.070, 1.057]); WRIST = np.array([.416, -.211, .949]); NECK, NECKN = np.array([0, -.085, 1.290]), unit([0, -.45, .89])
def along(c):       # how far down the arm, 1 at the elbow, 2 at the wrist
    q = np.where(c[:, :1] < 0, c * FLIP, c); u = ELBOW - SH; a = (q - SH) @ u / (u @ u); w = WRIST - ELBOW; b = (q - ELBOW) @ w / (w @ w); return np.where(a < 1, a, 1 + np.clip(b, 0, 9))
CUFF = ELBOW + (WRIST - ELBOW) * .42; CUFFN = unit(WRIST - ELBOW); HEM = .765; SKIRT_HEM = .175
EDGE, EDGEN = np.array([.056, 0, 1.18]), unit([1., 0, .085])        # how far the cardigan stands open: a plane on either side
COLLAR = NECK - NECKN * .006; LACE = NECK - NECKN * .024; APRON, BIB = (.165, .275), (.085, 1.105, .055)       # half its width and where it ends; the bib: half its width, its top, the inner edge of the straps
def arm(c): q = np.where(c[:, :1] < 0, c * FLIP, c); return (q[:, 0] > .165) & (along(c) > .02)

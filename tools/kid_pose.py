"""Where the Tray Kid's tray and the thing in his hand are at any moment of tools/kid_act.py. Numbers only: used by the puppet, the photographer and what the game reads."""
import math, numpy as np
import kid_act as act
from timmy_act import unit
def Rot(ax, a): c, s = math.cos(a), math.sin(a); return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax], float)
TURNED = unit([.42, -.90, 0])                         # the way his fingers point under the tray
def stance(d):       # the space his hands live in: between his feet, turned the way his hips are
    m = np.eye(4); m[:3, :3] = Rot("Z", d["yaw"]); m[:3, 3] = [d["x"], d["y"], act.UP]; return m
def tray(d):         # the middle of its floor, and which way is up
    m = stance(d); n = m[:3, :3] @ unit([math.sin(d["tilt"][0]), -math.sin(d["tilt"][1]), 1.]); a = Rot("Z", d["yaw"]) @ TURNED; a = unit(a - n * (a @ n)); o = np.eye(4); o[:3, :3] = np.stack([np.cross(n, -a) * -1, -a, n], 1) @ Rot("Z", d["spin"]); o[:3, 3] = m[:3, :3] @ d["tray"] + m[:3, 3]; return o
def held(d):         # what is in his right hand: its middle, upright, turned with his hand
    m = stance(d); f = m[:3, :3] @ unit(d["fin"]); o = np.eye(4); o[:3, :3] = Rot("Z", math.atan2(f[0], -f[1])); o[:3, 3] = m[:3, :3] @ d["hand"] + m[:3, 3]; return o
def fry(d):          # between thumb and finger, sticking out the way they point
    m = stance(d); f = unit(d["fin"]); t = np.asarray(d["thumb"], float); t = unit(t - f * (t @ f)); o = np.eye(4); o[:3, :3] = m[:3, :3] @ np.stack([np.cross(t, f), t, f], 1); o[:3, 3] = m[:3, :3] @ (d["hand"] + f * .030) + m[:3, 3]; return o

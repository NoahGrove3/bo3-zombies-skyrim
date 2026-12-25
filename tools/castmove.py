"""the casting animations, second go (Noah, Dec 25, 09:48: "For the casting animations these need a lot of work so they're smooth and the hands movement make sense with the cast"; "Make the spell casting like a
AAA game highly polished and satisfying"). Every cast its own gesture, keyed by hand and then given weight: each value runs through a damped spring (Spring), the chest leading, the hand after it, the
wrist after that and the fingers last, little finger to first - so nothing starts or stops dead, a blow overshoots and settles, and a hand at rest still breathes.

  Battle-mage   fire    the fire gathered back by the shoulder, then shoved out from the heel of the hand; the wrist falls loose after
                lance   the ice drawn out long beside the ear like a spear, and thrown
                chain   the hand clawed at them and held there shaking, the lightning pulling at it; shaken off at the end
                dart    three flicks of the fingers off one sweep of the arm, a missile off each
                sun     the palm lifted to the light, turned over, and leant on
                rift    reached out, the air taken hold of, wrung round and torn back
                over    both hands' magic crushed together at the chest, wound back to the hip, driven out
  Necromancer   raise   the hand sunk to the earth, a grip taken, the dead hauled up on the end of the arm; the fist opened over them
  Alchemist     smear   the blade laid across, two fingers drawn along it guard to point, and flicked off
                wand    a small loop of the wrist, the point snapped on to them and held, riding its kick

rows: (seconds, place from the eye (first person), place from between the shoulders (third), where the fingers point, where the palm looks, the hand's shape).  x right, y ahead, z up; for the right hand,
the left's own rows given the same way round (mirrored here).   PYTHONPATH=tools:tools/hkx python3 tools/castmove.py <move,..> <1|3> <t,..>  -> stills of the bare motion"""
import numpy as np, enemymocap as E
nz = E.nz; HZ = 240; FPS = 60
# the hand's shapes: thumb, first .. little finger (degrees), how much of it is in the far joints, how wide they stand
SHAPE = dict(cup=((8, 12, 17, 22, 27), .9, 9), rest=((10, 16, 22, 28, 34), .6, 5), claw=((22, 34, 34, 36, 40), 1.35, 15), grip=((40, 58, 62, 66, 70), .55, 2), fist=((52, 84, 88, 90, 92), .5, 0), blast=((-10, -14, -12, -8, -4), .2, 17),
    limp=((8, 16, 24, 32, 38), .4, 5), spear=((30, 22, 40, 62, 70), .5, 5), flick0=((34, 66, 70, 72, 74), .7, 1), f1=((10, -10, 62, 70, 74), .5, 6), f2=((4, -8, -10, 66, 72), .4, 9), f3=((-4, -10, -12, -10, -4), .3, 15), two=((44, 4, 6, 70, 76), .3, 2), wand=((28.5, 23.5, 42, 76, 66), 0, 3.7), hold=((44, 70, 72, 74, 76), .55, 0), flat=((6, 4, 2, 4, 8), .4, 6))
CUP = ((-.36, .84, .40), (-.16, -.30, .94)); R1, R3 = (15.5, 27, -12.5), (13, 21, -17)
def ready(t, sh='cup'): return (t, R1, R3, *CUP, sh)
MOVES = dict(
 fire=dict(len=1.25, beat=.36, R=[ready(0), (.10, (17, 22, -13), (15, 16, -18), (-.25, .75, .60), (-.25, -.2, .95), 'cup'), (.24, (22.5, 15, -3.5), (25, 0, 3), (.18, -.05, 1), (-.38, .92, .05), 'claw'), (.31, (23, 14, -2.5), (26, -3, 4), (.20, -.18, .97), (-.40, .92, .1), 'claw'),
      (.37, (8, 41, -4.5), (9, 33, 3), (-.12, .22, .97), (0, 1, -.22), 'blast'), (.45, (7, 43, -6), (7, 35, 1), (-.10, .32, .95), (0, .95, -.32), 'blast'), (.62, (10, 36, -10), (10, 29, -6), (-.18, .88, .15), (-.05, .1, -1), 'limp'), (.86, (15, 29, -14), (14, 21, -18), (-.32, .90, .1), (-.6, -.2, .4), 'rest'), ready(1.15)],
    L=[ready(0), (.24, (15, 29, -11), (13, 24, -13), *CUP, 'cup'), (.37, (18, 22, -15), (17, 13, -20), (-.40, .80, .44), (-.12, -.35, .92), 'claw'), (.62, (16.5, 25, -13.5), (14, 18, -18), *CUP, 'cup'), ready(1.15)],
    twist=[(0, 0), (.10, 3), (.30, -27), (.38, 20), (.46, 26), (.70, 10), (1.15, 0)], lean=[(0, 0), (.28, -5), (.38, 9), (.50, 11), (.80, 3), (1.15, 0)], hip=[(0, (0, 0, 0)), (.28, (1.5, -4, -2)), (.40, (-1, 5, -4)), (.55, (-.8, 5, -3.4)), (1.15, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.28, (.4, -1.2, .1)), (.37, (-.5, 1.6, -.7)), (.42, (-.2, -1.6, .5)), (.62, (0, 0, 0)), (1.2, (0, 0, 0))]),
 lance=dict(len=1.3, beat=.42, R=[ready(0), (.12, (13, 31, -8), (10, 27, -8), (-.62, .62, .42), (-.1, -.35, .92), 'spear'), (.30, (20, 13, 1.5), (22, -8, 14), (-.10, -.30, .95), (-.72, .15, .30), 'spear'), (.37, (20.5, 11, 2.5), (23, -11, 15), (-.10, -.42, .90), (-.72, .15, .30), 'spear'),
      (.43, (6, 41, .5), (7, 32, 10), (-.12, .82, .52), (-.30, .45, -.80), 'flat'), (.52, (-1, 40, -8), (-3, 33, -4), (-.40, .88, -.25), (-.35, -.1, -.92), 'limp'), (.68, (-3, 34, -15), (-8, 25, -18), (-.55, .75, -.4), (-.6, -.3, -.72), 'limp'), (.95, (12, 27, -17), (10, 20, -21), (-.42, .88, .1), (-.75, -.35, .5), 'rest'), ready(1.22)],
    L=[ready(0), (.18, (8, 33, -9), (6, 29, -9), (.02, .90, .42), (-.4, -.2, .85), 'flat'), (.37, (7, 35, -8), (5, 32, -6), (.08, .93, .3), (-.55, .1, .75), 'flat'), (.50, (20, 21, -16), (20, 6, -22), (-.3, .9, .2), (-.5, -.3, .8), 'claw'), (.80, (17, 25, -14), (15, 17, -19), *CUP, 'cup'), ready(1.22)],
    twist=[(0, 0), (.12, 6), (.36, -36), (.44, 18), (.54, 30), (.80, 14), (1.22, 0)], lean=[(0, 0), (.34, -8), (.44, 11), (.56, 15), (.85, 5), (1.22, 0)], hip=[(0, (0, 0, 0)), (.34, (2, -5, -2)), (.46, (-1, 6, -4)), (.62, (-1, 6, -3.5)), (1.22, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.34, (.9, -1.4, .3)), (.43, (-.8, 1.8, -.8)), (.52, (-.5, .2, -.5)), (.8, (0, 0, 0)), (1.3, (0, 0, 0))]),
 chain=dict(len=2.6, beat=.30, end=1.75, R=[ready(0), (.10, (18, 21, -14), (17, 14, -18), (-.2, .7, .68), (-.3, .1, .92), 'fist'), (.21, (20, 18, -10), (21, 6, -10), (-.1, .45, .88), (-.5, .75, .2), 'fist'), (.30, (9, 39, -6), (9, 32, 1), (-.16, .62, .76), (-.05, .78, -.62), 'claw'), (.42, (10, 37.5, -7), (10, 31, -.5), (-.16, .58, .80), (-.05, .82, -.56), 'claw'),
      (1.05, (10.5, 38, -6.5), (10.5, 31, 0), (-.22, .56, .80), (-.02, .84, -.54), 'claw'), (1.75, (10, 38.5, -6.5), (10, 32, .5), (-.18, .60, .78), (-.05, .80, -.6), 'claw'), (1.84, (12, 33, -5), (12, 27, 1), (-.1, .55, .82), (-.2, .8, -.5), 'fist'), (1.98, (17, 29, -15), (18, 18, -20), (.05, .85, -.52), (-.2, -.5, -.84), 'blast'), (2.16, (17, 27, -15), (17, 18, -20), (-.2, .92, -.2), (-.7, -.3, .2), 'limp'), ready(2.5)],
    L=[ready(0), (.21, (16, 28, -11), (14, 22, -14), *CUP, 'cup'), (.32, (19, 20, -15), (19, 8, -19), (-.4, .82, .4), (-.2, -.3, .9), 'claw'), (1.75, (18.5, 21, -14.5), (18, 10, -18), (-.4, .82, .4), (-.2, -.3, .9), 'claw'), (2.1, (16.5, 25, -13), (14, 19, -17), *CUP, 'cup'), ready(2.5)],
    twist=[(0, 0), (.21, -20), (.32, 20), (.45, 17), (1.75, 19), (1.95, 2), (2.5, 0)], lean=[(0, 0), (.20, -4), (.32, 8), (.5, 6), (1.75, 7), (2.0, 1), (2.5, 0)], hip=[(0, (0, 0, 0)), (.20, (1, -3, -1.5)), (.34, (-1, 4, -4)), (1.75, (-1, 4, -3.6)), (2.4, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.2, (.3, -.9, 0)), (.30, (-.3, 1.2, -.3)), (.42, (0, -.4, .2)), (1.75, (0, -.4, .1)), (2.0, (0, 0, 0)), (2.6, (0, 0, 0))], shake=(.30, 1.78, .42, 1.)),
 dart=dict(len=1.35, beat=.26, beats=(.26, .37, .48), R=[ready(0), (.09, (6, 27, -12), (3, 22, -14), (-.80, .52, .30), (.30, .35, .88), 'flick0'), (.19, (-3, 27, -9), (-6, 22, -8), (-.92, .28, .28), (.25, .92, .1), 'flick0'), (.27, (1, 36, -4), (0, 32, 1), (-.42, .85, .32), (.42, .55, -.62), 'f1'), (.38, (8.5, 37.5, -3), (9, 32, 3), (-.08, .92, .36), (.15, .40, -.88), 'f2'), (.49, (17, 35, -4), (19, 27, 3), (.28, .90, .34), (-.10, .35, -.92), 'f3'),
      (.60, (21, 32, -6), (24, 23, 0), (.42, .86, .22), (-.15, .2, -.95), 'blast'), (.80, (20, 29, -13), (21, 18, -12), (.05, .95, -.05), (-.5, -.1, -.6), 'limp'), (1.0, (16.5, 27, -14), (15, 20, -18), (-.28, .90, .2), (-.6, -.3, .6), 'rest'), ready(1.28)],
    L=[ready(0), (.2, (17, 25, -13), (16, 16, -18), *CUP, 'cup'), (.5, (16, 28, -12), (13, 22, -16), *CUP, 'cup'), ready(1.28)],
    twist=[(0, 0), (.18, 24), (.34, 4), (.50, -15), (.62, -19), (1.28, 0)], lean=[(0, 0), (.18, 2), (.4, 4), (1.28, 0)], hip=[(0, (0, 0, 0)), (.18, (-2, -1, -2)), (.5, (2, 2, -2.4)), (1.28, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.18, (-.9, -.2, 0)), (.27, (-.3, .5, -.1)), (.50, (.8, .5, 0)), (.8, (.2, 0, 0)), (1.35, (0, 0, 0))]),
 sun=dict(len=2.8, beat=.52, end=1.95, R=[ready(0), (.14, (16, 27, -15), (14, 21, -21), (-.3, .9, .15), (-.1, -.1, 1), 'cup'), (.36, (13.5, 29, 1), (15, 22, 16), (-.22, .35, .90), (-.12, -.45, .88), 'flat'), (.44, (13, 30, 1), (14, 23, 15), (-.18, -.05, .98), (-.1, .75, .45), 'flat'), (.53, (8.5, 40, -4), (9, 32, 4), (-.08, .10, 1), (0, 1, -.10), 'blast'), (.66, (9, 38.5, -4.5), (9.5, 31, 3), (-.08, .10, 1), (0, 1, -.12), 'blast'),
      (1.3, (9.5, 38.5, -4), (10, 31, 3.5), (-.14, .12, .98), (0, 1, -.14), 'blast'), (1.95, (9, 39.5, -4), (9, 32, 4), (-.08, .10, 1), (0, 1, -.10), 'blast'), (2.12, (11, 33, -5), (12, 25, 0), (-.2, .5, .84), (-.1, .70, -.4), 'cup'), (2.34, (15, 28, -12), (14, 21, -16), (-.35, .85, .38), (-.4, -.2, .85), 'grip'), ready(2.7)],
    L=[ready(0), (.40, (17, 25, -15), (15, 15, -20), *CUP, 'cup'), (.60, (5, 32, -10), (0, 26, -7), (.42, .40, .82), (-.25, .85, .1), 'flat'), (1.95, (5, 32.5, -10), (0, 26.5, -7), (.42, .40, .82), (-.25, .85, .1), 'flat'), (2.25, (13, 28, -13), (12, 21, -17), *CUP, 'cup'), ready(2.7)],
    twist=[(0, 0), (.36, -12), (.54, 14), (1.95, 12), (2.3, 0), (2.7, 0)], lean=[(0, 0), (.36, -9), (.54, 7), (.7, 5), (1.95, 6), (2.3, 0), (2.7, 0)], hip=[(0, (0, 0, 0)), (.14, (0, 0, -3)), (.36, (0, -2, .8)), (.55, (-1, 4, -4)), (1.95, (-1, 4, -4)), (2.5, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.36, (.2, -.8, .5)), (.53, (-.2, 1., -.4)), (.66, (0, -.7, .1)), (1.95, (0, -.7, 0)), (2.3, (0, 0, 0)), (2.8, (0, 0, 0))], shake=(.55, 1.95, .13, .4)),
 rift=dict(len=1.6, beat=.62, R=[ready(0), (.16, (13, 34, -7), (12, 28, -5), (-.25, .85, .45), (0, .50, -.85), 'blast'), (.28, (8, 42, -4), (9, 33, 3), (-.10, .90, .42), (0, .42, -.90), 'blast'), (.36, (8, 42, -4), (9, 33, 3), (-.10, .80, .55), (-.10, .58, -.80), 'claw'), (.50, (8.5, 40, -4), (10, 31, 3), (.55, .74, .30), (-.75, .60, .10), 'claw'), (.58, (9.5, 38, -3), (11, 28, 4), (.62, .62, .10), (-.35, .35, .85), 'fist'),
      (.68, (23, 17, -7), (27, 0, -8), (.30, .80, .45), (-.6, -.25, .70), 'fist'), (.80, (24, 15, -9), (28, -3, -11), (.28, .85, .40), (-.6, -.25, .72), 'fist'), (1.02, (20, 22, -13), (21, 9, -17), (-.1, .9, .35), (-.4, -.3, .85), 'grip'), ready(1.5)],
    L=[ready(0), (.28, (18, 23, -14), (17, 13, -19), *CUP, 'cup'), (.56, (17, 24, -13.5), (16, 15, -18), *CUP, 'claw'), (.72, (11, 33, -9), (8, 28, -7), (.05, .75, .65), (-.2, .7, -.5), 'blast'), (1.0, (14, 29, -12), (12, 22, -15), (-.3, .85, .4), (-.4, -.1, .8), 'rest'), ready(1.5)],
    twist=[(0, 0), (.28, 19), (.50, 23), (.58, 20), (.70, -28), (.82, -30), (1.1, -10), (1.5, 0)], lean=[(0, 0), (.28, 9), (.54, 10), (.70, -9), (.85, -7), (1.5, 0)], hip=[(0, (0, 0, 0)), (.28, (-1, 5, -3)), (.56, (-1, 5, -4.4)), (.72, (2, -5, -3)), (1.5, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.28, (-.3, 1., -.1)), (.56, (-.3, 1.4, -.1)), (.68, (.8, -2., .2)), (.95, (.2, -.4, 0)), (1.6, (0, 0, 0))], shake=(.38, .60, .30, .8)),
 over=dict(len=2.0, beat=.98, R=[ready(0), (.18, (19, 27, -8), (24, 20, -6), (-.2, .6, .75), (-.95, 0, .2), 'claw'), (.40, (7.5, 31, -7), (7, 24, -3), (-.05, .62, .78), (-1, .05, 0), 'claw'), (.62, (5.5, 30, -7), (5, 23, -3), (-.05, .62, .78), (-1, .05, 0), 'claw'), (.84, (11, 17, -13), (17, 4, -21), (.15, .55, .80), (-.95, .3, 0), 'claw'), (.90, (11.5, 16, -13), (18, 3, -21), (.15, .50, .84), (-.95, .3, 0), 'claw'),
      (.99, (5.5, 41, -4), (5.5, 32, 3), (.20, .18, .96), (-.05, 1, -.12), 'blast'), (1.10, (5.5, 42.5, -5), (5.5, 33, 2), (.22, .26, .94), (-.05, .97, -.25), 'blast'), (1.32, (9, 36, -10), (10, 27, -8), (0, .85, .3), (-.15, .2, -.95), 'limp'), (1.6, (15, 28, -14), (14, 21, -19), (-.3, .9, .2), (-.6, -.2, .6), 'rest'), ready(1.92)],
    L=[ready(0), (.18, (19, 27, -8), (24, 20, -6), (-.2, .6, .75), (-.95, 0, .2), 'claw'), (.40, (7.5, 31, -9), (7, 24, -5), (-.05, .70, .70), (-1, .05, 0), 'claw'), (.62, (5.5, 30, -9), (5, 23, -5), (-.05, .70, .70), (-1, .05, 0), 'claw'), (.84, (2, 19, -14), (-5, 13, -22), (-.1, .75, .6), (-.9, .2, .3), 'claw'), (.90, (1.5, 18, -14), (-6, 12, -22), (-.1, .75, .6), (-.9, .2, .3), 'claw'),
      (.99, (5.5, 41, -5), (5.5, 32, 2), (.20, .18, .96), (-.05, 1, -.12), 'blast'), (1.10, (5.5, 42.5, -6), (5.5, 33, 1), (.22, .26, .94), (-.05, .97, -.25), 'blast'), (1.32, (10, 35, -11), (11, 26, -9), (0, .85, .3), (-.15, .2, -.95), 'limp'), (1.6, (15, 28, -14), (14, 21, -19), (-.3, .9, .2), (-.6, -.2, .6), 'rest'), ready(1.92)],
    twist=[(0, 0), (.40, 0), (.62, 0), (.88, -36), (1.0, 6), (1.12, 9), (1.92, 0)], lean=[(0, 0), (.18, -6), (.42, 6), (.62, 8), (.88, 2), (1.0, 12), (1.15, 13), (1.5, 3), (1.92, 0)], hip=[(0, (0, 0, 0)), (.18, (0, -2, 0)), (.62, (0, 0, -5)), (.88, (3, -5, -7)), (1.02, (-.5, 7, -5)), (1.2, (-.5, 6.5, -4.5)), (1.92, (0, 0, 0))],
    cam=[(0, (0, 0, 0)), (.40, (0, .4, -.2)), (.62, (0, .5, -.3)), (.88, (1.6, -2, -.8)), (.99, (0, 2.4, -.6)), (1.05, (0, -2.6, .8)), (1.4, (0, 0, 0)), (2., (0, 0, 0))], shake=(.38, .92, .34, .9)),
 raise_=dict(len=2.1, beat=.50, R=[ready(0), (.14, (17, 24, -9), (17, 15, -8), (-.2, .5, .84), (-.3, .3, .9), 'claw'), (.36, (12, 33, -19.5), (13, 25, -33), (-.10, .86, -.50), (-.10, .45, .89), 'blast'), (.47, (11.5, 34, -20), (12, 26, -34), (-.10, .86, -.45), (-.10, .35, .93), 'claw'), (.58, (11.5, 34, -19), (12, 26, -32), (-.10, .92, -.1), (-.10, -.05, 1), 'claw'), (.88, (12, 32, -7), (13, 25, -8), (-.12, .62, .78), (-.15, -.70, .70), 'claw'), (1.06, (13, 30, 0), (15, 23, 12), (-.12, .22, .97), (-.15, -.95, .22), 'grip'), (1.16, (13, 30, 1), (15, 23, 14), (-.12, .10, .99), (-.15, -.97, .1), 'fist'),
      (1.32, (13, 32, -1), (15, 24, 11), (-.15, .45, .88), (-.15, -.85, .5), 'grip'), (1.46, (13, 34, -7), (13, 26, -4), (-.2, .92, .3), (-.1, -.3, .95), 'blast'), (1.70, (15, 29, -12), (13, 22, -15), (-.35, .86, .36), (-.15, -.3, .94), 'flat'), ready(2.05)],
    L=[ready(0), (.36, (18, 23, -14), (18, 12, -20), *CUP, 'claw'), (.60, (17, 24, -14.5), (17, 14, -22), *CUP, 'claw'), (1.10, (18, 24, -10), (20, 14, -10), (-.3, .6, .74), (-.3, -.4, .86), 'claw'), (1.46, (16, 27, -13), (14, 20, -18), *CUP, 'cup'), ready(2.05)],
    twist=[(0, 0), (.14, -10), (.40, 17), (.58, 15), (1.10, -14), (1.4, -4), (2.05, 0)], lean=[(0, 0), (.14, -4), (.40, 25), (.56, 27), (1.08, -10), (1.3, -6), (1.6, 1), (2.05, 0)], hip=[(0, (0, 0, 0)), (.14, (0, -1, 1)), (.42, (0, 3, -12)), (.58, (0, 2, -12.5)), (1.08, (0, -3, .6)), (1.6, (0, 0, -.6)), (2.05, (0, 0, 0))],
    cam=[(0, (0, 0, 0)), (.14, (0, -.6, .8)), (.42, (0, 1., -3.0)), (.58, (0, .8, -3.2)), (1.10, (0, -1.2, 1.4)), (1.5, (0, 0, 0)), (2.1, (0, 0, 0))], shake=(.55, 1.05, .16, .7)),
 smear=dict(len=1.75, beat=.44, end=.98, own='R', R=[(0, (17, 26, -14), (17, 16, -22), (-.12, .95, -.25), (-1, -.1, 0), 'hold'), (.26, (13, 30, -13.5), (15, 26.5, -10), (.27, .95, .15), (-.45, .26, -.80), 'hold'), (.44, (12.5, 30, -13), (15, 27, -9), (.27, .95, .15), (-.45, .26, -.80), 'hold'), (.98, (14.5, 29, -13), (16, 26, -9), (.25, .95, .15), (-.47, .26, -.79), 'hold'), (1.12, (17, 28, -11), (18, 19, -11), (.10, .97, .1), (-.9, .1, -.35), 'hold'), (1.45, (17, 26, -14), (17, 16, -22), (-.12, .95, -.25), (-1, -.1, 0), 'hold'), (1.7, (17, 26, -14), (17, 16, -22), (-.12, .95, -.25), (-1, -.1, 0), 'hold')],
    L=[ready(0), (.24, (3, 26, -12), (6, 18, -12), (.30, .60, .74), (-.35, .75, -.5), 'two'), (.44, None, None, None, None, 'two'), (.98, None, None, None, None, 'two'), (1.10, (19, 27, -1), (24, 17, 6), (-.45, .60, .66), (.35, .5, -.75), 'f3'), (1.28, (19, 26, -11), (18, 18, -12), (-.05, .9, .3), (-.3, -.2, .9), 'limp'), ready(1.7)],
    twist=[(0, 0), (.24, 6), (.40, 7), (.92, -9), (1.05, -15), (1.7, 0)], lean=[(0, 0), (.30, 7), (.92, 6), (1.1, -2), (1.7, 0)], hip=[(0, (0, 0, 0)), (.3, (0, 0, -2.2)), (.92, (0, 0, -2)), (1.5, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.4, (0, .5, -.3)), (.92, (0, .3, -.3)), (1.04, (-.5, -.6, .3)), (1.4, (0, 0, 0)), (1.8, (0, 0, 0))]),
 wand=dict(len=5.6, beat=.34, end=4.75, own='R', R=[(0, (16, 27, -15), (16, 19, -20), (-.12, .92, .20), (-1, -.1, 0), 'wand'), (.10, (18, 25, -12), (20, 14, -13), (.05, .92, .34), (-.95, .05, 0), 'wand'), (.21, (18, 23, -8), (20, 9, 0), (.10, .62, .74), (-.88, .20, -.2), 'wand'), (.27, (17, 27, -8), (18, 20, 1), (0, .86, .40), (-.7, .1, -.5), 'wand'), (.35, (17, 36, -14), (17, 45, -13), None, None, 'wand'), (.44, (17.5, 32, -13), (18, 41.5, -13.5), None, None, 'wand'), (.58, (17, 33.5, -14), (18, 44, -15), None, None, 'wand'),
      (4.75, (17, 34, -14), (18, 44, -15), None, None, 'wand'), (4.92, (17, 28, -9), (17, 27, -2), (0, .86, .42), (-.8, .1, -.4), 'wand'), (5.17, (16.5, 27, -13), (16, 20, -15), (-.1, .92, .28), (-1, 0, -.1), 'wand'), (5.5, (16, 27, -15), (16, 19, -20), (-.12, .92, .20), (-1, -.1, 0), 'wand')],
    L=[ready(0), (.24, (15, 30, -11), (13, 25, -12), *CUP, 'cup'), (.38, (19, 21, -15), (20, 6, -20), (-.3, .85, .35), (-.4, -.3, .85), 'claw'), (4.75, (18.5, 21.5, -15), (19, 8, -19), (-.3, .85, .35), (-.4, -.3, .85), 'claw'), (5.1, (16, 26, -13), (14, 20, -17), *CUP, 'cup'), ready(5.5)],
    twist=[(0, 0), (.20, -20), (.36, 17), (.50, 14), (4.75, 15), (5.0, 0), (5.5, 0)], lean=[(0, 0), (.20, -4), (.36, 8), (.5, 5), (4.75, 6), (5.0, 0), (5.5, 0)], hip=[(0, (0, 0, 0)), (.2, (1.4, -3, -1)), (.36, (-1, 4, -3.6)), (4.75, (-1, 4, -3.4)), (5.3, (0, 0, 0))], cam=[(0, (0, 0, 0)), (.2, (.4, -.7, .2)), (.35, (-.3, 1.2, -.4)), (.44, (0, -.8, .3)), (.6, (0, -.3, 0)), (4.75, (0, -.3, 0)), (5.1, (0, 0, 0)), (5.6, (0, 0, 0))], shake=(.35, 4.75, .06, .25),
    # point: from when to when the hand keeps it on the aim, what it aims at (from the middle of the body), the wrist's easy lie there (roll, bend, lean) and the elbow - first person, third;
    # rise: through your own eyes the wand lies this much up toward your eye's own line to the target, so you see its length - on the screen it still runs straight into its beam
    point=(.28, 4.80, (0, 316., 80.)), ease=((20., 8., -20.), (62., -8., -18.)), rise=22., pole=((1, -.4, -.5), (1, -.3, -.2))))
# the preview's own looking around while it is held (seconds from the cast's start, turned left, turned up - degrees); in the game it is the player who turns
LOOK = dict(wand=[(0, (0, 0)), (1.10, (0, 0)), (1.65, (27, 0)), (2.0, (27, 0)), (2.85, (-27, 0)), (3.2, (-27, 0)), (3.7, (-6, 21)), (3.95, (-6, 21)), (4.45, (0, 0)), (5.5, (0, 0))])
def looked(name, t):
    """the view's turn at t"""
    if name not in LOOK: return np.eye(3)
    y, p = curve(LOOK[name], np.array([t]))[0]; return E.Ro.from_euler('ZX', [y, p], degrees=True).as_matrix()
def curve(rows, t):
    """the keys joined smooth: shape-keeping tangents (a hold stays a hold), so nothing runs past what was drawn - the spring adds the weight"""
    from scipy.interpolate import PchipInterpolator as P
    x = np.array([r[0] for r in rows], float); y = np.array([np.atleast_1d(np.asarray(r[1], float)) for r in rows]); return P(x, y)(np.clip(t, x[0], x[-1]))
def spring(x, f, z, r=1., f1=None):
    """x (n, d) through a damped spring: f how quick, z how damped (under 1 it overshoots and settles), r how soon it answers"""
    x = np.asarray(x, float); dt = 1 / HZ; w = 2 * np.pi * f; k1, k2, k3 = z / (np.pi * f), 1 / w ** 2, r * z / w; y = x[0].copy(); v = 0 * y; o = np.empty_like(x); d = np.gradient(x, dt, axis=0); k2 = max(k2, dt * dt / 2 + dt * k1 / 2, dt * k1)
    for i in range(len(x)): o[i] = y; y = y + dt * v; v = v + dt * (x[i] + k3 * d[i] - y - k1 * v) / k2
    return o
def near(p, first):
    """the first-person hands kept where they are seen best: never so far out that the sleeve runs short, nor drawn back out of the view"""
    if not first: return p
    p = p.copy(); y = p[:, 1]; y = np.where(y > 30, 30 + (y - 30) * .5, np.where(y < 25, 25 - (25 - y) * .30, y)); p[:, 1] = y; k = np.abs(p[:, 0]) / y; p[:, 0] *= np.where(k > .72, (.72 + (k - .72) * .3) / np.maximum(k, 1e-6), 1); top = y * .42 - 11; p[:, 2] = np.where(p[:, 2] > top, top + (p[:, 2] - top) * .35, p[:, 2]); return p
def wander(n, seed, f, d=3):
    g = np.random.default_rng(seed); u = np.arange(n) / HZ; return sum(g.normal(0, 1, d) / (k + 1) * np.sin(2 * np.pi * f * (k * .83 + 1) * u[:, None] + g.uniform(0, 6.28, d)) for k in range(4)) / 1.6
def tracks(name, first, lead=.55, tail=.45):
    """every value of the move at HZ, with its weight on"""
    m = MOVES[name]; n = int((lead + m['len'] + tail) * HZ) + 1; t = np.arange(n) / HZ - lead; o = dict(t=t, n=n); o['twist'] = spring(curve(m['twist'], t + .05), 5.5, .85, 1.4)[:, 0]; o['lean'] = spring(curve(m['lean'], t + .05), 5., .85, 1.3)[:, 0]; o['hip'] = spring(curve(m['hip'], t + .06), 4., .9, 1.2); o['cam'] = spring(curve(m['cam'], t + .02), 7., .55, 1.)
    sk = np.zeros((n, 1))
    if 'shake' in m: a, b, amp, rot = m['shake']; sk[:, 0] = amp * E.sm((t - a) / .06) * (1 - E.sm((t - b) / .08)) ; o['shake'] = sk[:, 0]
    else: o['shake'] = 0 * t
    for h, S in enumerate('LR'):
        rows = [r for r in m[S] if r[1] is not None]; ps = near(curve([(r[0], r[2 - bool(first)]) for r in rows], t + .045), first); rows = [r for r in rows if r[3] is not None]; al = curve([(r[0], nz(np.array(r[3], float))) for r in rows], t + .045); pn = curve([(r[0], nz(np.array(r[4], float))) for r in rows], t + .045)
        br = wander(n, 3 + h, .32) * [.22, .22, .38]; ps = spring(ps, 7.5, .62, 1.6) + br * (1. if first else .8); fr = np.random.default_rng(9 + h); jit = E.gf(fr.normal(0, 1, (n, 3)), 2.2, axis=0) * 2.6; ps = ps + jit * sk * [.5, .7, .6]
        ax = spring(np.c_[al, pn], 6., .55, 1.35); w2 = wander(n, 21 + h, .45, 6) * .030; j2 = E.gf(fr.normal(0, 1, (n, 6)), 2.4, axis=0) * 2.6 * sk * .035 * m.get('shake', (0, 0, 0, 0))[3]; ax = ax + w2 + j2
        fg = np.array([[*SHAPE[r[5]][0], SHAPE[r[5]][1] * 60, SHAPE[r[5]][2]] for r in m[S]]); fg = curve([(r[0], f) for r, f in zip(m[S], fg)], t + .035); late = [.0, .030, .020, .010, 0, 0, 0]
        for j in range(5):      # (the little finger first, the others after it; at rest they stir one after another)
            q = np.interp(t - late[j], t, fg[:, j]); fg[:, j] = spring(q[:, None], 9. - .5 * j, .58, 1.)[:, 0] + (3.2 * np.sin(2 * np.pi * .55 * t - j * .75 + h * 2.) + 1.5 * np.sin(2 * np.pi * 1.23 * t + j * 1.9 + h)) * (0. if S == m.get('own') else 1.) + E.gf(fr.normal(0, 1, n), 2.) * 2.4 * sk[:, 0] * 14 * (S != m.get('own'))
        fg[:, 5:] = spring(fg[:, 5:], 8., .7, 1.); o[S] = dict(p=ps, al=ax[:, :3], pn=ax[:, 3:], f=fg)
    return o
frame = lambda al, pa: (lambda x: (lambda z: np.stack([x, z, np.cross(x, z)], 1))(nz(pa - x * (pa @ x))))(nz(np.asarray(al, float)))
# (Noah, Dec 25, 11:11: "make sure the players wrists and hands aren't being bent in strange or broken ways the players arms wrist and hand movements should be smooth") a hand is never laid in the air as it is
# drawn: every key is first read as what a wrist can do - the forearm rolled (palm up to palm down), the wrist bent (toward the palm, or back), leaned aside - each held inside a real wrist's reach, and it is
# those three that run smooth from key to key. So it can't flip over, wind past its own end, or fold.
BEND, LEAN, ROLL = (-58., 52.), (-22., 24.), 88.
def soft(x, lo, hi, k=.72):
    """held inside its reach, easing into the end of it"""
    m, h = (lo + hi) / 2, (hi - lo) / 2; y = (x - m) / h; a = np.abs(y); return m + h * np.where(a <= k, y, np.sign(y) * (k + (1 - k) * np.tanh((a - k) / (1 - k))))
def wrist(f, q, al, pn, right):
    """a drawn hand on this forearm (its line, its elbow's hinge) -> roll, bend, lean in degrees, inside a wrist's reach"""
    al, pn = nz(al), nz(pn - nz(al) * (pn @ nz(al))); a = np.arcsin(np.clip(-pn @ f, -1, 1)); p0 = nz(pn + np.sin(a) * f + 1e-9); t = np.degrees(np.arctan2(np.cross(q, p0) @ f, q @ p0)); s0 = np.cross(f, p0); d = np.degrees(np.arctan2(al @ s0, al @ (np.cos(a) * f + np.sin(a) * p0))); d = d if abs(d) < 120 else np.sign(d) * 120
    c = 180. if right else 0.; b = -40. if right else 40.; t = (t - c - b + 180) % 360 - 180 + b;      # (past its end it stops at the end it came to: palm down goes further round than palm up)
    return np.array([soft(t, -ROLL, ROLL), soft(np.degrees(a), *BEND), soft(d, *LEAN)])
def unwrist(f, q, w, right):
    t, a, d = np.radians(w[0] + (180. if right else 0.)), *np.radians(w[1:]); p0 = q * np.cos(t) + np.cross(f, q) * np.sin(t); s0 = np.cross(f, p0); return np.cos(d) * (np.cos(a) * f + np.sin(a) * p0) + np.sin(d) * s0, -np.sin(a) * f + np.cos(a) * p0
# (Noah, Dec 25, 13:34: "it looks like the wand doesn't move with the players hand when looking around or holding the cast") the wand is never turned by itself: it lies in the hand one way from first to last,
# slantwise over the palm as a wand is held (GRIP, fitted to the glove: no finger through it, none standing off it), and to point it the wrist turns - point() finds the roll, bend and lean that lay it on the aim
def gripped(g, off, tl, up=0.):
    M = np.eye(4); M[:3, :3] = E.Ro.from_euler('ZX', [g, tl], degrees=True).as_matrix(); M[:3, 3] = off + M[:3, 1] * up; return M
GRIP = dict(wand=gripped(54., (1.8, .73, .77), -5., 1.7))
def inhand(G, h, iw, M): return G[h, :3, :3].T @ (G[iw] @ M)[:3, 1]
def point(fq, hold, aim, ease, right=True):
    """forearm, the wand's line (along the fingers, off the palm, to the thumb), where it is to point -> the wrist: on the aim, and as near its easy lie as that lets it be"""
    from scipy.optimize import least_squares
    def r(w): al, pn = unwrist(*fq, w, right); d = hold[0] * al + hold[1] * pn + hold[2] * np.cross(al, pn); return np.r_[(d - aim) * 60, (w - ease) / [90., 60., 60.]]
    return least_squares(r, np.clip(ease, (-ROLL + 1, BEND[0] + 1, LEAN[0] + 1), (ROLL - 1, BEND[1] - 1, LEAN[1] - 1)), bounds=((-ROLL, BEND[0], LEAN[0]), (ROLL, BEND[1], LEAN[1])), xtol=1e-6, ftol=1e-8).x
class Actor:
    """the move on Skyrim's own skeleton"""
    def __init__(s, act, name, first, blade=None, span=(.55, .45)):
        s.a, s.rig, s.first, s.m = act, act.rig, first, MOVES[name]; rig = s.rig; b = rig.b; rig.pose({}); s.G = np.array(rig.G); s.par = rig.par; N = len(s.par); s.under = {}
        s.kids = lambda r: s.under.setdefault(r, np.array([i for i in range(N) if s.isin(i, r)])); s.tr = tracks(name, first, *span); s.name = name; s.blade = blade; s.w = None; s.rec = dict(L=[], R=[]); s.iw = rig.names.index('WEAPON'); s.grip = GRIP.get(name); s.lead = span[0]
        if s.grip is not None: h = b['Rhd']; F = frame(s.G[b['Rf'][2][0], :3, 3] - s.G[h, :3, 3], rig.palm['R']); s.hold = F.T @ (s.G[s.iw] @ s.grip)[:3, 1]
        s.order = {S: [i for i in range(N) if s.isin(i, b[S + 'hd'])] for S in 'LR'}; s.fing = {S: {k: (j, l) for j, fb in enumerate(b[S + 'f']) for l, k in enumerate(fb)} for S in 'LR'}
        s.tw = {S: [(next(i for i, x in enumerate(rig.names) if f'NPC {S} ForearmTwist{k}' in x), w) for k, w in ((1, .62), (2, .30))] for S in 'LR'}; s.L1, s.L2 = [np.linalg.norm(s.G[b['L' + x], :3, 3] - s.G[b['L' + y], :3, 3]) for x, y in (('fa', 'ua'), ('hd', 'fa'))]
    def isin(s, i, r):
        while i >= 0:
            if i == r: return True
            i = s.par[i]
        return False
    def turn(s, W, r, R, piv=None, shift=None):
        k = s.kids(r); p = W[r, :3, 3].copy() if piv is None else piv; W[k, :3, 3] = p + (W[k, :3, 3] - p) @ R.T + (0 if shift is None else shift); W[k, :3, :3] = R @ W[k, :3, :3]
    def hand(s, W, S, al, pn, fg):
        """the hand laid the way the fingers point and the palm looks, the fingers closed from it, the forearm's skin turned with the wrist"""
        b, rig, G = s.rig.b, s.rig, s.G; h = b[S + 'hd']; P0 = lambda i: G[i, :3, 3]; A0 = frame(P0(b[S + 'f'][2][0]) - P0(h), rig.palm[S]); D = {h: frame(al, pn) @ A0.T}; o = W[h, :3, 3].copy(); cu, hook, wide = fg[:5], fg[5] / 60, fg[6]; Fo = W[b[S + 'fa'], :3, :3] @ G[b[S + 'fa'], :3, :3].T
        L = {}; js = np.array([1.05 - .55 * hook, .85 + .40 * hook, .55 + .45 * hook])
        for j, fb in enumerate(b[S + 'f']):
            dr = nz(P0(fb[2]) - P0(fb[0])); to = rig.palm[S] if j else nz(rig.palm[S] * .5 + nz(P0(b[S + 'f'][2][1]) - P0(fb[1])) * .8); fa = nz(np.cross(dr, to)); c = cu[j]
            for l, k in enumerate(fb): L[k] = rig.rot(fa, c * js[l] * (1. if c > 0 or l == 0 else .35))
            sp = wide * (0, .75, .12, -.45, -1.)[j]; across = nz(P0(b[S + 'f'][1][0]) - P0(b[S + 'f'][4][0])); ax = nz(np.cross(dr, across)); L[fb[0]] = rig.rot(ax, sp) @ L[fb[0]]
            if j == 0: al0 = nz(P0(b[S + 'f'][2][0]) - P0(h)); q_ = E.arc(dr, al0 + dr * (E.THUMB + .05 * wide) + rig.palm[S] * .25); L[fb[0]] = q_ @ L[fb[0]]
        for i in s.order[S]:
            if i == h: W[h, :3, :3] = D[h] @ G[h, :3, :3]; continue
            p = s.par[i]; D[i] = D[p] @ L.get(i, np.eye(3)); W[i, :3, 3] = W[p, :3, 3] + D[p] @ (P0(i) - P0(p)); W[i, :3, :3] = D[i] @ G[i, :3, :3]
        if S == 'R' and s.grip is not None: W[s.iw] = W[s.iw] @ s.grip          # (what he holds: fixed in the hand, one way, always)
        ax = nz(o - W[b[S + 'fa'], :3, 3]); r = E.Ro.from_matrix(D[h] @ Fo.T).as_quat(); tw = 2 * np.arctan2(r[:3] @ ax, r[3]); tw = (tw + np.pi) % (2 * np.pi) - np.pi
        for i, w in s.tw[S]: Rt = E.Ro.from_rotvec(ax * tw * w).as_matrix(); W[i, :3, :3] = Rt @ W[i, :3, :3]
    def arm(s, W, S, P, pole):
        b = s.rig.b; sg = -1 if S == 'L' else 1; ua, fa, h, cl = (b[S + k] for k in ('ua', 'fa', 'hd', 'cl'))
        c = W[cl, :3, 3]; v0, v1 = nz(W[ua, :3, 3] - c), nz(P - c); an = np.arccos(np.clip(v0 @ v1, -1, 1)); far = E.sm((np.linalg.norm(P - W[ua, :3, 3]) / (s.L1 + s.L2) - .55) / .45); R = E.qslerp(np.eye(3), E.arc(v0, v1), min(.30, np.radians(17) / (an + 1e-6)) * far); s.turn(W, cl, R)     # (the shoulder goes with the reach)
        o, e0, h0 = W[ua, :3, 3].copy(), W[fa, :3, 3].copy(), W[h, :3, 3].copy(); L1, L2 = s.L1, s.L2; v = P - o; L = np.linalg.norm(v); m = (L1 + L2) * .985
        if L > m:
            if s.first: s.turn(W, cl, np.eye(3), shift=nz(v) * (L - m)); o = W[ua, :3, 3].copy(); e0 = W[fa, :3, 3].copy(); h0 = W[h, :3, 3].copy(); v = P - o; L = np.linalg.norm(v)
            else: so = m * .94; L_ = so + (m - so) * (1 - np.exp(-(L - so) / (m - so))); P = o + v / L * L_; v = P - o; L = L_
        d = v / L; pp = np.asarray(pole, float) * [sg, 1, 1]; pp = nz(pp - d * (pp @ d)); ca = np.clip((L1 * L1 + L * L - L2 * L2) / (2 * L1 * L), -1, 1); e1 = o + d * L1 * ca + pp * L1 * np.sqrt(max(0, 1 - ca * ca)); s.turn(W, ua, E.arc(e0 - o, e1 - o)); s.turn(W, fa, E.arc(W[h, :3, 3] - W[fa, :3, 3], P - W[fa, :3, 3])); f = nz(W[h, :3, 3] - W[fa, :3, 3]); return f, nz(np.cross(nz(W[fa, :3, 3] - W[ua, :3, 3]), f))
    def legs(s, W, W0):
        b = s.rig.b
        for S in 'LR':
            th, cf, ft = b[S + 'th'], b[S + 'cf'], b[S + 'ft']; o, k0, a0 = W[th, :3, 3].copy(), W[cf, :3, 3].copy(), W[ft, :3, 3].copy(); P = W0[ft, :3, 3]; v = P - o; l1, l2 = np.linalg.norm(k0 - o), np.linalg.norm(a0 - k0); L = min(np.linalg.norm(v), (l1 + l2) * .998); d = nz(v); f = W0[ft, :3, :3] @ s.G[ft, :3, :3].T @ np.array([0, 1., 0]); pp = nz((k0 - o) * .0 + f + [0, 0, .1]); pp = nz(pp - d * (pp @ d)); ca = np.clip((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1); k1 = o + d * l1 * ca + pp * l1 * np.sqrt(max(0, 1 - ca * ca))
            s.turn(W, th, E.arc(k0 - o, k1 - o)); s.turn(W, cf, E.arc(W[ft, :3, 3] - W[cf, :3, 3], P - W[cf, :3, 3])); k = s.kids(ft); D = W0[ft, :3, 3] - W[ft, :3, 3]; Rf = W0[ft, :3, :3] @ W[ft, :3, :3].T; s.turn(W, ft, Rf); W[k, :3, 3] += D
    def at(s, f, W0):
        """frame f (of FPS) over the standing body W0"""
        T, b = s.tr, s.rig.b; i = min(int(f * HZ / FPS), T['n'] - 1); W = W0.copy()
        V = np.eye(3) if s.first else looked(s.name, T['t'][i]); yaw, pit = (0., 0.) if s.first else E.Ro.from_matrix(V).as_euler('ZXY', degrees=True)[:2]
        if s.first: s.c = np.array([0, -5.2, 106.5]) + [0, 13.2, 17.5]; ey = ey0 = s.c
        else:
            s.turn(W, b['com'], E.Ro.from_euler('Z', yaw * .45, degrees=True).as_matrix(), shift=T['hip'][i]); s.legs(W, W0); tw, le = T['twist'][i] + yaw * .55, T['lean'][i] - pit * .45
            for k, w in ((b['s0'], .30), (b['s1'], .33), (b['s2'], .37)): s.turn(W, k, E.Ro.from_euler('ZX', [tw * w, -le * w], degrees=True).as_matrix())
            for k, w in ((b['neck'], .4), (b['head'], .52)): s.turn(W, k, E.Ro.from_euler('XZ', [(T['lean'][i] * .9 + pit * .5) * w, -T['twist'][i] * w], degrees=True).as_matrix())
            ey = (W[b['Lua'], :3, 3] + W[b['Rua'], :3, 3]) / 2; ey0 = (W0[b['Lua'], :3, 3] + W0[b['Rua'], :3, 3]) / 2; ey = ey * .55 + ((W0[b['Lua'], :3, 3] + W0[b['Rua'], :3, 3]) / 2 + T['hip'][i]) * .45
        for S in 'RL':
            q = T[S]; sg = -1 if S == 'L' else 1; m = np.array([sg, 1, 1.]); P = ey + V @ (q['p'][i] * m); pole = (.85, -.55, -.9) if not s.first else (.7, -.4, -1.); st = None; tip = S == 'R' and 'point' in s.m
            if tip: pole = s.m['pole'][not s.first]
            if V[0, 1] or V[1, 2]: pole = V @ (np.array(pole) * m) * m
            if S == 'L' and s.blade is not None and s.name == 'smear': st = s.stroke(W, i); P = P * (1 - st[0]) + (st[1] - st[2] * 9.5) * st[0]
            fq = s.arm(W, S, P, pole)
            if tip: a, z, tg = s.m['point']; t = T['t'][i]; o = W[b['Rhd'], :3, 3]; aim = nz(ey0 + V @ (np.array(tg) - ey0) - o)
            if tip and s.first: u = s.c - o; aim = nz(aim + np.tan(np.radians(s.m['rise'])) * nz(u - aim * (u @ aim)))
            if s.w is None: s.rec[S].append((*fq, aim if tip else None)); continue
            w = s.w[S][i]
            if tip and a < t < z + .22: k = float(E.sm((t - a) / .10) * (1 - E.sm((t - z) / .20))); w = w * (1 - k) + (point(fq, s.hold, aim, np.array(s.m['ease'][not s.first])) + s.stir[S][i] * .5) * k       # (the wrist, not the wand, keeps it there)
            if st and st[0] > 0:          # (the wrist lies easy, palm to the steel, and the arm carries it: the hand set where its fingertips meet the blade)
                w = w * (1 - st[0]) + np.array([64., 12 - 26 * st[4], -8 + 18 * st[4]]) * st[0]
                for _ in range(3): al, pn = unwrist(*fq, w, False); fq = s.arm(W, S, (ey + q['p'][i] * m) * (1 - st[0]) + (st[1] - al * 9.5) * st[0], pole)
            s.hand(W, S, *unwrist(*fq, w, S == 'R'), q['f'][i])
        return W
    def joints(s, lead):
        """the drawn hands turned into what the wrists do, key by key, then run smooth"""
        T, t, n = s.tr, s.tr['t'], s.tr['n']; s.w = {}; s.stir = {}
        for h, S in enumerate('LR'):
            rows = [r for r in s.m[S] if r[1] is not None]; sg = np.array([-1 if S == 'L' else 1, 1, 1.]); K_ = []
            for r in rows: f, q, aim = s.rec[S][int(np.clip((r[0] + lead) * FPS, 0, len(s.rec[S]) - 1))]; K_.append((r[0], wrist(f, q, np.array(r[3], float) * sg, np.array(r[4], float) * sg, S == 'R') if r[3] is not None else point((f, q), s.hold, aim, np.array(s.m['ease'][not s.first]))))
            x = curve(K_, t + .055); g = np.random.default_rng(31 + h); x = np.c_[spring(x[:, :1], 4.6, .80, 1.25), spring(x[:, 1:], 5.4, .68, 1.2)]; s.stir[S] = wander(n, 41 + h, .45) * [2.2, 1.7, 1.0] + E.gf(g.normal(0, 1, (n, 3)), 3.2, axis=0) * 3. * T['shake'][:, None] * s.m.get('shake', (0, 0, 0, 0))[3] * [3., 2.2, 1.2]; x = x + s.stir[S]; s.w[S] = np.c_[soft(x[:, 0], -ROLL - 4, ROLL + 4), soft(x[:, 1], BEND[0] - 6, BEND[1] + 6), soft(x[:, 2], LEAN[0] - 3, LEAN[1] + 3)]
    def stroke(s, W, i):
        """two fingers along the blade -> how much of the hand it has, the place on the steel, which way the fingers lie, and its face"""
        t = s.tr['t'][i]; m = s.m; u = np.clip((t - m['beat']) / (m['end'] - m['beat']), 0, 1); u = u * u * (3 - 2 * u); w = float(E.sm((t - m['beat'] + .34) / .34) * (1 - E.sm((t - m['end'] - .01) / .16)))
        M = W[s.rig.names.index('WEAPON')]; k = int(u * (len(s.blade) - 1)); g = M[:3, :3] @ s.blade[k] + M[:3, 3]; d = nz(M[:3, :3] @ nz(s.blade[min(k + 6, len(s.blade) - 1)] - s.blade[max(0, k - 6)])); up = nz(np.array([-.1, -.85, -.25])); nrm = nz(up - d * (up @ d)); a2 = nz(np.array([.50, .42, .74]) + d * .05); return w, g + nrm * 1.6, nz(a2 - nrm * (a2 @ nrm) * .75), nrm, u
def act(a, name, first, blade=None, lead=.55, tail=.45):
    """-> (matrices a frame, seconds till the cast's own beat, seconds before it starts, the eye's own kick)"""
    s = Actor(a, name, first, blade, (lead, tail)); n = int((lead + s.m['len'] + tail) * FPS); o = []; cam = []
    if first: base = np.repeat(np.array(s.G)[None], n, 0)
    else: q = E.facing(a.seq('Neutral_ID.npz', 2., 2. + n / FPS + .2)); p = E.Play(a, q, curl=26, flex=(4, 4), v0=40); base = p.W[::E.HZ // FPS][:n]; base = np.concatenate([base, np.repeat(base[-1:], n - len(base), 0)]) if len(base) < n else base; c0 = base[0, a.rig.b['com'], :3, 3] * [1, 1, 0]; base = base.copy(); base[:, :, :3, 3] -= c0
    [s.at(f, base[f]) for f in range(n)]; s.joints(lead)
    for f in range(n):
        o.append(s.at(f, base[f]))
        if first and name in LOOK: R = looked(name, f / FPS - lead); o[-1][:, :3, 3] = s.c + (o[-1][:, :3, 3] - s.c) @ R.T; o[-1][:, :3, :3] = R @ o[-1][:, :3, :3]      # (hand, sleeve, wand and eyes turned as one)
        cam.append(s.tr['cam'][min(int(f * HZ / FPS), s.tr['n'] - 1)])
    return np.array(o), lead + s.m['beat'], lead, np.array(cam), s
def beats(name, lead=.55): m = MOVES[name]; return [lead + x for x in m.get('beats', (m['beat'],))], lead + m.get('end', m['beat'])
if __name__ == '__main__':
    import sys, os, cv2, casting as K
    os.environ.setdefault('MALLOC_ARENA_MAX', '2'); names, v, ts = sys.argv[1].split(','), sys.argv[2], [float(x) for x in sys.argv[3].split(',')]; W = {'fire': 'mage', 'lance': 'mage', 'chain': 'mage', 'dart': 'mage', 'sun': 'mage', 'rift': 'mage', 'over': 'mage', 'raise_': 'necro', 'smear': 'alch', 'wand': 'alch'}; rows = []
    H = {}
    for n in names:
        S = K.Stage('pose_' + n, W[n], n, v == '1'); G, H = S.G, S.H; sc = G.Scene((0, 0, 120), (0, 200, 90), 62) if v == '1' else G.Scene((-120, 150, 112), (0, 12, 80), 44); S.R.sc = sc; w = K.weapon(G, 'sickle' if n == 'smear' else 'catalystwand')[0] if n in ('smear', 'wand') else None; r = []
        for t in ts:
            f = S.fr(t + .55); so = H.solids(f)
            if w: so += K.held(w, H.W[f][H.names.index('WEAPON')])
            if v == '1': S.cam(t + .55, np.array([0, 500., 90]))
            P = G.Parts(1); r.append(cv2.resize(np.asarray(sc.frame(so, [], P, [(np.array([-60., -40, 150]), np.array([.9, .8, .7]) * 3)], 0., 0., [] if v == '1' else [(0, 0, 40, .75)]))[..., :3], (640, 360), interpolation=cv2.INTER_AREA))
        rows += [np.hstack(r[i:i + 4] + [r[0] * 0] * (4 - len(r[i:i + 4]))) for i in range(0, len(r), 4)]
    cv2.imwrite('/tmp/im/pose.jpg', np.vstack(rows)[..., ::-1])

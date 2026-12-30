"""Key poses the robot is animated from."""
from robot import KNEEL as K, SOLE
from stage import spec

K0 = dict(K, eR=1, brow=4)
K1 = spec(K0, pel=(0, .35, 2.55), pel_r=(14, 0, 0), torso=(28, 0, -3), neck=(8, 0, 0), head=(12, 0, -6), foot_R=(-1.15, 2.55, 1.0), foot_Rr=(58, 0, -4),
          hand_L=(1.45, -3.0, 2.75), hand_Lr=(-70, 0, -10), curl_L=(12, 20, 20), sh_R=(0, 0, 0), lid=.40)
K2 = spec(K1, pel=(-.05, -.25, 3.25), pel_r=(18, 0, 2), torso=(30, 0, 2), neck=(6, 0, 0), head=(8, 0, 0), foot_R=(-1.2, 2.2, 1.25), foot_Rr=(48, 0, -5),
          hand_R=(-3.0, -2.2, 1.6), hand_Rr=(-50, 0, 12), curl_R=(20, 24, 20), hand_L=(1.6, -2.4, 2.9), hand_Lr=(-60, 0, -8), lid=.55)
K3 = spec(K2, pel=(.25, -.75, 3.95), pel_r=(12, 0, 6), torso=(22, 0, 6), neck=(4, 0, 0), head=(6, 0, 2), foot_R=(-1.3, .7, 1.75), foot_Rr=(26, 0, -8), knee_R=(-.2, -1, .4),
          hand_R=(-3.3, -1.7, 2.5), hand_Rr=(-24, 0, 14), hand_L=(2.6, -2.2, 2.9), hand_Lr=(-26, 0, -12), lid=.65)
K4 = spec(K3, pel=(.05, -.85, 4.05), pel_r=(10, 0, -2), torso=(16, 0, -2), foot_R=(-1.35, -.75, SOLE), foot_Rr=(0, 0, -10), head=(12, 0, -2),
          hand_R=(-3.45, -1.2, 2.4), hand_L=(3.2, -1.5, 2.6), hand_Lr=(-10, 0, -10), lid=.55)
K5 = spec(K4, pel=(0, -1.0, 4.55), pel_r=(-1, 0, 0), torso=(-2, 0, 0), neck=(0, 0, 0), head=(2, 0, 0), hand_R=(-3.6, -1.0, 2.75), hand_Rr=(-4, 0, 14),
          hand_L=(3.6, -1.05, 2.8), hand_Lr=(-2, 0, -14), lid=.8)
K6 = spec(K5, pel=(0, -1.0, 4.42), pel_r=(3, 0, 0), torso=(5, 0, 0), head=(6, 0, -2), hand_R=(-3.45, -1.25, 2.55), hand_L=(3.45, -1.3, 2.6), lid=.75)

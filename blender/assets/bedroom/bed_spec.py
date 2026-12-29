"""Numbers shared by the bed, its bedding and its pillows (frame of the bed: origin on the floor in the middle, head end +Y)."""
HEAD = 1.10                                    # back of the headboard
MAT = (-1.025, 1.005); MAT_L = 2.03            # foot and head end of the mattress
MAT_LOW, TOP = 0.322, 0.605                    # underside and upper face of the mattress
RAIL_LOW, RAIL_H, RAIL_T = 0.135, 0.350, 0.050 # padded rails
FOOT_Y = -1.082                                # outer face of the foot rail
BOARD_H = 1.42                                 # top of the headboard
FOLD_Y = 0.400                                 # where the duvet is folded back
def spec(size):
    return {"king": dict(mattress=1.93, frame=2.05, channels=12, duvet=2.66), "queen": dict(mattress=1.52, frame=1.64, channels=10, duvet=2.26)}[size]

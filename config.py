"""Tunable settings for the car garage simulation.

All distances are in metres, all times in seconds.
"""

# ---------------------------------------------------------------- window ---
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_TITLE = "Car Garage Simulation - Computer Graphics Project"

# ------------------------------------------------------------ garage box ---
GARAGE_HALF_WIDTH = 10.0     # interior side walls at x = +-10
GARAGE_FRONT_Z = -2.0        # front wall, the one with the two gates
GARAGE_BACK_Z = -23.5        # back wall
GARAGE_HEIGHT = 4.2          # floor to roof

# --------------------------------------------------------- parking bays ---
AISLE_HALF_WIDTH = 4.4       # clear driving aisle in the middle of the box
SPOT_DEPTH = 5.0             # depth of one bay, measured from the aisle
SPOT_WIDTH = 2.7             # bay width along z
SPOT_FIRST_Z = -7.5          # z of the first bay
SPOT_COUNT = 5               # bays per side
SPOT_ROW_CENTRE = 6.9        # |x| of the centre of a parked car

# ------------------------------------------------------------------ gate ---
ENTRY_GATE_X = -2.0          # the entering lane
EXIT_GATE_X = 2.0            # the leaving lane
GATE_WIDTH = 3.8             # how far the boom reaches across the lane
GATE_Z = 1.0                 # where the barrier arm stands, on the forecourt
ENTRY_STOP_Z = 3.65          # an arriving car stops with its nose here
EXIT_STOP_Z = -1.65          # a leaving car stops with its nose here
GATE_ASK_DISTANCE = 9.0      # a car asks for the barrier from this far away
GATE_OPEN_ANGLE = 86.0       # the arm counts as up from this angle
GATE_CLEAR_MARGIN = 0.35     # how far past the arm the whole car must be
ARM_BLOCK_GAP = 0.06         # a car may not come closer than this to a down arm

# ------------------------------------------------------------------ road ---
ROAD_END_Z = 34.0            # cars appear / disappear here
ROAD_SPACING = 5.6           # gap between cars queued on the road
ROAD_DRAW_Z = 110.0          # the tarmac runs out this far behind the gate

# ------------------------------------------------------------------- car ---
CAR_LENGTH = 4.2
CAR_WIDTH = 1.9
CAR_HEIGHT = 1.45
CAR_WHEEL_RADIUS = 0.34

CAR_ROAD_SPEED = 6.0         # m/s outside
CAR_LOT_SPEED = 3.8          # m/s inside the garage
CAR_PARK_SPEED = 2.4         # m/s while turning into a bay
CAR_REVERSE_SPEED = 1.8      # m/s while backing out of a bay
CAR_ACCEL = 4.0              # m/s^2
CAR_BRAKE = 6.0              # m/s^2
CAR_TURN_RATE = 50.0         # degrees per second, the steering limit
PARK_ARC_RADIUS = 3.8        # radius of the quarter circle into a bay
EXIT_ARC_RADIUS = 2.4        # radius of the arc while backing out

# ------------------------------------------------------- collision safety ---
CAR_MARGIN = 0.30            # clear space kept between two cars at all times
CAR_LOOKAHEAD = 1.2          # how many seconds of its own path a car checks
CAR_SLOW_GAP = 2.5           # extra room in front where it starts easing off
CAR_STOP_MARGIN = 0.15       # room it keeps when it has to stop behind a car
CAR_ARRIVE_DISTANCE = 0.12   # how close to the last waypoint it counts as there

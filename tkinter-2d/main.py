import tkinter as tk
import math

# Window Settings
WIDTH = 1000
HEIGHT = 650

root = tk.Tk()
root.title("Car Garage Simulation")
root.geometry(f"{WIDTH}x{HEIGHT}")
root.resizable(False, False)

# Colors
BG = "#202938"
ROAD = "#424D5C"
GARAGE = "#303D4D"
WHITE = "#FFFFFF"
YELLOW = "#F4C542"
GREEN = "#35B779"
RED = "#E05252"
BLUE = "#438BD5"

MOVE_STEP = 10
MOVE_DELAY = 15

ENTRY_STEP = 15
ENTRY_DELAY = 15

canvas = tk.Canvas(
    root,
    width=WIDTH,
    height=HEIGHT,
    bg=BG,
    highlightthickness=0
)
canvas.pack()



def draw_slot(x, y, number):
    slot_color = RED if parking_slots[number] else GREEN

    canvas.create_rectangle(
        x, y, x + 90, y + 125,
        fill=slot_color,
        outline=WHITE,
        width=2,
        tags="garage"
    )

    canvas.create_text(
        x + 45, y + 62,
        text=f"P{number}",
        fill=WHITE,
        font=("Arial", 15, "bold"),
        tags="garage"
    )


def draw_car(x, y, angle=0, scale=1.0, car_tag="active_car"):

    canvas.delete(car_tag)

    rad = math.radians(angle)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    def draw_shape(points, fill, outline=WHITE):
        coords = []

        for px, py in points:

            # Scaling Transformation
            sx = px * scale
            sy = py * scale

            # Rotation Transformation
            rx = sx * cos_a - sy * sin_a
            ry = sx * sin_a + sy * cos_a

            # Translation to Screen Position
            coords.extend([x + rx, y + ry])

        canvas.create_polygon(
            coords,
            fill=fill,
            outline=outline,
            width=2,
            tags=("car", car_tag,)
        )

    # Wheels
    for wx in [-30, 25]:
        for wy in [-23, 13]:
            draw_shape([
                (wx, wy),
                (wx + 18, wy),
                (wx + 18, wy + 10),
                (wx, wy + 10)
            ], "#111820", "#111820")

    # Main Body
    draw_shape([
        (-55, 0), (-50, -18),
        (25, -18), (45, -12),
        (53, 0), (45, 12),
        (25, 18), (-50, 18)
    ], "#438BD5")

    # Front Window
    draw_shape([
        (8, -14), (30, -10),
        (37, 0), (30, 10), (8, 14)
    ], "#A9D9ED")

    # Rear Window
    draw_shape([
        (-38, -12), (-20, -14),
        (-20, 14), (-38, 12)
    ], "#A9D9ED")

    # Front Lights
    draw_shape([
        (43, -10), (49, -10),
        (49, -5), (43, -5)
    ], YELLOW, YELLOW)

    draw_shape([
        (43, 5), (49, 5),
        (49, 10), (43, 10)
    ], YELLOW, YELLOW)


def draw_garage():

    canvas.delete("garage")
    # Header
    canvas.create_rectangle(
        0, 0, WIDTH, 70,
        fill="#172130",
        outline="",
        tags="garage"
    )

    canvas.create_text(
        30, 35,
        text="CAR GARAGE SIMULATION",
        fill=WHITE,
        anchor="w",
        font=("Arial", 20, "bold"),
        tags="garage"
    )

    # Garage Background
    canvas.create_rectangle(
        30, 85, 730, 610,
        fill=GARAGE,
        outline=WHITE,
        width=2,
        tags="garage"
    )

    # Main Road
    canvas.create_rectangle(
        45, 255, 715, 435,
        fill=ROAD,
        outline="",
        tags="garage"
    )

    # Road Center Lines
    for x in range(65, 700, 70):
        canvas.create_line(
            x, 345, x + 35, 345,
            fill=YELLOW,
            width=3,
            tags="garage"
        )

    # Top Parking Slots
    for i in range(6):
        draw_slot(65 + i * 105, 105, i + 1)

    # Bottom Parking Slots
    for i in range(6):
        draw_slot(65 + i * 105, 475, i + 7)

    # Entrance
    canvas.create_text(
        620, 285,
        text="ENTRANCE",
        fill=GREEN,
        font=("Arial", 12, "bold"),
        tags="garage"
    )

    canvas.create_line(
        700, 315, 610, 315,
        fill=GREEN,
        width=4,
        arrow=tk.LAST
    )

    # Exit
    canvas.create_text(
        620, 380,
        text="EXIT",
        fill=RED,
        font=("Arial", 12, "bold"),
        tags="garage"
    )

    canvas.create_line(
        610, 405, 700, 405,
        fill=RED,
        width=4,
        arrow=tk.LAST
    )


def draw_information():

    # Information Panel
    canvas.create_rectangle(
        755, 85, 980, 640,
        fill="#172130",
        outline=WHITE,
        width=2,
        tags="information"
    )

    canvas.create_text(
        867, 125,
        text="GARAGE STATUS",
        fill=YELLOW,
        font=("Arial", 16, "bold"),
        tags="information"
    )

    canvas.create_text(
        867, 210,
        text="Total Spaces",
        fill=WHITE,
        font=("Arial", 13),
        tags="information"
    )

    canvas.create_text(
        867, 245,
        text="12",
        fill=BLUE,
        font=("Arial", 25, "bold"),
        tags="information"
    )

    canvas.create_text(
        867, 310,
        text="Occupied",
        fill=WHITE,
        font=("Arial", 13),
        tags="information"
    )

    canvas.create_text(
        867, 345,
        text="0",
        fill=RED,
        font=("Arial", 25, "bold"),
        tags="status_info"
    )

    canvas.create_text(
        867, 410,
        text="Available",
        fill=WHITE,
        font=("Arial", 13),
        tags="information"
    )

    canvas.create_text(
        867, 445,
        text="12",
        fill=GREEN,
        font=("Arial", 25, "bold"),
        tags="status_info"
    )

    canvas.create_text(
        867, 175,
        text="SYSTEM READY",
        fill=GREEN,
        font=("Arial", 12, "bold"),
        tags="system_message"
    )

def update_information():

    canvas.delete("status_info")

    canvas.create_text(
        867, 345,
        text=str(occupied_count),
        fill=RED,
        font=("Arial", 25, "bold"),
        tags="status_info"
    )

    canvas.create_text(
        867, 445,
        text=str(available_count),
        fill=GREEN,
        font=("Arial", 25, "bold"),
        tags="status_info"
    )


def show_system_message(message, color=GREEN):
    canvas.delete("system_message")

    canvas.create_text(
        867, 175,
        text=message,
        fill=color,
        font=("Arial", 12, "bold"),
        tags="system_message"
    )


# Car Position
car_x = 690
car_y = 345
car_angle = 180
car_scale = 0.8
parked = False
moving = False
current_slot = None
target_x = 0
target_y = 0

# Parking Slots Status
parking_slots = {
    i: False for i in range(1, 13)
}
parked_cars = {}
next_slot = 1
occupied_count = 0
available_count = 12


def find_available_slot():
    for slot_number in range(1, 13):
        if not parking_slots[slot_number]:
            return slot_number

    return None


def get_slot_position(slot_number):
    x = 110 + ((slot_number - 1) % 6) * 105

    if slot_number <= 6:
        y = 167.5
    else:
        y = 537.5

    return x, y

def animate_translation(target_x):

    global car_x, car_y, moving

    if car_x == target_x:
        moving = False
        return

    # Translation Transformation
    Tx = 5 if target_x > car_x else -5
    Ty = 0

    new_x = car_x + Tx
    new_y = car_y + Ty

    car_x = new_x
    car_y = new_y

    draw_car(car_x, car_y, car_angle, car_scale)

    root.after(
        MOVE_DELAY,
        lambda: animate_translation(target_x)
    )


def start_translation(target_x):

    global moving

    if moving:
        return

    if car_x == target_x:
        return

    moving = True
    animate_translation(target_x)


def park_car():
    global moving, car_angle
    global current_slot, target_x, target_y

    if moving or parked:
       return

    current_slot = find_available_slot()

    if current_slot is None:
     show_system_message("GARAGE FULL!", RED)
     return

    target_x, target_y = get_slot_position(current_slot)

    moving = True
    car_angle = 180

    draw_car(car_x, car_y, car_angle, car_scale)

    print("Selected Parking Slot:", current_slot)

    move_to_parking_position()


def move_to_parking_position():
    global car_x, car_angle

    if car_x != target_x:

        if car_x > target_x:
            car_x = max(target_x, car_x - ENTRY_STEP)
        else:
            car_x = min(target_x, car_x + ENTRY_STEP)

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(ENTRY_DELAY, move_to_parking_position)

    else:

        if target_y < car_y:
            car_angle = 270
        else:
            car_angle = 90

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(300, move_into_slot)


def move_into_slot():
    global car_y, moving, parked
    global occupied_count, available_count
    global car_x, car_y, car_angle, moving, parked

    if car_y != target_y:

        if car_y > target_y:
            car_y = max(target_y, car_y - ENTRY_STEP)
        else:
            car_y = min(target_y, car_y + ENTRY_STEP)

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(ENTRY_DELAY, move_into_slot)

    else:
        parked_cars[current_slot] = (
            car_x, car_y, car_angle, car_scale
        )

        parking_slots[current_slot] = True
        occupied_count += 1
        available_count -= 1

        # Redraw garage first
        draw_garage()
        update_information()

        # Draw all parked cars again
        for slot, data in parked_cars.items():
            x, y, angle, scale = data
            draw_car(x, y, angle, scale, f"parked_{slot}")

        # Prepare next car at entrance
        car_x = 690
        car_y = 345
        car_angle = 180

        draw_car(car_x, car_y, car_angle, car_scale)

        parked = False
        moving = False


def exit_car():
    global moving, occupied_count, available_count
    global current_slot, car_x, car_y, car_angle, car_scale

    if moving:
        return

    if not parked_cars:
       show_system_message("NO CARS IN GARAGE!", RED)
       return

    # Get the last parked car
    current_slot = next(reversed(parked_cars))

    car_x, car_y, car_angle, car_scale = parked_cars.pop(current_slot)

    parking_slots[current_slot] = False
    occupied_count -= 1
    available_count += 1

    moving = True

    draw_garage()
    update_information()

    # Redraw remaining parked cars
    for slot, data in parked_cars.items():
        x, y, angle, scale = data
        draw_car(x, y, angle, scale, f"parked_{slot}")

    draw_car(car_x, car_y, car_angle, car_scale)

    move_out_of_slot()

def move_out_of_slot():
    global car_y, car_angle

    if car_y != 345:

        if car_y < 345:
            car_y = min(345, car_y + MOVE_STEP)
        else:
            car_y = max(345, car_y - MOVE_STEP)

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(MOVE_DELAY, move_out_of_slot)

    else:

        car_angle = 0

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(300, move_to_exit)

def move_to_exit():
    global car_x, car_y, car_angle, moving, current_slot

    if car_x < 690:

        car_x = min(690, car_x + MOVE_STEP)

        draw_car(car_x, car_y, car_angle, car_scale)

        root.after(MOVE_DELAY, move_to_exit)

    else:
        moving = False
        current_slot = None

        car_x = 690
        car_y = 345
        car_angle = 180

        draw_car(car_x, car_y, car_angle, car_scale)

def rotate_car():

    global car_angle

    if moving or parked:
        return

    # Rotate by 90 degrees
    car_angle = (car_angle + 90) % 360

    draw_car(car_x, car_y, car_angle, car_scale)


def scale_car(factor):

    global car_scale

    if moving or parked:
        return

    new_scale = car_scale * factor

    # Keep Scaling Within Limits
    if 0.5 <= new_scale <= 1.0:

        car_scale = new_scale

        draw_car(
            car_x,
            car_y,
            car_angle,
            car_scale
        )


# Draw Project
draw_garage()
draw_information()
draw_car(car_x, car_y, car_angle, car_scale)

# Enter Button
enter_button = tk.Button(
    root,
    text="ENTER",
    bg="#35B779",
    fg="white",
    font=("Arial", 11, "bold"),
    command=park_car
)

# Exit Button
exit_button = tk.Button(
    root,
    text="EXIT",
    bg="#E05252",
    fg="white",
    font=("Arial", 11, "bold"),
    command=exit_car
)

canvas.create_window(
    867, 500,
    window=enter_button,
    width=145,
    height=35
)

canvas.create_window(
    867, 540,
    window=exit_button,
    width=145,
    height=35
)

# Rotate Button
rotate_button = tk.Button(
    root,
    text="ROTATE 90",
    bg="#438BD5",
    fg="white",
    font=("Arial", 11, "bold"),
    command=rotate_car
)

canvas.create_window(
    867, 580,
    window=rotate_button,
    width=145,
    height=35
)


# Scale Up Button
scale_up_button = tk.Button(
    root,
    text="SCALE +",
    bg="#35B779",
    fg="white",
    font=("Arial", 10, "bold"),
    command=lambda: scale_car(1.2)
)

# Scale Down Button
scale_down_button = tk.Button(
    root,
    text="SCALE -",
    bg="#E05252",
    fg="white",
    font=("Arial", 10, "bold"),
    command=lambda: scale_car(0.8)
)

canvas.create_window(
    820, 620,
    window=scale_up_button,
    width=85,
    height=30
)

canvas.create_window(
    915, 620,
    window=scale_down_button,
    width=85,
    height=30
)

root.mainloop()
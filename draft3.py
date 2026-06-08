'''
DP4 - Team 21
Draft 3 - 03/26/2025

- All program logic implemented
    - Distance readings and average calculation
    - Device state determination and output
    - Gesture detection to determine position of handles
    - Step count, direction calculation
        (placeholders for radius and heights, values will
         be adjusted based on testing later)
    - Motor activation
    - Button input check for fully lowering handles

Altered code:
- Changed get_time_int function into get_steps, since stepper
  motor is controlled by step count rather than time
- Fixed motor control
'''

from sensor_library import *
from gpiozero import Buzzer
import time
import sys
from adafruit_motorkit import MotorKit, stepper

#create objects for sensors and actuators
sensor = Distance_Sensor()
buzzer = Buzzer(14)
# button = Button(1)
kit = MotorKit()
###insert correct pin #s when circuitry is completed

#obtains distance data from sensor, converts to cm, and adds to distances list (keeps distance list to 10 elements)
def get_dist(distances):
    distance = sensor.distance() / 10

    distances.append(distance)

    if len(distances) > 10:
        distances.pop(0)

    return distances

#calculates rolling average of distances and adds to average distances list (keeps list to 50 elements)
def get_dist_avg(distances, avg_distances):
    if len(distances) > 0:
        avg_distance = sum(distances) / len(distances)
    else:
        avg_distance = 0

    avg_distances.append(avg_distance)

    if len(avg_distances) > 50:
        avg_distances.pop(0)

    return avg_distances

#determines state of device between idle (0), calibrating (1), and active (2) based on last 50 average distances
def get_state(avg_distances, state, reached):
    if len(avg_distances) > 0:
        if avg_distances[-1] < 150:
            state = 0
            
        if state == 0:
            if avg_distances[-1] >= 150:
                state = 0
            else:
                state = 1

        elif state == 1:
            avg = sum(avg_distances) / len(avg_distances)
            
            for avg_dist in avg_distances:
                if abs(avg_dist - avg) > 5:
                    state = 1
                    break
                else:
                    state = 2
                    reached = False

        elif state == 2:
            if reached:
                state = 0
                reached = False
            else:
                state = 2
                
    return state, reached

#activates buzzer if device is in calibrating state
def output_state(state):
    if state == 1:
        buzzer.on()
        time.sleep(0.2)
        buzzer.off()

#determines final position based on change in average distance
def get_final_pos(avg_distances, state, pos_f):
    if state == 2:
        delta = 0
        for i in range(1, len(avg_distances)):
            delta += avg_distances[i] - avg_distances[i-1]

        if delta > 3:
            pos_f = 3
        elif delta < -3:
            pos_f = 1
        else:
            pos_f = 2
        
    return pos_f

#determines time interval for which motor should run to reach final height
def get_steps(pos_c, pos_f):
    step_angle = 1.8
    radius = 4
    dist0 = 20
    dist1 = 15
    
    steps0 = dist0 / (step_angle * radius)
    steps1 = dist1 / (step_angle * radius)
    steps = 0
    
    if pos_c == pos_f:
        return steps

    else:
        if pos_c == 0 or pos_f == 0:
            steps += steps0
            steps += steps1 * (abs(pos_f - pos_c) - 1)
        else:
            steps += steps1 * abs(pos_f - pos_c)

    return steps

#determins direction in which motor should rotate to reach final height
def get_direction(pos_c, pos_f):
    if pos_c > pos_f:
        direction = -1
    else:
        direction = 1
    
    return direction

#activates motors for specified step count, updates positions and reached variable
def run_motors(steps, pos_c, pos_f, reached, direction):
    if direction == 1:
        for i in range(steps):
            kit.stepper1.onestep(style=stepper.DOUBLE)
            kit.stepper2.onestep(style=stepper.DOUBLE)
            time.sleep(0.01)
    elif direction == -1:
        for i in range(steps):
            kit.stepper1.onestep(direction=stepper.BACKWARD, style=stepper.DOUBLE)
            kit.stepper2.onestep(direction=stepper.BACKWARD, style=stepper.DOUBLE)
            time.sleep(0.01)
            
    reached = True
    pos_c = pos_f

    return reached, pos_c

#checks button input for fully lowering handles
def check_button(pos_f):
    if button.is_pressed:
        pos_f = 0

    return pos_f
    
def main():
    #initiate variables
    distances = []
    avg_distances = []
    state = 0
    reached = False
    pos_current = 0
    pos_final = 0
    counter = 0

    while True:
        try:
            #call all functions
            distances = get_dist(distances)
            avg_distances = get_dist_avg(distances, avg_distances)
            state, reached = get_state(avg_distances, state, reached)
            output_state(state)
            pos_final = get_final_pos(avg_distances, state, pos_final)
            steps = get_steps(pos_current, pos_final)
            direction = get_direction(pos_current, pos_final)
            reached, pos_current = run_motors(steps, pos_current, pos_final, reached, direction)
            #pos_final = check_button(pos_final)
            buzzer.off()

            counter += 1

            if counter % 30 == 0:
                print(state, reached, pos_current, pos_final)

        except KeyboardInterrupt:
            #turn off actuators in case of keyboard interrupt
            buzzer.off()
            kit.motor1.throttle = 0
            kit.motor2.throttle = 0
            sys.exit(0)
            break
buzzer.off()

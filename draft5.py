'''
DP4 - Team 21
Draft 5 - 03/27/2025

- All program logic implemented
    - Distance readings and average calculation
    - Device state determination and output
    - Gesture detection to determine position of handles
    - Step count, direction calculation
        (placeholders for radius and heights, values will be adjusted based
        on testing later)
    - Motor activation
    - Button input check for fully lowering handles

Altered code:
- Changed buzzer code so that it activates for the duration of the
  detection period
'''

from sensor_library import *
from gpiozero import Buzzer, Button
import time
import sys
from adafruit_motorkit import MotorKit
from adafruit_motor import stepper

#create objects for sensors and actuators
sensor = Distance_Sensor()
buzzer = Buzzer(18)
button = Button(23)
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

    if len(avg_distances) > 30:
        avg_distances.pop(0)

    return avg_distances

#determines state of device between idle (0), calibrating (1), and active (2) based on last 50 average distances
#activates buzzer when device is active, turns it off otherwise
def get_state(avg_distances, state, reached, active_time):
    if len(avg_distances) > 0:
        if avg_distances[-1] > 150:
            state = 0
            buzzer.off()
            
        if state == 0:
            buzzer.off()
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
                    active_time = time.time()
                    reached = False

        elif state == 2:
            if reached:
                buzzer.off()
                state = 0
                reached = False
                active_time = 0
                time.sleep(1)
            else:
                state = 2
                buzzer.on()
                
    return state, reached, active_time

#determines final position based on change in average distance
def get_final_pos(avg_distances, state, pos_f, active_time):
    if state == 2 and time.time() - active_time > 1.5:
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
    dist0 = 200
    dist1 = 150
    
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

    steps = int(steps)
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
    buzzer.off()
    if direction == 1:
        for i in range(steps):
            kit.stepper1.onestep(style=stepper.DOUBLE)
            kit.stepper2.onestep(style=stepper.DOUBLE)
            time.sleep(0.01)
            print("moved :D")
    elif direction == -1:
        for i in range(steps):
            kit.stepper1.onestep(direction=stepper.BACKWARD, style=stepper.DOUBLE)
            kit.stepper2.onestep(direction=stepper.BACKWARD, style=stepper.DOUBLE)
            print("moved :D")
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
    active_time = 0

    while True:
        try:
            #call all functions
            distances = get_dist(distances)
            avg_distances = get_dist_avg(distances, avg_distances)
            state, reached, active_time = get_state(avg_distances, state, reached, active_time)
            pos_final = get_final_pos(avg_distances, state, pos_final, active_time)
            steps = get_steps(pos_current, pos_final)
            direction = get_direction(pos_current, pos_final)

            if pos_current != pos_final:
                reached, pos_current = run_motors(steps, pos_current, pos_final, reached, direction)
                
            pos_final = check_button(pos_final)

            counter += 1

            if counter % 10 == 0:
                print(state, reached, pos_current, pos_final)

        except KeyboardInterrupt:
            #turn off actuators in case of keyboard interrupt
            buzzer.off()
            sys.exit(0)
            break
main()

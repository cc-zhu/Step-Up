from adafruit_motorkit import MotorKit
import board
import time

kit = MotorKit(i2c=board.I2C())

for i in range(200):
    kit.stepper1.onestep()

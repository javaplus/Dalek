from machine import Pin, PWM
import utime
from dcmotor import DCMotor

class MotorController:
    MAX_SPEED = 65535  # Hard limit (duty_u16 scale; kept for game-mode compatibility)
    MIN_SPEED = 10000
    SPIN_LOCK_TIME = 2.5

    def __init__(self):
        # A max speed that can be changed based on game mode or other factors
        self.max_speed = self.MAX_SPEED
        self.trim_factor = 0

        # PWM enable pins for each motor
        left_ena = PWM(Pin(6))
        left_ena.freq(1000)
        right_ena = PWM(Pin(2))
        right_ena.freq(1000)

        self.right_motor = DCMotor(Pin(4, Pin.OUT), Pin(3, Pin.OUT), left_ena)
        self.left_motor = DCMotor(Pin(7, Pin.OUT), Pin(8, Pin.OUT), right_ena)

    def setMaxSpeed(self, speed):
        self.max_speed = speed

    def setTrim(self, trim):
        self.trim_factor = trim

    def _to_pct(self, duty):
        """Convert a duty_u16 value (0-65535) to a DCMotor speed percentage (0-100)."""
        return max(0, min(100, int(duty * 100 // 65535)))

    ### x values turn and y values are for forward and reverse
    def move(self, x: float, y: float):
        """Move the car using arcade drive mixing.

        Combines throttle (y) and steering (x) into per-motor speeds so that
        arc turns and spin turns both work correctly without stalling a motor.
        """
        # Arcade drive mixing: left and right get opposite steer contributions
        left = y + x
        right = y - x

        # Normalize so neither side exceeds the -1..1 range (diagonal joystick)
        scale = max(abs(left), abs(right), 1.0)
        left /= scale
        right /= scale

        # Apply trim to compensate for motor drift during straight driving
        if y != 0 and self.trim_factor != 0:
            trim = abs(self.trim_factor) * 0.05
            if self.trim_factor > 0:
                left *= (1.0 - trim)
            else:
                right *= (1.0 - trim)

        self._apply_motor(self.left_motor, left)
        self._apply_motor(self.right_motor, right)

    def _apply_motor(self, motor, value: float):
        """Drive a motor with a signed -1..1 value. Positive=forward, negative=backward."""
        if value > 0:
            duty = int(self.MIN_SPEED + value * (self.max_speed - self.MIN_SPEED))
            motor.forward(self._to_pct(duty))
        elif value < 0:
            duty = int(self.MIN_SPEED + abs(value) * (self.max_speed - self.MIN_SPEED))
            motor.backwards(self._to_pct(duty))
        else:
            motor.stop()

    ### Execute a spinning maneuver and block until complete.
    def spin_lock(self):
        print("in Spin lock")
        self.stop()
        self.left_motor.forward(100)
        utime.sleep(self.SPIN_LOCK_TIME)

    def stop(self):
        """Stop all motors."""
        self.left_motor.stop()
        self.right_motor.stop()


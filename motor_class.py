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

        self.right_motor = DCMotor(Pin(3, Pin.OUT), Pin(4, Pin.OUT), left_ena)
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
        """Move the car based on x and y values."""
        speed = int(self.MIN_SPEED + ((abs(x) + abs(y)) * (self.max_speed - self.MIN_SPEED)))
        if speed > self.MAX_SPEED:
            speed = self.MAX_SPEED

        left_speed = speed
        right_speed = speed
        if y > 0 or y < 0:  # moving forward or backwards — apply trim
            trim_adjusted_speed = speed - (speed * (abs(self.trim_factor) * .05))
            speed_diff = speed - trim_adjusted_speed
            left_speed = int(trim_adjusted_speed if (self.trim_factor > 0) else (trim_adjusted_speed + speed_diff))
            right_speed = int(trim_adjusted_speed if (self.trim_factor < 0) else (trim_adjusted_speed + speed_diff))

        # Determine direction for each motor, matching the original PWM-pin conditions.
        # When both fwd and bwd conditions are true the motor brakes (stop).
        left_fwd = (x > 0 or y > 0)
        left_bwd = (x < 0 or y < 0)
        if left_fwd and not left_bwd:
            self.left_motor.forward(self._to_pct(left_speed))
        elif left_bwd and not left_fwd:
            self.left_motor.backwards(self._to_pct(left_speed))
        else:
            self.left_motor.stop()

        right_fwd = (x < 0 or y > 0)
        right_bwd = (x > 0 or y < 0)
        if right_fwd and not right_bwd:
            self.right_motor.forward(self._to_pct(right_speed))
        elif right_bwd and not right_fwd:
            self.right_motor.backwards(self._to_pct(right_speed))
        else:
            self.right_motor.stop()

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


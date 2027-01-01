from machine import Pin, PWM
import asyncio

# ── Tune these constants as needed ───────────────────────────────────────────
SERVO_PIN       = 26    # GP26
SERVO_CENTER_US = 1500  # µs — neutral/centre (1500 µs is standard)
SERVO_MIN_US    = 900   # µs — full clockwise limit   (HS-425BB spec: 900 µs)
SERVO_MAX_US    = 2100  # µs — full counter-clockwise limit (HS-425BB spec: 2100 µs)
SERVO_FREQ      = 50    # Hz — standard RC hobby servo frequency
MAX_PAN_DEG     = 45    # hard limit — servo must never move more than ±45° from centre
PAN_ANGLE_DEG   = 15    # degrees of pan applied at full lateral input (±1.0)
SWEEP_ANGLE_DEG = 15    # degrees swept each side during a fire sweep
SMOOTH_STEP_DEG = 2     # degrees moved per smoothing tick (lower = smoother)
SMOOTH_STEP_MS  = 20    # milliseconds between smoothing ticks
# ─────────────────────────────────────────────────────────────────────────────

_US_PER_DEG = (SERVO_MAX_US - SERVO_MIN_US) / 180.0


class ServoController:
    """Controls a single hobby servo with smooth movement and a fire sweep."""

    def __init__(self):
        self._pwm = PWM(Pin(SERVO_PIN))
        self._pwm.freq(SERVO_FREQ)
        self._current_deg = 0.0   # current offset from centre; + = right
        self._target_deg  = 0.0
        self._write(0.0)

    def _write(self, offset_deg):
        """Write an angle offset directly to the PWM output (no smoothing)."""
        us   = SERVO_CENTER_US + offset_deg * _US_PER_DEG
        us   = max(SERVO_MIN_US, min(SERVO_MAX_US, us))
        duty = int(us * 65535 // 20000)
        self._pwm.duty_u16(duty)

    def set_target(self, offset_deg):
        """Set a target angle offset (degrees from centre; + = right).
        Clamped to ±MAX_PAN_DEG. Actual movement is applied gradually by run()."""
        self._target_deg = max(-MAX_PAN_DEG, min(MAX_PAN_DEG, offset_deg))

    def pan_for_movement(self, x):
        """Pan proportional to a normalised lateral input (-1.0 to +1.0).
        A full-right input pans PAN_ANGLE_DEG to the right, and vice versa."""
        self.set_target(x * PAN_ANGLE_DEG)

    def center(self):
        """Return the servo to the neutral centre position."""
        self.set_target(0)

    async def sweep(self):
        """Fire sweep coroutine: pan left → right → centre."""
        step_s = SMOOTH_STEP_MS / 1000.0
        for angle in (-SWEEP_ANGLE_DEG, SWEEP_ANGLE_DEG, 0):
            self._target_deg = angle
            # wait until the background run() task reaches this waypoint
            while abs(self._current_deg - angle) > 0.5:
                await asyncio.sleep(step_s)

    async def run(self):
        """Background task — smoothly move the servo towards _target_deg each tick."""
        step_s = SMOOTH_STEP_MS / 1000.0
        while True:
            diff = self._target_deg - self._current_deg
            if abs(diff) > 0.1:
                step = min(abs(diff), SMOOTH_STEP_DEG) * (1 if diff > 0 else -1)
                self._current_deg += step
                self._write(self._current_deg)
            await asyncio.sleep(step_s)

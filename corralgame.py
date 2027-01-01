import asyncio
from basegame import BaseGame

# --- Tune these during testing ---
CORRAL_MOVE_SPEED = 0.90          # Motor power, 0.0–1.0  (0.90 = 90 %)
CORRAL_TURN_SPEED = 1.0
CORRAL_MOVE_DURATION = 1   # Seconds to run the motors after each hit
CORRAL_TURN_DURATION = .5   # Seconds to run the motors after each hit

class CorralGame(BaseGame):
    """Corral mode — other robots herd this robot using IR hits.

    Hit direction → response:
        front  → move backward
        rear   → move forward
        left   → pivot right
        right  → pivot left
    """

    def setup(self):
        self.rgb.color = (255, 255, 255)  # orange: easy to see on the field
        self.laser.turnOff()
        self.motor_controller.stop()

    def onDirectionalHit(self, direction):
        print(f"Corral: hit from {direction}")
        if direction == 'rear':
            asyncio.create_task(self._move(0, -CORRAL_MOVE_SPEED, (0, 0, 255)))      # blue
        elif direction == 'front':
            asyncio.create_task(self._move(0, CORRAL_MOVE_SPEED, (0, 255, 0)))       # green
        elif direction == 'right':
            asyncio.create_task(self._move(-CORRAL_TURN_SPEED, 0, (255, 0, 0)))      # red
        elif direction == 'left':
            asyncio.create_task(self._move(CORRAL_TURN_SPEED, 0, (255, 155, 0)))     # yellow

    def onFire(self):
        if self.servo:
            asyncio.create_task(self.servo.sweep())

    async def _move(self, x, y, color):
        self.rgb.color = color
        if self.servo:
            self.servo.pan_for_movement(x)   # pan in the direction of movement
        self.motor_controller.move(x, y)
        if x != 0 and y == 0:
            await asyncio.sleep(CORRAL_TURN_DURATION)
        else:
            await asyncio.sleep(CORRAL_MOVE_DURATION)
        self.motor_controller.stop()
        if self.servo:
            self.servo.center()              # return to neutral after move
        self.rgb.color = (255, 255, 255)      # back to white

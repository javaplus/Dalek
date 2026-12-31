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
        self.rgb.color = (255, 165, 0)  # orange: easy to see on the field
        self.laser.turnOff()
        self.motor_controller.stop()

    def onHit(self):
        # Brief red flash on any hit so the driver can see the robot was struck.
        asyncio.create_task(self._flash_hit())

    def onDirectionalHit(self, direction):
        print(f"Corral: hit from {direction}")
        if direction == 'rear':
            # Pushed from behind — move forward
            asyncio.create_task(self._move(0, -CORRAL_MOVE_SPEED))
        elif direction == 'front':
            # Pushed from the front — move backward
            asyncio.create_task(self._move(0, CORRAL_MOVE_SPEED))
        elif direction == 'right':
            # Hit on the right side — pivot left (x negative = steer left)
            asyncio.create_task(self._move(-CORRAL_TURN_SPEED, 0))
        elif direction == 'left':
            # Hit on the left side — pivot right (x positive = steer right)
            asyncio.create_task(self._move(CORRAL_TURN_SPEED, 0))

    async def _move(self, x, y):
        self.motor_controller.move(x, y)
        if x != 0 and y == 0:
            await asyncio.sleep(CORRAL_TURN_DURATION)
        else:
            await asyncio.sleep(CORRAL_MOVE_DURATION)
        self.motor_controller.stop()

    async def _flash_hit(self):
        self.rgb.color = (255, 0, 0)        # red while hit
        await asyncio.sleep(0.3)
        self.rgb.color = (255, 165, 0)      # back to orange

from motor_class import MotorController

class BaseGame:
    # Constructor gets motor_controller and rgb
    def __init__(self, motor_controller, rgb, laser, buzzer):
        self.motor_controller = motor_controller
        self.rgb = rgb
        self.laser = laser
        self.buzzer = buzzer


    ## Implement Setup (initialize rgbs and motor status)
    def setup(self):
        pass

    ## implement on Hit.
    def onHit(self):
       pass
   
    ## implement on Fire.
    def onFire(self):
       pass

    ## implement on Directional Hit — called with the sensor that was struck.
    ## direction is one of: 'front', 'left', 'right', 'rear'
    def onDirectionalHit(self, direction):
        pass
    

    
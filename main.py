import aioble
import bluetooth
import asyncio
import struct
from sys import exit
import utime
from picozero import RGBLED
from machine import Pin, PWM
from ir_rx.nec import NEC_8
from hitevent import HitEvent
# Import the MotorController class
from motor_class import MotorController
from basicgame import BasicGame
from virusgame import VirusGame
from discogame import DiscoGame
from wtfgame import WTFGame
from buzzer import Buzzer
from fireevent import FireEvent
from irlaser import IRLaser
from drivegame import DriveGame
from corralgame import CorralGame
from servo_controller import ServoController, PAN_ANGLE_DEG


# After being hit you are immune for 2 seconds
HIT_DEBOUNCE_TIME = 2000
EYE_PWM_PIN = 19
EYE_PWM_FREQ = 1000
EYE_MIN_DUTY = 1000  # low end of 16-bit duty cycle
EYE_MAX_DUTY = 65535  # 100% of 16-bit duty cycle
EYE_DUTY_STEP = 1024
EYE_STEP_DELAY_S = 0.03

# IR hit flags and received values — written in NEC callbacks (soft ISR),
# read and cleared in the read_ir_receiver() async task.
_front_ir_hit = False
_left_ir_hit  = False
_right_ir_hit = False
_rear_ir_hit  = False
_ir_addr = 0
_ir_data = 0

def ir_callback_front(data, addr, ctrl):
    global _front_ir_hit, _ir_addr, _ir_data
    if data >= 0:
        _ir_addr = addr
        _ir_data = data
        _front_ir_hit = True

def ir_callback_left(data, addr, ctrl):
    global _left_ir_hit, _ir_addr, _ir_data
    if data >= 0:
        _ir_addr = addr
        _ir_data = data
        _left_ir_hit = True

def ir_callback_right(data, addr, ctrl):
    global _right_ir_hit, _ir_addr, _ir_data
    if data >= 0:
        _ir_addr = addr
        _ir_data = data
        _right_ir_hit = True

def ir_callback_rear(data, addr, ctrl):
    global _rear_ir_hit, _ir_addr, _ir_data
    if data >= 0:
        _ir_addr = addr
        _ir_data = data
        _rear_ir_hit = True

# IR receivers (TSOP38238) — begin listening immediately
# Front: pin 28 (original), Left: pin 9, Right: pin 10, Rear: pin 11
ir_front = NEC_8(Pin(28, Pin.IN), ir_callback_front)
ir_left  = NEC_8(Pin(9,  Pin.IN), ir_callback_left)
ir_right = NEC_8(Pin(10, Pin.IN), ir_callback_right)
ir_rear  = NEC_8(Pin(11, Pin.IN), ir_callback_rear)

# RGB  status lights for indicating advertising, connected, and commands recieved.
rgb = RGBLED(red = 12, green = 21, blue = 20)

# ROVER_NAME needs to be a unique name for your rover.  It will be the advertised bluetooth device name
ROVER_NAME = "Dalek"

# SHARK_ID is the unique 8-bit numeric ID (0–255) for this rover.
# It is transmitted as the NEC address and data payload when firing.
SHARK_ID = 42

laser = IRLaser(16, ROVER_NAME, SHARK_ID)

# Bluetooth parameters
BLE_NAME = f"{ROVER_NAME}"  # You can dynamically change this if you want unique names
BLE_SVC_UUID = bluetooth.UUID(0x181A)  # Environmental Sensing Service
BLE_CHARACTERISTIC_UUID = bluetooth.UUID(0x2A6E)  # Temperature
BLE_APPEARANCE = 0x0300  # Thermometer
BLE_ADVERTISING_INTERVAL = 2000

# Buzzer on pin 15
buzzer = Buzzer(15)

# Instantiate the motor controller
motor_controller = MotorController()

# Instantiate the servo controller (GP26, smooth pan & fire sweep)
servo_controller = ServoController()

# Instantiate the HitEvent so it can be fired when hit:
hitevent = HitEvent()
# Directional hit event — carries which sensor was struck ('front','left','right','rear')
directional_hitevent = HitEvent()

# Instantiate the FireEvent so it can be emmitted when fire button is pressed:
fireevent = FireEvent()
eye_pwm = PWM(Pin(EYE_PWM_PIN))
eye_pwm.freq(EYE_PWM_FREQ)


## to select the game mode
def setGameMode(gamemode, motor_controller, rgb, laser, buzzer, servo=None):
        if gamemode == "virus":
            print("Virus mode")
            return VirusGame(motor_controller, rgb, laser, buzzer)
        elif gamemode == "disco":
            print("Disco mode")
            return DiscoGame(motor_controller, rgb, laser, buzzer)
        elif gamemode == "hungry":
            print("Disco mode")
            # Return Hungry game impl
        elif gamemode == "wtf":
            print("WTF mode")
            return CorralGame(motor_controller, rgb, laser, buzzer, servo)
        elif gamemode == "corral":
            print("Corral mode")
            return CorralGame(motor_controller, rgb, laser, buzzer, servo)
        else:
            print("Default mode")
            return DriveGame(motor_controller, rgb, laser, buzzer, servo)
    
def initializeGame(gamemode):
    global hitevent
    global directional_hitevent
    global laser
    global buzzer
    global fireevent
    
    # reset events to remove previous subscribers
    hitevent.reset()
    directional_hitevent.reset()
    fireevent.reset()
    
    # get the game
    game = setGameMode(gamemode, motor_controller, rgb, laser, buzzer, servo_controller)

    # setup game
    game.setup()

    ## Set the method to be called when events fire
    hitevent.subscribe(game.onHit)
    directional_hitevent.subscribe(game.onDirectionalHit)
    fireevent.subscribe(game.onFire)



### Polls the IR hit flags set by callbacks and fires both hitevent and
### directional_hitevent when a valid NEC signal is received, with debounce protection.
async def read_ir_receiver():
    global _front_ir_hit, _left_ir_hit, _right_ir_hit, _rear_ir_hit
    hit_debounce_counter = utime.ticks_ms()
    print("IR receiver listening")
    while True:
        hit_direction = None
        if _front_ir_hit:
            _front_ir_hit = False
            hit_direction = 'front'
        elif _left_ir_hit:
            _left_ir_hit = False
            hit_direction = 'left'
        elif _right_ir_hit:
            _right_ir_hit = False
            hit_direction = 'right'
        elif _rear_ir_hit:
            _rear_ir_hit = False
            hit_direction = 'rear'

        if hit_direction is not None:
            print(f"IR hit! direction:{hit_direction} shark_id:{_ir_addr} data:{_ir_data}")
            current_time = utime.ticks_ms()
            time_passed = utime.ticks_diff(current_time, hit_debounce_counter)
            if time_passed > HIT_DEBOUNCE_TIME:
                hitevent.fire()
                directional_hitevent.fire(hit_direction)
                hit_debounce_counter = utime.ticks_ms()
            else:
                print("no fire event because of debounce")

        await asyncio.sleep(0.01)  # Yield control to other tasks

async def pulse_eye():
    duty = EYE_MIN_DUTY
    step = EYE_DUTY_STEP
    eye_pwm.duty_u16(duty)

    try:
        while True:
            eye_pwm.duty_u16(duty)
            duty += step
            if duty >= EYE_MAX_DUTY:
                duty = EYE_MAX_DUTY
                step = -EYE_DUTY_STEP
            elif duty <= EYE_MIN_DUTY:
                duty = EYE_MIN_DUTY
                step = EYE_DUTY_STEP
            await asyncio.sleep(EYE_STEP_DELAY_S)
    finally:
        eye_pwm.duty_u16(0)
        eye_pwm.deinit()

    
async def execute_command(command_with_data, characteristic):
    """ Control the remote control car based on the command received """
    
    if ':' in command_with_data:
        command, command_data = command_with_data.split(':', 1)
    else:
        command = command_with_data
        command_data = ""
    
    print(f"Received command:{command}     data:{command_data}")

    if command == "move":
        move_directions = command_data.split(',')
        if len(move_directions) >= 2:
            x_val = float(move_directions[0])
            y_val = float(move_directions[1])
            motor_controller.move(x_val, y_val)
            servo_controller.pan_for_movement(x_val)
        else:            
            print(f"Invalid move command {move_directions}")
    elif command == "rgb":
        print(f"Setting RGB to {command_data}")
        rgb.color = tuple(map(int, command_data.split(',')))
    elif command == "stop":
        motor_controller.stop()
        servo_controller.center()
    elif command == "game": ## TODO: change to whatever the game mode command is
        gamemode = command_data
        print("game mode = " + str(gamemode))
        initializeGame(gamemode)
    elif command == "fire":
        print("Fire dee lazzers!!")
        fireevent.fire()
    elif command == "calibrate":
        print("Calibrate command ignored — photoresistor replaced by IR receiver")
    elif command == "sensitivity":
        print("Sensitivity command ignored — photoresistor replaced by IR receiver")
    elif command == "trim":
        print("Set Trim!!")
        motor_controller.setTrim(int(command_data))
    else:
        print("Unknown command")
        response_message = "Unknown command received."
        await characteristic.write(response_message.encode('utf-8'))
        
async def receive_data_task(characteristic):
    """ Receive data from the connected device """
    print("Waiting for commands...")
    while True:
        try:
            connection, data = await characteristic.written()
            if data:
                command = data.decode('utf-8')
                await execute_command(command, characteristic)
        except asyncio.TimeoutError:
            print("Timeout waiting for data.")
            break
        except Exception as e:
            print(f"Error receiving data: {e}")
            

async def advertise_n_wait_for_connect():
    """ Run the peripheral mode """
    # Set up the Bluetooth service and characteristic
    ble_service = aioble.Service(BLE_SVC_UUID)
    characteristic = aioble.Characteristic(
        ble_service,
        BLE_CHARACTERISTIC_UUID,
        read=True,
        notify=True,
        write=True,
        capture=True,
    )
    aioble.register_services(ble_service)

    print(f"{BLE_NAME} starting to advertise")
    global rgb
    while True:
        # advertising on, blink blue
        rgb.blink(colors=[(0, 0, 255),(0, 0, 0)])
        async with await aioble.advertise(
            BLE_ADVERTISING_INTERVAL,
            name=BLE_NAME,
            services=[BLE_SVC_UUID],
            appearance=BLE_APPEARANCE) as connection: # type: ignore
            print(f"{BLE_NAME} connected to another device: {connection.device}")
            
            # Initialize game after connected - MODIFY THIS TO THE GAME MODE YOU WANT TO LAUNCH default
            initializeGame("default")
            tasks = [
                asyncio.create_task(receive_data_task(characteristic)),
            ]
            await asyncio.gather(*tasks)
            print(f"{ROVER_NAME} disconnected")
            break

async def main():
    global rgb
    global laser

    # Power on, turn red
    rgb.color = (255, 0, 0)
    # stop all motor activity
    motor_controller.stop()
    
    """ Main function """
    while True:        
        tasks = [
            asyncio.create_task(advertise_n_wait_for_connect()),
            asyncio.create_task(read_ir_receiver()),
            asyncio.create_task(pulse_eye()),
            asyncio.create_task(servo_controller.run()),
        ]
        await asyncio.gather(*tasks)

print("About to execute main")
asyncio.run(main())


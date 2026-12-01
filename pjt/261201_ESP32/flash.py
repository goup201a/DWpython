from machine import Pin, PWM
import  time

levels = [0, 0.1, 0.3, 0.6, 0.9]
index = 0
was_pressed = False
current = 0

led = PWM(Pin(4), freq=20000, duty=0)
button = Pin(0, Pin.IN, Pin.PULL_UP)


def button_control() :
    global was_pressed, index
    if button.value() == 0:
        if was_pressed == False:
            index = index + 1
            if index > 4:
                index = 0
                
    if button.value() == 0:
        was_pressed = True
    else:
        was_pressed = False
    return index
            
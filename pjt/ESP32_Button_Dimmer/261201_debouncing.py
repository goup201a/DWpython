from machine import Pin, PWM
import  time

DEBOUNCE_MS = 70


levels = [0, 0.1, 0.3, 0.6, 0.9]
index = 0
was_pressed = False
current = 0

led = PWM(Pin(4), freq=20000, duty=0)
button = Pin(0, Pin.IN, Pin.PULL_UP)

raw_last = button.value()
stable = 1
since = time.ticks_ms()


def debounce_control(now):
    global raw_last, stable, since
    
    raw = button.value()
    
    if raw != raw_last:
        raw_last = raw
        since = now
        
    elif time.ticks_diff(now, since) >= DEBOUNCE_MS:
            stable = raw
            
    return stableticks_ms
    

def button_control() :
    global was_pressed, index
    stable_value = debounce_control(time.ticks_ms())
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
    
    
def get_ratio(index):
    ratio = levels[index]
    return ratio


def duty_control(ratio):
    duty = int(ratio * 1023)
    return duty
  
  
def ramp_control(now, target):
    if now < target:
        now = now + 1
    elif now > target:
        now = now - 1
    return now


while True:
    target = duty_control(get_ratio(button_control()))
    current = ramp_control(current, target)
    led.duty(current)
    time.sleep_ms(1)

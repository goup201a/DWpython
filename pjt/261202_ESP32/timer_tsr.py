from machine import Pin, PWM, Timer
import time

DEBOUNCE_MS = 20

levels = [0, 0.1, 0.3, 0.6, 0.9]
index = 0
was_pressed = False
current = 0; #지금 실제로 보내는 밝기 값 (0~1023)
target = 0#버튼으로 정한 목표 밝기 값 (0~1023)
raw_last = 1
stable = 1# 안정적인 버튼 값: 1=땜, 0=눌림
since = 0

led = Pin(4, Pin.OUT, value = 0)
pwm = PWM(led, freq = 2000, duty = 0)
red = Pin(33, Pin.OUT, value=1)#빨간 LED: 0이 커짐
button = Pin(0, Pin.IN, Pin.PULL_UP)

#인터럽트가 세우는 깃발과 기준 카운터
flag_1ms = False#인터럽트가 1ms마다 올린다
base_cnt = 0#인터럽트가 세는 ms. 1000이 되면 0으로 되돌린


def timer_irs(t):
    global flag_1ms, base_cnt
    flag_1ms = True
    base_cnt += 1
    if base_cnt >= 1000:
        base_cnt = 0
        #깃발만 세우고 바로 빠져 나간다
        
    
def get_ratio(index) -> float:
    ratio = levels[index]
    return ratio


def duty_control(ratio) -> int:
    duty = int(ratio*1023)
    return duty


def ramp_control(now ,target) -> int:
    if now < target:
        now = now + 1
    elif now > target:
        now = now -1
    return now


def debounce_control(now) -> int:
    global raw_last, stable, since
    raw = button.value()
    if raw != raw_last:
        raw_last = raw
        since = now
    elif time.ticks_diff(now ,since) >= DEBOUNCE_MS:
        stable = raw
    return stable


def task_button():
    global index, was_pressed, target
    stable_value = debounce_control(time.ticks_ms())
    if stable_value == 0 and was_pressed == False :  #인정된 눌림 순서
        index = index +1
        if index >= len(levels):
            index = 0
        target = duty_control(get_ratio(index))#목표만 정한다. 밝기는 1ms마다 천천히 간
    was_pressed = stable_value == 0
    
    
def task_ramp():
    global current
    current = ramp_control(current, target)
    pwm.duty(current)
  
  
def task_red_blink():
    red.value(1-red.value())
   
   
def task_status():
    print("단계", index, "목표 밝기", target)
    
    
def ext_timer_1ms():
    task_ramp()
    
    
def ext_timer_10ms():
    task_button()
    
    
def ext_timer_100ms():
    task_red_blink()#미션: 100을 200으로 바꾸면 빨간 LED 깜빡임이 어떻게 달라질까?


def ext_timer_500ms():
    task_status()#미션: 500을 1000으로 바꾸면 출력 간격이 어떻게 달라질까?


def extention_timers():
    ext_timer_1ms()
    if base_cnt % 10 == 0:
        ext_timer_10ms()
    if base_cnt % 100 == 0:
        ext_timer_100ms()
    if base_cnt % 500 == 0:
        ext_timer_500ms()
        

#[강사 확인: Timer(0), 1ms 주기, 콜백 지원
tmr = Timer(0)
tmr.init(period=1, mode=Timer.PERIODIC, callback=timer_irs)

try:
    while True :
        #깃발을 먼저 내리고 일을 한다
        if flag_1ms:
            flag_1ms = False
            extention_timers()
except KeyboardInterrupt:
    tmr.deinit()
    pwm.duty(0)
    red.value(1)
    print("정지")
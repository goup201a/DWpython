# led_button_wifi.py  (버튼 골격 유지 + Wi-Fi 웹 버튼 추가)
# 실제 버튼을 누르거나, 브라우저의 "다음 단계" 를 누르면 같은 일이 일어난다: 단계가 한 칸 올라간다.
# 버튼 골격(디바운스, 눌림 순간, 타이머 1ms·10ms·100ms·500ms)은 버튼 전용 코드와 같다.
# SSID·PASSWORD 는 202호(준비실) 값입니다. 학생 배포본에서는 이 값을 지웁니다.
# (미검증: WIN202 에서 실행 확인 전)
from machine import Pin, PWM, Timer
import network
import socket
import time

# Wi-Fi 정보 (202호)
SSID = "DW2F2G"
PASSWORD = "00110055"

DEBOUNCE_MS = 20

levels = [0, 0.1, 0.3, 0.6, 0.9]
index = 0
was_pressed = False
current = 0     # 지금 실제로 보내는 밝기 값 (0~1023)
target = 0      # 버튼으로 정한 목표 밝기 값 (0~1023)
raw_last = 1
stable = 1      # 안정적인 버튼 값: 1=뗌, 0=눌림
since = 0
web_pressed = False   # 웹 "다음 단계" 요청이 왔는지 (버튼과 같은 일을 한다)

led = Pin(4, Pin.OUT, value=0)
pwm = PWM(led, freq=2000, duty=0)
red = Pin(33, Pin.OUT, value=1)      # 빨간 LED: 0이 켜짐
button = Pin(0, Pin.IN, Pin.PULL_UP)

# 인터럽트가 세우는 깃발과 기준 카운터
flag_1ms = False    # 인터럽트가 1ms마다 올린다
base_cnt = 0        # 인터럽트가 세는 ms. 1000이 되면 0으로 되돌린다


def timer_isr(t):
    global flag_1ms, base_cnt
    flag_1ms = True
    base_cnt += 1
    if base_cnt >= 1000:
        base_cnt = 0
    # 깃발만 세우고 바로 빠져 나간다


def get_ratio(index) -> float:
    ratio = levels[index]
    return ratio


def duty_control(ratio) -> int:
    duty = int(ratio * 1023)
    return duty


def ramp_control(now, target) -> int:
    if now < target:
        now = now + 1
    elif now > target:
        now = now - 1
    return now


def debounce_control(now) -> int:
    global raw_last, stable, since
    raw = button.value()
    if raw != raw_last:
        raw_last = raw
        since = now
    elif time.ticks_diff(now, since) >= DEBOUNCE_MS:
        stable = raw
    return stable


def connect_wifi():
    """Wi-Fi 에 접속하고 보드 주소를 돌려준다"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    while not wlan.isconnected():
        time.sleep(0.5)
    return wlan.ifconfig()[0]


def start_server():
    """웹 서버를 열고 돌려준다. 요청이 없어도 멈추지 않게 바로 돌아오도록 설정한다"""
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)   # 다시 실행해도 포트 80 을 쓸 수 있게
    s.bind(("0.0.0.0", 80))
    s.listen(1)
    s.setblocking(False)                                       # 요청이 없으면 기다리지 않는다
    return s


def make_page(message):
    return ("HTTP/1.0 200 OK\r\n"
            "Content-Type: text/html; charset=utf-8\r\n\r\n"
            "<html><body><h1>" + message + "</h1>"
            "<p><a href='/next'>다음 단계</a></p>"
            "</body></html>")


def task_web():
    """웹 요청이 왔는지 본다. 없으면 그냥 돌아온다"""
    global web_pressed
    try:
        conn, addr = server.accept()
    except OSError:                      # 아직 요청이 없다
        return
    try:
        request = conn.recv(512).decode()
        parts = request.split(" ")
        path = parts[1] if len(parts) > 1 else "/"
        if path.startswith("/next"):
            web_pressed = True           # 버튼을 누른 것과 같은 일을 하도록 표시만 한다
            message = "다음 단계 요청 받음"
        else:
            message = "현재 단계 " + str(index)
        conn.send(make_page(message))
    finally:
        conn.close()


def task_button():
    global index, was_pressed, target, web_pressed
    stable_value = debounce_control(time.ticks_ms())
    if (stable_value == 0 and was_pressed == False) or web_pressed:   # 버튼 눌림 순간 또는 웹 요청
        web_pressed = False
        index = index + 1
        if index >= len(levels):
            index = 0
        target = duty_control(get_ratio(index))      # 목표만 정한다. 밝기는 1ms마다 천천히 간다
    was_pressed = stable_value == 0


def task_ramp():
    global current
    current = ramp_control(current, target)
    pwm.duty(current)


def task_red_blink():
    red.value(1 - red.value())


def task_status():
    print("단계", index, "목표 밝기", target)


def ext_timer_1ms():
    task_ramp()


def ext_timer_10ms():
    task_web()
    task_button()


def ext_timer_100ms():
    task_red_blink()    # 미션: 100을 200으로 바꾸면 빨간 LED 깜빡임이 어떻게 달라질까?


def ext_timer_500ms():
    task_status()       # 미션: 500을 1000으로 바꾸면 출력 간격이 어떻게 달라질까?
    
def extention_timers():
    ext_timer_1ms()
    if base_cnt % 10 == 0:
        ext_timer_10ms()
    if base_cnt % 100 == 0:
        ext_timer_100ms()
    if base_cnt % 500 == 0:
        ext_timer_500ms()


ip = connect_wifi()
print("접속 주소: http://" + ip)
server = start_server()

tmr = Timer(0)
tmr.init(period=1, mode=Timer.PERIODIC, callback=timer_isr)

try:
    while True:
        # 깃발을 먼저 내리고 일을 한다
        if flag_1ms:
            flag_1ms = False
            extention_timers()
except KeyboardInterrupt:
    tmr.deinit()
    server.close()
    pwm.duty(0)
    red.value(1)
    print("정지")

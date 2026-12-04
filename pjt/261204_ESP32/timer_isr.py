from machine import Pin, PWM, Timer  # 핀, 밝기 조절, 타이머 도구 가져오기
import time                         # 시간 관련 도구 가져오기

DEBOUNCE_MS = 20  # 버튼 신호 인정 기준 시간(ms)

levels = [0, 0.1, 0.3, 0.6, 0.9]  # 밝기 비율 목록

index = 0            # 현재 밝기 단계
was_pressed = False  # 이전에 버튼이 눌렸는지 여부
current = 0          # 현재 밝기
target = 0           # 목표 밝기

raw_last = 1  # 이전에 읽은 버튼 신호
stable = 1    # 검증을 마친 버튼 신호
since = 0     # 버튼 신호가 바뀐 시각

led = Pin(4, Pin.OUT, value=0)        # 밝기 조절용 LED 설정
pwm = PWM(led, freq=20000, duty=0)   # PWM 주파수 및 초기 밝기 설정
red = Pin(33, Pin.OUT, value=1)      # 빨간 LED 설정(초기 꺼짐)
button = Pin(0, Pin.IN, Pin.PULL_UP) # 버튼 설정(누르면 0)

flag_1ms = False    # 작업 실행을 알리는 깃발
base_cnt = 0        # 타이머 호출 횟수
blink_period = 100  # 빨간 LED 상태 전환 주기(ms)


# 1. 타이머 인터럽트 함수
def timer_isr(t):                # 타이머가 1ms마다 호출
    global flag_1ms, base_cnt    # 전역 변수 사용 및 변경
    flag_1ms = True              # 깃발 꽂기
    base_cnt += 1                # 카운터 1 증가

    if base_cnt >= 1000:         # 카운터가 1000 이상이면
        base_cnt = 0             # 카운터 초기화


# 2. 밝기 비율 반환 함수
def get_ratio(index) -> float:   # 밝기 단계 전달받기
    ratio = levels[index]        # 해당 단계의 밝기 비율 가져오기
    return ratio                 # 밝기 비율 반환


# 3. 밝기 비율 변환 함수
def duty_control(ratio) -> int:  # 밝기 비율 전달받기
    duty = int(ratio * 1023)     # 비율을 정수 밝기 값으로 변환
    return duty                  # 변환된 밝기 값 반환


# 4. 밝기를 한 칸씩 조절하는 함수
def ramp_control(now, target) -> int:
    if now < target:             # 현재 밝기가 목표보다 낮으면
        now = now + 1            # 밝기 1 증가
    elif now > target:           # 현재 밝기가 목표보다 높으면
        now = now - 1            # 밝기 1 감소
    return now                   # 변경된 밝기 반환


# 5. 디바운싱 함수
def debounce_control(now) -> int:   # 현재 틱 값 전달받기
    global raw_last, stable, since  # 전역 변수 사용 및 변경
    raw = button.value()            # 현재 버튼 신호 읽기

    if raw != raw_last:             # 이전 신호와 다르면
        raw_last = raw              # 새로운 신호 기록
        since = now                 # 신호가 바뀐 시각 기록

    elif time.ticks_diff(now, since) >= DEBOUNCE_MS:
        stable = raw                # 20ms 이상 유지되면 신호 인정

    return stable                   # 인정된 버튼 신호 반환


# 6. 버튼 처리 함수
def task_button():
    global index, was_pressed, target

    stable_value = debounce_control(time.ticks_ms())  # 검증된 버튼 신호 받기

    if stable_value == 0 and was_pressed == False:     # 새롭게 버튼을 눌렀다면
        index = index + 1                             # 밝기 단계 1 증가

        if index >= len(levels):                      # 목록의 범위를 벗어나면
            index = 0                                 # 처음 단계로 돌아가기

        target = duty_control(get_ratio(index))       # 목표 밝기 계산 및 저장

    was_pressed = stable_value == 0                   # 현재 눌림 여부 기억


# 7. LED 밝기 적용 함수
def task_ramp():
    global current                            # 전역 밝기 변수 사용

    current = ramp_control(current, target)   # 목표 밝기 쪽으로 한 칸 이동
    pwm.duty(current)                         # 실제 LED에 밝기 적용


# 8. 빨간 LED 깜빡임 함수
def task_blink():
    red.value(1 - red.value())  # LED 상태 반전(0 → 1, 1 → 0)


# 9. 시간대별 작업 함수
def ext_timer_1ms():
    task_ramp()    # LED 밝기 조절


def ext_timer_10ms():
    task_button()  # 버튼 입력 검사


def ext_timer_100ms():
    task_blink()   # 빨간 LED 상태 반전


# 10. 실행할 작업을 결정하는 함수
def extention_timers():
    ext_timer_1ms()                     # 매번 밝기 조절 함수 호출

    if base_cnt % 10 == 0:              # 카운터가 10의 배수라면
        ext_timer_10ms()                # 버튼 검사 함수 호출

    if base_cnt % blink_period == 0:    # 카운터가 깜빡임 주기의 배수라면
        ext_timer_100ms()               # 빨간 LED 반전 함수 호출


# 11. 타이머 생성 및 작동 시작
tmr = Timer(0)  # 0번 타이머 객체 생성

tmr.init(period=1, mode=Timer.PERIODIC, callback=timer_isr)
# period   : 1ms 주기로 실행
# mode     : 반복 실행 모드
# callback : 타이머가 자동으로 호출할 함수


# 12. 메인 반복문
try:                            # 예외 처리를 준비하고 실행
    while True:                 # 무한 반복
        if flag_1ms:            # 깃발이 True라면
            flag_1ms = False    # 깃발 뽑기
            extention_timers()  # 시간대에 맞는 작업 실행


# 13. 프로그램 종료 처리
except KeyboardInterrupt:  # 키보드 인터럽트로 중단되면
    tmr.deinit()           # 타이머 작동 중지
    pwm.duty(0)            # 밝기 조절용 LED 끄기
    red.value(1)           # 빨간 LED 끄기
    print("정지")          # 종료 메시지 출력
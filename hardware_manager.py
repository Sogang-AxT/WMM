"""Reconfigurable local USB bridge. Connection changes only on the intro screen."""
import threading
import sys
import time
from serial_hardware import SerialHardware

ROLES = ('P1','P2','FX')

class HardwareManager:
    def __init__(self):
        self.current = None
        self.screen = None
        self.lock = threading.RLock()
        self.busy = False
        self.closed = False
        self.notes = []
        self.scene = 'intro'

    def run(self, screen): self.screen = screen

    def list_ports(self):
        try:
            from serial.tools import list_ports
        except ImportError:
            return {'ports': [], 'error': 'pyserial 미설치: START_WMM.command 또는 START_WMM.bat를 다시 실행하세요.'}
        devices = list(list_ports.comports())
        if sys.platform == 'darwin':
            # Prefer outgoing callout devices; tty aliases can block or duplicate a board.
            devices = [p for p in devices if p.device.startswith('/dev/cu.')]
            devices = [p for p in devices if 'bluetooth' not in p.device.lower() and 'debug-console' not in p.device.lower()]
        rows = []
        for p in devices:
            usb = bool(p.vid is not None or 'USB' in (p.hwid or '').upper() or 'USB' in (p.description or '').upper())
            if sys.platform == 'darwin':
                name = p.device.lower()
                usb = usb or any(part in name for part in ('usbserial', 'usbmodem', 'wchusbserial', 'slab_usbtouart', 'cp210', 'ch340', 'ch910'))
            rows.append(dict(port=p.device, description=p.description or '', usb=usb))
        return {'ports': rows}

    def status(self):
        with self.lock:
            cur = self.current
            return {'mode':'hardware' if cur else 'screen', 'busy':self.busy, 'notes':self.notes[:], 'scene':self.scene,
                    'boards':cur.status() if cur else [dict(role=r,port=None,state='unconfigured',error=None,last=None,count=0) for r in ROLES]}

    def configure(self, mode, ports=None):
        with self.lock:
            if self.closed or self.busy: raise ValueError('이미 연결 작업 중입니다.')
            if self.scene != 'intro': raise ValueError('인트로 화면에서만 연결을 변경할 수 있습니다.')
            if mode not in ('auto','manual','disconnect'): raise ValueError('Invalid mode')
            if mode != 'disconnect':
                listing = self.list_ports()
                if listing.get('error'): raise ValueError(listing['error'])
                allowed = {p['port'] for p in listing['ports']}
                if mode == 'auto':
                    auto = [p['port'] for p in listing['ports'] if p['usb']]
                    if not auto: raise ValueError('USB 시리얼 포트가 없습니다. 새로고침 후 수동 선택하세요.')
                    ports = {}
                else:
                    auto = None
                    if not isinstance(ports,dict) or any(r not in ROLES or v not in allowed for r,v in ports.items()): raise ValueError('목록에 있는 시리얼 포트만 선택하세요.')
                    if not ports or len(set(ports.values())) != len(ports): raise ValueError('서로 다른 시리얼 포트를 선택하세요.')
            else: auto = None
            self.busy = True
            self.notes = []
            old, self.current = self.current, None
        try:
            if old:
                old.close()
                for t in old.threads: t.join(timeout=1)
            if mode == 'disconnect': return
            cur = SerialHardware(ports, allow_partial=True, auto_ports=auto)
            with self.lock:
                if self.closed: cur.close(); return
                self.current = cur
                self.notes = cur.scan_errors[:]
                cur.run(self.screen)
                cur.send('RESET')
        finally:
            with self.lock: self.busy = False

    def test_device(self, role, action, value=None):
        with self.lock:
            if self.closed or self.busy:
                raise ValueError('연결 작업 중이거나 종료된 상태입니다.')
            if role in ('P1', 'P2') and action == 'key':
                if self.scene not in ('intro', 'birthdays') or type(value) is not int or not 0 <= value <= 9:
                    raise ValueError('인트로 또는 생년월일 화면에서 숫자를 입력하세요.')
                line = f'KEY {role[-1]} {value}'
            else:
                if role in ('P1', 'P2') and action == 'keys':
                    command = 'KEYS'
                elif role == 'FX' and self.scene == 'intro':
                    if action == 'servo' and (value is None or (type(value) is int and value in (27, 14))):
                        # Legacy FX firmware accepts the bare command for GPIO 27.
                        command = 'SERVO_TEST 14' if value == 14 else 'SERVO_TEST'
                    elif action in ('A', 'B') and type(value) is int and 0 <= value <= 150:
                        command = f'LED_TEST {action} {value}'
                    elif action == 'off':
                        command = 'LED_OFF'
                    else:
                        raise ValueError('잘못된 FX 요청입니다.')
                else:
                    raise ValueError('FX 테스트는 인트로에서만 가능합니다.')
                if not self.current or not any(b['role'] == role and b['state'] == 'connected'
                                               for b in self.current.status()):
                    raise ValueError(f'{role} 보드 연결을 확인하세요.')
                self.current.send_test(role, command)
                return f'{role} 전송 · {command} (최근 RX에서 응답 확인)'
        # Desktop callbacks may synchronously call back into the manager.
        self.screen.controller_event(line)
        return f'가상 입력 · {line}'

    def start_game(self, start):
        with self.lock:
            if self.busy: raise ValueError('보드 연결 중에는 시작할 수 없습니다.')
            start()
            self.scene = 'opening'

    def set_scene(self,name):
        with self.lock: self.scene=name

    def send(self,command):
        with self.lock:
            if self.current and not self.busy: self.current.send(command)

    def wait_charge(self):
        with self.lock: cur=self.current
        if cur: return cur.wait_charge()
        time.sleep(6.5)
        return False

    def close(self):
        with self.lock:
            self.closed=True
            if self.current: self.current.close()
            self.current=None

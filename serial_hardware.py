"""USB serial bridge for the three ESP32 boards."""
import re
import threading
import time

class SerialHardware:
    def __init__(self, ports, allow_partial=False, auto_ports=None):
        import serial
        if len(set(v.upper() for v in ports.values())) != len(ports):
            raise ValueError("Each board needs a different serial port")
        self.ports = {}
        self.stop = threading.Event()
        self.ready = threading.Event()
        self.lock = threading.Lock()
        self.threads = []
        self.charge_ok = threading.Event()
        self.screen = None
        self.status_lock = threading.Lock()
        self.state = {role: {"port": ports.get(role), "verified": False,
                      "seen": None, "error": None, "last": None, "count": 0}
                      for role in ("P1", "P2", "FX")}
        self.scan_errors = []
        for role, name in ([(None, name) for name in auto_ports] if auto_ports is not None else ports.items()):
            port = None
            try:
                port = serial.Serial(name, 115200, timeout=0.1, write_timeout=0.5)
                time.sleep(1.5)
                port.reset_input_buffer()
                port.write(b"WHO\n")
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    line = port.readline().decode("ascii", errors="ignore").strip()
                    if line.startswith("ROLE "):
                        actual = line[5:]
                        if actual not in self.state or (role is not None and actual != role):
                            raise RuntimeError(f"{name}: expected {role or 'P1/P2/FX'}, got {line}")
                        if actual in self.ports:
                            raise RuntimeError(f"{name}: duplicate board {actual}")
                        role = actual
                        with self.status_lock: self.state[role]["port"] = name
                        break
                else:
                    raise RuntimeError(f"{name}: ROLE response missing ({role})")
                self.ports[role] = port
                self.mark_role(role)
                print(f"Connected {role}: {name}", flush=True)
                if auto_ports is not None and len(self.ports) == 3: break
            except Exception as exc:
                if auto_ports is not None: self.scan_errors.append(f"{name}: {exc}")
                elif role is not None: self.mark_error(role, str(exc))
                if port is not None:
                    try: port.close()
                    except Exception: pass
                print(f"Connection failed {role}: {exc}", flush=True)
                if not allow_partial:
                    self.close()
                    raise

    def mark_role(self, role):
        with self.status_lock:
            self.state[role].update(verified=True, seen=time.monotonic(), error=None)

    def mark_error(self, role, error):
        with self.status_lock:
            self.state[role].update(verified=False, error=str(error))

    def record(self, role, line):
        with self.status_lock:
            item = self.state[role]
            item.update(last=line[:200], count=item['count'] + 1)

    def status(self):
        now = time.monotonic()
        with self.status_lock:
            rows = []
            for role, item in self.state.items():
                connected = bool(item['verified'] and item['seen'] is not None and now-item['seen'] < 7)
                state = 'connected' if connected else 'unresponsive' if item['verified'] else 'error' if item['error'] else 'unconfigured'
                rows.append(dict(role=role, port=item['port'], state=state,
                                 error=item['error'], last=item['last'], count=item['count']))
            return rows

    def heartbeat(self):
        while not self.stop.wait(2):
            for role, port in self.ports.items():
                try:
                    with self.lock:
                        port.write(b"WHO\n")
                except Exception as exc:
                    self.mark_error(role, str(exc))

    def send_test(self, role, command):
        data = (command + "\n").encode("ascii")
        with self.lock:
            if self.ports[role].write(data) != len(data):
                raise IOError('테스트 명령 전송 실패')

    def send(self, command):
        if command == "RESET":
            self.charge_ok.clear()
            self.ready.set()
        port = self.ports.get("FX")
        if port:
            try:
                with self.lock:
                    port.write((command + "\n").encode("ascii"))
                print("FX >", command, flush=True)
            except Exception as exc:
                self.mark_error("FX", str(exc))
                print("FX write failed:", exc, flush=True)

    def wait_charge(self):
        if "FX" in self.ports:
            ok = self.charge_ok.wait(12)
            if not ok: print("FX charge timeout; continue video, dispense interlock remains active", flush=True)
            return ok
        time.sleep(6.5)
        return False

    def run(self, screen):
        self.screen = screen
        for role, port in self.ports.items():
            thread = threading.Thread(target=self.read, args=(role,port), daemon=True)
            self.threads.append(thread)
            thread.start()
        thread = threading.Thread(target=self.heartbeat, daemon=True)
        self.threads.append(thread)
        thread.start()

    def read(self, role, port):
        buffer = bytearray()
        while not self.stop.is_set():
            try:
                data = port.read(min(256, port.in_waiting or 1))
                if not data: continue
                buffer.extend(data)
                while b"\n" in buffer:
                    raw, _, rest = buffer.partition(b"\n")
                    buffer[:] = rest
                    line = raw.decode("ascii", errors="ignore").strip()
                    if line.startswith("ROLE "):
                        if line == "ROLE " + role: self.mark_role(role)
                        else: self.mark_error(role, "Unexpected " + line)
                        continue
                    if not line: continue
                    self.record(role, line)
                    if role == "FX":
                        if line == "EVENT CHARGE_FULL": self.charge_ok.set()
                        print("FX <", line, flush=True)
                    elif self.ready.is_set():
                        player = role[-1]
                        if re.fullmatch(rf"(?:KEY {player} [0-9]|TOUCH {player}|BIRTHDAY {player} \d{{4}}-\d{{2}}-\d{{2}})", line):
                            print(role, "<", line, flush=True)
                            self.screen.controller_event(line)
                if len(buffer) > 512: buffer.clear()
            except Exception as exc:
                if not self.stop.is_set():
                    self.mark_error(role, str(exc))
                    print(role, "read error:", exc, flush=True)
                break

    def close(self):
        self.stop.set()
        try:
            if "FX" in self.ports: self.send("RESET")
        except Exception: pass
        for port in self.ports.values():
            try: port.close()
            except Exception: pass

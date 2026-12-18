import argparse
import json

from exhibit import DummyHardware, Session
from result_repository import ANIMAL_IMAGES, ASSETS


class ExhibitAPI:
    """HTML 장면에서 받은 입력을 기존 전시 세션에 전달한다."""

    def __init__(self, birthdays=None, hardware=None):
        self._session = Session(hardware if hardware is not None else DummyHardware())
        self._birthdays = birthdays
        self._hardware = self._session.hardware

    def initial_birthdays(self):
        return self._birthdays

    def start(self):
        self._session.start()

    def confirm(self, player, birthday):
        session = self._session
        try:
            session.confirm(player, birthday)
        except ValueError:
            return {"error": "1900년부터 오늘까지의 양력 날짜를 입력하세요."}
        if session.stage != "analysis":
            return {}
        result = session.result
        animals = []
        for pillar in (result.first, result.second):
            path = ANIMAL_IMAGES[pillar]
            animals.append({"name": path.stem, "image": "../animals/" + path.name if path.is_file() else None})
        return {"player1DayPillar": result.first, "player2DayPillar": result.second,
                "score": result.score, "message": result.message, "animals": animals}

    def show_result(self):
        self._session.show_result()

    def touch(self, player):
        return self._session.touch(player)

    def frenzy_frame(self, count, energy):
        session = self._session
        if session.stage != "ending" or session.dispensed:
            return False
        if type(count) is not int or type(energy) is not int or not 0 <= count <= 150 or not 0 <= energy <= 100:
            raise ValueError("Invalid FX frame")
        if not session.frenzy_started:
            self._hardware.send("FX_START")
            session.frenzy_started = True
        self._hardware.send(f"FX_FRAME {count} {energy}")
        return True

    def frenzy_end(self):
        # No second dispense; FX owns the one-shot sequence.
        if self._session.stage == "ending":
            self._session.dispensed = True
        return True

    def hardware_scene(self, name):
        if name == "intro":
            self._hardware.send("RESET")

    def wait_charge(self):
        import time
        if hasattr(self._hardware, "wait_charge"):
            return self._hardware.wait_charge()
        time.sleep(6.5)
        return False

    def dispense(self):
        return self._session.dispense()


class DesktopAPI(ExhibitAPI):
    def hardware_test(self, role, action, value=None):
        return self._hardware.test_device(role, action, value)

    def hardware_status(self):
        return self._hardware.status()

    def hardware_ports(self):
        return self._hardware.list_ports()

    def hardware_configure(self, mode, ports):
        self._hardware.configure(mode, ports)
        return self._hardware.status()

    def start(self):
        self._hardware.start_game(super().start)

    def hardware_scene(self, name):
        self._hardware.set_scene(name)
        super().hardware_scene(name)


class ResultScreen:
    def __init__(self, birthdays=None, hardware=None):
        import webview

        height = min(920, webview.screens[0].height - 90)
        from hardware_manager import HardwareManager
        if hardware is None:
            hardware = HardwareManager()
        hardware.run(self)
        self.api = DesktopAPI(birthdays, hardware)
        self.console = None
        self.api.open_console = self.open_console
        self.window = webview.create_window(
            "WMM · 사주 궁합 머신", str(ASSETS / "index.html"),
            width=round(height*941/1671), height=height, min_size=(300, 450),
            background_color="#100a10", js_api=self.api,
        )

        self.window.events.closed += self.close_console
        self.open_console()

    def open_console(self):
        import webview

        if self.console in webview.windows:
            self.console.restore()
            self.console.show()
            return
        self.console = webview.create_window(
            "WMM · ESP32 연결 콘솔", str(ASSETS / "console.html"),
            width=440, height=660, min_size=(300, 360),
            background_color="#18181b", js_api=self.api,
        )

    def close_console(self):
        import webview

        if self.console in webview.windows:
            self.console.destroy()

    def controller_event(self, line):
        """입력 보드에서 받은 한 줄을 화면 입력과 같은 순서로 처리한다."""
        self.window.evaluate_js(f"window.exhibit.controllerEvent({json.dumps(line)}); void 0")


if __name__ == "__main__":
    import sys
    try:
        import webview
    except ModuleNotFoundError as exc:
        if sys.platform != "darwin" or exc.name != "webview":
            raise
        from browser_app import main
        main()
        raise SystemExit(0)

    parser = argparse.ArgumentParser(description="WMM 사주 궁합 머신")
    parser.add_argument("--birthdays", nargs=2, metavar=("FIRST", "SECOND"))
    parser.add_argument("--p1", help="P1 COM port, e.g. COM3")
    parser.add_argument("--p2", help="P2 COM port, e.g. COM4")
    parser.add_argument("--fx", help="FX COM port, e.g. COM5")
    args = parser.parse_args()
    ports = {k: v for k,v in (("P1",args.p1),("P2",args.p2),("FX",args.fx)) if v}
    from hardware_manager import HardwareManager
    hardware = HardwareManager()
    screen = ResultScreen(args.birthdays, hardware)
    try:
        if ports:
            hardware.configure("manual", ports)
        webview.start()
    finally:
        hardware.close()

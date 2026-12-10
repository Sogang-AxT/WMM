import argparse
import json

from exhibit import DummyHardware, Session
from result_repository import ANIMAL_IMAGES, ASSETS


class ExhibitAPI:
    """HTML 장면에서 받은 입력을 기존 전시 세션에 전달한다."""

    def __init__(self, birthdays=None, hardware=None):
        self._session = Session(hardware if hardware is not None else DummyHardware())
        self._birthdays = birthdays
        self._level = 0

    def initial_birthdays(self):
        return self._birthdays

    def start(self):
        self._session.start()
        self._level = 0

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
        self._session.touch(player)
        return self._session.stage == "gacha"

    def led(self, level):
        if self._session.stage == "gacha" and self._level < level <= 5:
            self._level = level
            self._session.hardware.send(f"LED BOTH {level}")

    def finish(self):
        if self._session.stage == "gacha":
            self._session.finish_gacha()
            self._session.hardware.send("LED BOTH 0")


class ResultScreen:
    def __init__(self, birthdays=None, hardware=None):
        import webview

        height = min(920, webview.screens[0].height - 90)
        self.window = webview.create_window(
            "WMM · 사주 궁합 머신", str(ASSETS / "index.html"),
            width=round(height*941/1671), height=height, min_size=(300, 450),
            background_color="#100a10", js_api=ExhibitAPI(birthdays, hardware),
        )

    def controller_event(self, line):
        """입력 보드에서 받은 한 줄을 화면 입력과 같은 순서로 처리한다."""
        self.window.evaluate_js(f"window.exhibit.controllerEvent({json.dumps(line)}); void 0")


if __name__ == "__main__":
    import webview

    parser = argparse.ArgumentParser(description="WMM 사주 궁합 머신")
    parser.add_argument("--birthdays", nargs=2, metavar=("FIRST", "SECOND"))
    args = parser.parse_args()
    screen = ResultScreen(args.birthdays)
    webview.start()

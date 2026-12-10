"""두 컨트롤러의 이벤트를 처리하는 전시 한 회차."""

from day_pillar import calculate_day_pillar
from result_repository import lookup_result


class DummyHardware:
    """실물 연결 시 send를 보드 전송 함수로 교체한다."""

    def send(self, command):
        self.last_command = command


class Session:
    def __init__(self, hardware):
        self.hardware = hardware
        self.stage = "intro"
        self.pillars = {}
        self.touched = set()
        self.result = None

    def start(self):
        if self.stage in ("intro", "ending"):
            self.pillars.clear()
            self.touched.clear()
            self.result = None
            self.stage = "birthdays"

    def confirm(self, player, birthday):
        if self.stage != "birthdays" or player not in (1, 2) or player in self.pillars:
            return
        self.pillars[player] = calculate_day_pillar(birthday)
        if len(self.pillars) == 2:
            self.result = lookup_result(self.pillars[1], self.pillars[2])
            self.stage = "analysis"

    def show_result(self):
        if self.stage == "analysis":
            self.stage = "result"

    def touch(self, player):
        if self.stage == "result" and player in (1, 2):
            self.touched.add(player)
            if len(self.touched) == 2:
                self.stage = "gacha"

    def finish_gacha(self):
        if self.stage == "gacha":
            self.stage = "ending"
            self.hardware.send("DISPENSE 1")

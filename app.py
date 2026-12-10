import argparse
import math
import time
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageSequence, ImageTk

from result_model import Result

ASSETS = Path(__file__).resolve().parent / "assets"
ANALYSIS_SECONDS = 4.2


SAMPLE = Result("갑자", "경오", 86, "허엇! 두 사람의 인연이 꽤 흥미롭구나.", demo=True)


class ResultScreen:
    def __init__(self, root, result=SAMPLE):
        root.title("WMM · 사주 궁합 머신")
        self.scale = min(1, (root.winfo_screenheight()-110)/1671,
                         (root.winfo_screenwidth()-40)/941)
        w, h = self.xy(941, 1671)
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=w, height=h, bg="#211326", highlightthickness=0)
        self.canvas.pack()
        with Image.open(ASSETS / "frame.png") as image:
            self.frame = ImageTk.PhotoImage(image.convert("RGBA").resize((w, h), Image.Resampling.LANCZOS))
        self.canvas.create_image(0, 0, image=self.frame, anchor="nw")
        self.badge = self.text(470, 184, "", 20)
        self.text(470, 245, "사주 · 궁합 머신", 30)
        self.heading = self.text(470, 326, "", 66)
        self.players = self.text(470, 456, "", 43)
        self.draw_elements()
        self.text(470, 1098, "상생 · 파랑       상극 · 빨강", 25)
        self.canvas.create_rectangle(*self.xy(104,1140,837,1358), fill="#30182b", outline="#ce9d53")
        self.label = self.text(470, 1181, "", 30)
        self.value = self.text(470, 1263, "", 74)
        self.canvas.create_rectangle(*self.xy(175,1323,766,1336), fill="#514051", outline="")
        self.bar = self.canvas.create_rectangle(*self.xy(175,1323,175,1336), fill="#ffc668", outline="")
        self.frames = []
        with Image.open(ASSETS / "sage.gif") as image:
            for frame in ImageSequence.Iterator(image):
                photo = ImageTk.PhotoImage(frame.convert("RGBA").resize(self.xy(222,202)))
                self.frames.append((photo, max(20, frame.info.get("duration", 100))))
        self.sage = self.canvas.create_image(*self.xy(213,1486))
        self.speech = self.text(604, 1484, "", 30, wrap=405)
        replay = tk.Button(root, text="다시 보기", command=self.replay,
                           bg="#331c30", fg="#ffe4ad", relief="flat")
        self.canvas.create_window(*self.xy(470,1608), window=replay)
        self.timer = None
        self.animate_sage(0)
        self.start(result)

    def xy(self, *values):
        return tuple(round(v*self.scale) for v in values)

    def text(self, x, y, value, size, wrap=0, color="#ffe2a4"):
        return self.canvas.create_text(*self.xy(x,y), text=value, justify="center",
            font=("맑은 고딕", -max(1,round(size*self.scale)), "bold"), fill=color,
            width=round(wrap*self.scale))

    def draw_elements(self):
        points = [(470+212*math.sin(i*math.tau/5), 801-212*math.cos(i*math.tau/5))
                  for i in range(5)]
        self.canvas.create_oval(*self.xy(200,531,740,1071), fill="#21182e", outline="#b78a47")
        for step, color in [(1,"#4cc9ef"), (2,"#ff625d")]:
            for i,(x,y) in enumerate(points):
                a,b = points[(i+step)%5]
                length = math.hypot(a-x,b-y)
                dx,dy = (a-x)/length*44,(b-y)/length*44
                self.canvas.create_line(*self.xy(x+dx,y+dy,a-dx,b-dy), fill=color,
                                        width=max(1,round(4*self.scale)), arrow=tk.LAST)
        for (x,y),name,color in zip(
                points,"토금수목화",["#916a1e","#726f83","#284b7d","#216642","#95332b"]):
            self.canvas.create_oval(*self.xy(x-44,y-44,x+44,y+44),fill=color,outline="#ffc976")
            self.text(x,y,name,39)
        self.text(470,801,"☯",68)

    def animate_sage(self, index):
        photo, delay = self.frames[index]
        self.canvas.itemconfigure(self.sage, image=photo)
        self.canvas.after(delay, self.animate_sage, (index+1)%len(self.frames))

    def start(self, result):
        if self.timer is not None:
            self.canvas.after_cancel(self.timer)
        self.result = result
        self.started = time.monotonic()
        for item, value in [(self.heading,"궁합 분석 중"), (self.label,"기운 분석 진행률"),
                            (self.badge,"테스트용 · SAMPLE" if result.demo else ""),
                            (self.players,f"{result.first}    ✦    {result.second}"),
                            (self.speech,"흠… 두 사람의 기운이 서로 만나고 있구나.")]:
            self.canvas.itemconfigure(item, text=value)
        self.tick()

    def replay(self):
        self.start(self.result)

    def tick(self):
        progress = (time.monotonic()-self.started)/ANALYSIS_SECONDS
        if progress < 1:
            percent = int(progress*100)
            text = f"{percent}%"
            self.timer = self.canvas.after(40, self.tick)
        else:
            percent = self.result.score
            text = f"{percent:g}점"
            self.canvas.itemconfigure(self.heading, text="궁합 결과")
            self.canvas.itemconfigure(self.label, text="궁합 지수")
            self.canvas.itemconfigure(self.speech, text=self.result.message)
            self.timer = None
        self.canvas.itemconfigure(self.value, text=text)
        self.canvas.coords(self.bar, *self.xy(175,1323,175+591*percent/100,1336))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WMM 사주 궁합 머신")
    parser.add_argument("--birthdays", nargs=2, metavar=("FIRST", "SECOND"),
                        help="양력 생일 두 개(YYYY-MM-DD). 생략하면 기존 샘플 실행.")
    args = parser.parse_args()
    result = SAMPLE
    if args.birthdays:
        from result_repository import result_for_birthdays
        try:
            result = result_for_birthdays(*args.birthdays)
        except (ValueError, LookupError) as exc:
            parser.exit(1, f"입력 또는 결과 오류: {exc}\n")
        except (ImportError, KeyError):
            parser.exit(1, "MariaDB 드라이버와 WMM_DB_USER/WMM_DB_PASSWORD 설정을 확인하세요.\n")
        except Exception:
            parser.exit(1, "MariaDB 조회에 실패했습니다. 서버·계정·스키마를 확인하세요.\n")
    window = tk.Tk()
    ResultScreen(window, result)
    window.mainloop()

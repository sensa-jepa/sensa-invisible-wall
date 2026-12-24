"""Local diagnostics. The controller never receives this instrumented view."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

NAVY = "#102435"
TEAL = "#007d72"
BRICK = "#bb4a29"


class Frames:
    def __init__(self, world, task, index):
        self.world = world
        self.task = task
        self.index = index
        self.path = []
        self.hands = []
        self.frames = []
        self.offset = np.array(task["bar_center"])
        self.font = ImageFont.load_default(size=14)
        self.small = ImageFont.load_default(size=12)

    def px(self, x):
        a, b = (np.asarray(x[:2]) - self.offset) * 380
        return (int(588 + a), int(154 - b))

    def dot(self, d, p, r, color, outline=None):
        x, y = p
        d.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=outline, width=2)

    def __call__(self, step, rgb, goal, done, hits):
        info = self.world.unwrapped.compute_ob_info()
        self.path.append(self.px(info["privileged/block_0_pos"]))
        self.hands.append(self.px(info["proprio/effector_pos"]))
        frame = Image.new("RGB", (716, 306), "white")
        d = ImageDraw.Draw(frame)
        for x, t in (
            (12, "Observation"),
            (246, "Goal image"),
            (480, "Overhead view  /  evaluator only"),
        ):
            d.text((x, 13), t, font=self.font, fill=NAVY)
        frame.paste(Image.fromarray(rgb), (12, 42))
        frame.paste(Image.fromarray(goal), (246, 42))
        d.rectangle((480, 42, 703, 265), fill="#f2f6f7")
        for edge in range(-2, 3):
            coord = edge * 38
            d.line([588 + coord, 42, 588 + coord, 265], fill="#dce6e8")
            d.line([480, 154 + coord, 703, 154 + coord], fill="#dce6e8")
        n = np.asarray(self.task["bar_normal"])
        n = n / np.linalg.norm(n)
        u = n * self.task["half_thick"]
        v = np.array([-n[1], n[0]]) * self.task["half_len"]
        d.polygon(
            [
                self.px(self.offset + i * u + j * v)
                for i, j in [(1, 1), (1, -1), (-1, -1), (-1, 1)]
            ],
            fill=BRICK,
        )
        self.dot(d, self.px(self.task["goal_cube_pos"]), 15, "#d1eee9", TEAL)
        if len(self.path) > 1:
            d.line(self.hands, fill="#869aaa", width=2)
            d.line(self.path, fill=TEAL, width=3)
        self.dot(d, self.hands[-1], 5, None, NAVY)
        self.dot(d, self.path[-1], 4, TEAL)
        self.dot(d, self.path[0], 3, "white", TEAL)
        d.text(
            (12, 278),
            f"Task {self.index:02d}    /    Step {step:03d}    /    Wall hits {hits}",
            fill=NAVY,
            font=self.font,
        )
        d.text(
            (335, 278),
            "Goal reached" if done else "In progress",
            font=self.font,
            fill=TEAL if done else NAVY,
        )
        for x, name, color in (
            (480, "Wall", BRICK),
            (536, "Cube", TEAL),
            (592, "Gripper", NAVY),
        ):
            d.rectangle((x, 284, x + 8, 287), fill=color)
            d.text((x + 13, 278), name, fill=color, font=self.small)
        self.frames.append(frame)

    def save(self, path):
        self.frames[0].save(
            path,
            format="WEBP",
            save_all=True,
            append_images=self.frames[1:],
            duration=[100] * (len(self.frames) - 1) + [1250],
            loop=0,
            quality=88,
            method=3,
        )

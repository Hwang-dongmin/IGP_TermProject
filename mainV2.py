import math
import pygame as pg

FPS = 60
START = pg.Vector2(120, 240)
GOAL = pg.Vector2(600, 240)
# (왼쪽, 위, 오른쪽, 아래)
WALL_LAYOUTS = [
    [(342, 120, 378, 360)],
    [(342, 120, 378, 360), (240, 120, 342, 150)],
    [(342, 120, 378, 360), (240, 120, 342, 150), (240, 330, 342, 360)],
]
RADIUS = 8.4 #플레이어 반지름


def wall_potential(point, walls):
    wall = 0.0
    for left, top, right, bottom in walls:
        # 각 벽에서 캐릭터와 가장 가까운 점 찾기, AABB활용
        if point.x < left:
            x = left
        elif point.x > right:
            x = right
        else:
            x = point.x

        if point.y < top:
            y = top
        elif point.y > bottom:
            y = bottom
        else:
            y = point.y

        distance = math.sqrt((point.x - x)**2 + (point.y - y)**2) - RADIUS
        start_distance = 18
        if 0 < distance < start_distance:
            wall += start_distance/distance - 1
    return wall


def hill_potential(point, hills):
    bumps = 0
    for center, height in hills:
        # 언덕을 쌓을 위치의 높이에서부터 언덕 쌓기 시작
        current_height = height * math.exp(-point.distance_squared_to(center) / (2 * 60 ** 2))
        bumps = max(bumps, current_height)
    return bumps


def potential(point, hills, walls):
    goal_potential = point.distance_to(GOAL) / 60
    # 지점에 따라서 wall potential의 적용 범위가 달라지지 않게 goal이랑 더하기
    return max(goal_potential + wall_potential(point, walls), hill_potential(point, hills))


def wall_touch(point, walls):
    # 벽 뚫는 경우가 있어서 추가, 이동 지점 검사 할때 사용
    for left, top, right, bottom in walls:
        if point.x < left:
            x = left
        elif point.x > right:
            x = right
        else:
            x = point.x

        if point.y < top:
            y = top
        elif point.y > bottom:
            y = bottom
        else:
            y = point.y

        if (point.x - x)**2 + (point.y - y)**2 <= RADIUS**2:
            return True
    return False


def downhill_step(point, hills, walls):
    # 중심차분 사용
    h = 0.06
    dx, dy = pg.Vector2(h, 0), pg.Vector2(0, h)
    gradient = pg.Vector2(
        potential(point + dx, hills, walls) - potential(point - dx, hills, walls),
        potential(point + dy, hills, walls) - potential(point - dy, hills, walls),
    ) / (2 * h)

    move = -gradient * 300
    if move.length() > 6:
        move.scale_to_length(6)
    # 계속 절반으로 줄여가며 시도, 20 회 이후 부터 제자리.
    current = potential(point, hills, walls)
    for _ in range(20):
        candidate = point + move
        if not wall_touch(candidate, walls) and potential(candidate, hills, walls) <= current:
            return candidate
        move *= 0.5
    return point


def add_hill(point, hills, walls):
    base = wall_potential(point, walls) + hill_potential(point, hills)
    offset = pg.Vector2()
    weight_sum = 0
    for i in range(8):
        angle = i * math.pi / 4
        tmp_dir = 12 * pg.Vector2(math.cos(angle), math.sin(angle))
        # 중심에서 끝까지 10개 구간으로 나눠 검사, 가장 높은 반발 퍼텐셜 사용
        top = base
        for step in range(1, 11):
            sample = point + tmp_dir * (step / 10)
            sample_potential = wall_potential(sample, walls) + hill_potential(sample, hills)
            top = max(top, sample_potential)
        height = top - base
        # weight = max(0, min(rise, 50)) # 굳이 자기보다 작으면무시해야하나?
        weight = min(height, 50) # 이것도 굳이
        # weight = height
        offset += tmp_dir * weight
        weight_sum += weight
    if weight_sum > 0:
        # offset 길이 제한, 과하게 멀어지는 문제
        offset /= weight_sum
    # 시계 방향 10도 회전
    angle = math.radians(10)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    x = offset.x * cos_a - offset.y * sin_a
    y = offset.x * sin_a + offset.y * cos_a
    offset.x = x
    offset.y = y
    center = point + offset

    added = 0.2
    base_height = potential(point, hills, walls)
    hills.append((center, base_height + added))


class Demo:
    def __init__(self, layout):
        self.walls = WALL_LAYOUTS[layout - 1]
        self.point = START.copy()
        self.hills = []
        self.arrived = False

    def step(self):
        if self.arrived:
            return
        following = downhill_step(self.point, self.hills, self.walls)
        speed = self.point.distance_to(following) * FPS
        self.point = following
        if self.point.distance_to(GOAL) <= 10:
            self.arrived = True
        if not self.arrived and speed <= 20:
            add_hill(self.point, self.hills, self.walls)


def draw(screen, demo):
    screen.fill((250, 249, 245))
    for center, height in demo.hills:
        # 언덕 위치 + 두께로 높이 표시
        pg.draw.circle(screen, "#ba641a", center, 2 + height)
    for left, top, right, bottom in demo.walls:
        # 장애물
        pg.draw.rect(screen, "#494D56", (left, top, right - left, bottom - top))
    pg.draw.circle(screen, "#27834c", GOAL, 11)
    pg.draw.circle(screen, "#2865a0", demo.point, RADIUS)
    pg.display.flip()


def main():
    pg.init()
    screen = pg.display.set_mode((720, 480))
    clock = pg.time.Clock()
    demo = Demo(1)
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                return
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_q:
                    demo = Demo(1)
                elif event.key == pg.K_w:
                    demo = Demo(2)
                elif event.key == pg.K_e:
                    demo = Demo(3)
        demo.step()
        draw(screen, demo)
        clock.tick(FPS)


if __name__ == "__main__":
    main()

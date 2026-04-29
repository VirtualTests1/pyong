import tkinter as tk
import random
import math

class Game(tk.Frame):
    def __init__(self, master):
        super(Game, self).__init__(master)
        self.lives = 3
        self.width = 900
        self.height = 600
        self.paddle_collisions = 0
        self.canvas = tk.Canvas(self, bg='#ffffff', width=self.width, height=self.height)
        self.canvas.pack()
        self.pack()

        self.items = {}
        self.balls = []
        self.gravity_points = []
        self.paddle = Paddle(self.canvas, self.width/2, 420)
        self.items[self.paddle.item] = self.paddle

        self.hud = None
        self.game_speed = 50
        self.base_speed = 50
        self.slow_motion = False
        self.fast_forward = False
        self.ball_count = 0
        self.zero_gravity = False
        self.game_over_text = None

        self.setup_game()
        self.canvas.focus_set()
        self.canvas.bind('<Left>', lambda _: self.paddle.move(-20))
        self.canvas.bind('<Right>', lambda _: self.paddle.move(20))

    def setup_game(self):
        self.clear_all_balls()
        self.clear_gravity_points()
        
        if self.game_over_text is not None:
            self.canvas.delete(self.game_over_text)
            self.game_over_text = None
        
        if hasattr(self, 'text') and self.text is not None:
            self.canvas.delete(self.text)
        
        self.add_ball()
        self.update_lives_text()
        self.text = self.draw_text(450, 200, 'Press Space to start')
        self.canvas.bind('<space>', lambda _: self.start_game())

    def clear_all_balls(self):
        for ball in self.balls:
            ball.delete()
        self.balls = []

    def clear_gravity_points(self):
        for gp in self.gravity_points:
            gp.delete()
        self.gravity_points = []

    def add_ball(self):
        paddle_coords = self.paddle.get_position()
        x = (paddle_coords[0] + paddle_coords[2]) * 0.5
        ball = Ball(self.canvas, x, 405)
        self.balls.append(ball)
        self.ball_count = 1
        self.paddle.set_ball(ball)

    def draw_text(self, x, y, text, size='40'):
        font = ('Arial', size)
        return self.canvas.create_text(x, y, text=text, font=font)

    def update_lives_text(self):
        text = 'Lives: %s' % self.lives
        if self.hud is None:
            self.hud = self.draw_text(50, 20, text, 15)
        else:
            self.canvas.itemconfig(self.hud, text=text)

    def start_game(self):
        self.canvas.unbind('<space>')
        self.canvas.delete(self.text)
        self.paddle.ball = None
        self.game_loop()

    def spawn_gravity_point(self):
        if random.random() < 0.02:
            x = random.randint(50, self.width - 50)
            y = random.randint(50, self.height - 200)
            gp = GravityPoint(self.canvas, x, y)
            self.gravity_points.append(gp)

    def remove_expired_gravity_points(self):
        self.gravity_points = [gp for gp in self.gravity_points if not gp.is_expired()]

    def apply_gravity(self, ball):
        for gp in self.gravity_points:
            ball.apply_gravity(gp)

    def trigger_zero_gravity(self):
        if not self.zero_gravity and random.random() < 0.001:
            self.zero_gravity = True
            self.zero_gravity_timer = 200
            return True
        return False

    def update_zero_gravity(self):
        if self.zero_gravity:
            self.zero_gravity_timer -= 1
            if self.zero_gravity_timer <= 0:
                self.zero_gravity = False

    def trigger_ball_split(self):
        if self.ball_count == 1 and random.random() < 0.002:
            self.split_ball()
            return True
        return False

    def split_ball(self):
        if len(self.balls) == 1:
            original = self.balls[0]
            coords = original.get_position()
            x = (coords[0] + coords[2]) / 2
            y = (coords[1] + coords[3]) / 2

            ball1 = Ball(self.canvas, x, y)
            ball1.direction = [-0.8, -0.6]
            ball1.speed = original.speed * 0.9
            ball1.collision_count = original.collision_count

            ball2 = Ball(self.canvas, x, y)
            ball2.direction = [0.8, -0.6]
            ball2.speed = original.speed * 0.9
            ball2.collision_count = original.collision_count

            original.delete()
            self.balls = [ball1, ball2]
            self.ball_count = 2

    def game_loop(self):
        self.spawn_gravity_point()
        self.remove_expired_gravity_points()
        self.trigger_zero_gravity()
        self.update_zero_gravity()
        self.trigger_ball_split()

        balls_to_remove = []
        all_balls_missed = True

        for ball in self.balls:
            self.apply_gravity(ball)
            hit_paddle = self.check_collisions(ball)

            if ball.get_position()[3] >= self.height:
                balls_to_remove.append(ball)
            else:
                all_balls_missed = False
                if self.zero_gravity:
                    ball.update_zero_gravity()
                else:
                    ball.update()

        for ball in balls_to_remove:
            ball.delete()
            if ball in self.balls:
                self.balls.remove(ball)
            self.ball_count = len(self.balls)

            if self.ball_count == 1:
                pass
            elif self.ball_count == 0:
                self.ball_missed()

        if self.slow_motion:
            self.slow_motion_timer -= 1
            if self.slow_motion_timer <= 0:
                self.slow_motion = False
                self.game_speed = self.base_speed

        if self.fast_forward:
            self.fast_forward_timer -= 1
            if self.fast_forward_timer <= 0:
                self.fast_forward = False
                self.game_speed = self.base_speed

        self.after(self.game_speed, self.game_loop)

    def ball_missed(self):
        self.lives -= 1
        self.paddle_collisions = 0
        self.zero_gravity = False

        self.fast_forward = True
        self.fast_forward_timer = 30
        self.game_speed = self.base_speed // 3

        if self.lives < 0:
            self.game_over_text = self.draw_text(300, 200, 'Game over')
        else:
            self.after(1000, self.setup_game)

    def check_collisions(self, ball):
        ball_coords = ball.get_position()
        items = self.canvas.find_overlapping(*ball_coords)
        
        if self.paddle.item in items:
            self.paddle_collisions += 1
            ball.on_paddle_collision()

            if self.paddle_collisions >= 5:
                self.slow_motion = True
                self.slow_motion_timer = 60
                self.game_speed = self.base_speed * 2
                self.paddle_collisions = 0

            paddle_coords = self.paddle.get_position()
            ball_center_x = (ball_coords[0] + ball_coords[2]) / 2
            paddle_center_x = (paddle_coords[0] + paddle_coords[2]) / 2
            offset = (ball_center_x - paddle_center_x) / (self.paddle.width / 2)

            ball.direction[1] *= -1
            ball.direction[0] += offset * 0.3

            magnitude = math.sqrt(ball.direction[0]**2 + ball.direction[1]**2)
            ball.direction[0] /= magnitude
            ball.direction[1] /= magnitude

            x = ball.direction[0] * ball.speed
            y = ball.direction[1] * ball.speed
            ball.move(x, y)
            return True

        return False

class GameObject(object):
    def __init__(self, canvas, item):
        self.canvas = canvas
        self.item = item

    def get_position(self):
        return self.canvas.coords(self.item)

    def move(self, x, y):
        self.canvas.move(self.item, x, y)

    def delete(self):
        self.canvas.delete(self.item)

class GravityPoint(GameObject):
    def __init__(self, canvas, x, y):
        self.strength = 0.5
        self.radius = 100
        self.lifetime = 300
        item = canvas.create_oval(x-5, y-5, x+5, y+5, fill='', outline='')
        super(GravityPoint, self).__init__(canvas, item)
        self.x = x
        self.y = y

    def is_expired(self):
        self.lifetime -= 1
        return self.lifetime <= 0

class Ball(GameObject):
    def __init__(self, canvas, x, y):
        self.radius = 10
        self.direction = [1, -1]
        self.speed = 10
        self.base_speed = 10
        self.collision_count = 0
        self.elasticity = 1.0
        item = canvas.create_oval(x-self.radius, y-self.radius, x+self.radius, y+self.radius, fill='#000000')
        super(Ball, self).__init__(canvas, item)

    def on_paddle_collision(self):
        self.collision_count += 1

        if self.collision_count > 0:
            speed_factor = 1.0 + (self.collision_count * 0.05)
            self.speed = self.base_speed * min(speed_factor, 2.0)

            self.elasticity = 1.0 + (self.collision_count * 0.02)

    def apply_gravity(self, gravity_point):
        coords = self.get_position()
        ball_x = (coords[0] + coords[2]) / 2
        ball_y = (coords[1] + coords[3]) / 2

        dx = gravity_point.x - ball_x
        dy = gravity_point.y - ball_y
        distance = math.sqrt(dx*dx + dy*dy)

        if distance < gravity_point.radius and distance > 10:
            force = gravity_point.strength * (1 - distance / gravity_point.radius)
            self.direction[0] += (dx / distance) * force
            self.direction[1] += (dy / distance) * force

            magnitude = math.sqrt(self.direction[0]**2 + self.direction[1]**2)
            self.direction[0] /= magnitude
            self.direction[1] /= magnitude

    def update(self):
        coords = self.get_position()
        width = self.canvas.winfo_width()
        if coords[0] <= 0 or coords[2] >= width:
            self.direction[0] *= -1
        if coords[1] <= 0:
            self.direction[1] *= -1

        x = self.direction[0] * self.speed
        y = self.direction[1] * self.speed
        self.move(x, y)

    def update_zero_gravity(self):
        coords = self.get_position()
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if coords[0] <= 0 or coords[2] >= width:
            self.direction[0] *= -1
        if coords[1] <= 0 or coords[3] >= height - 100:
            self.direction[1] *= -1

        x = self.direction[0] * self.speed
        y = self.direction[1] * self.speed
        self.move(x, y)

class Paddle(GameObject):
    def __init__(self, canvas, x, y):
        self.width = 80
        self.height = 10
        self.ball = None
        item = canvas.create_rectangle(x - self.width / 2, y - self.height / 2, x + self.width / 2, y + self.height / 2, fill='#000000')
        super(Paddle, self).__init__(canvas, item)

    def set_ball(self, ball):
        self.ball = ball

    def move(self, offset):
        coords = self.get_position()
        width = self.canvas.winfo_width()
        if coords[0] + offset >= 0 and coords[2] + offset <= width:
            super(Paddle, self).move(offset, 0)
            if self.ball is not None:
                self.ball.move(offset, 0)

if __name__ == '__main__':
    root = tk.Tk()
    root.title('Pyong')
    game = Game(root)
    game.mainloop()

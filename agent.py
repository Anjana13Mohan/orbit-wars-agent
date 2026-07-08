import math
import kaggle_environments.envs.orbit_wars.orbit_wars as ow

fleet_trajectories = []
moving_planets = []
steps = 0

def update_fleet_trajectories(obs):
    fleets = [ow.Fleet(*f) for f in obs.get("fleets", [])]
    for f_t in fleet_trajectories[:]:
        mine_id, angle, nearest_id = f_t
        found = False
        for f in fleets:
            if f.from_planet_id == mine_id and abs(f.angle - angle) < 1e-6:
                found = True
                break
        if not found:
            fleet_trajectories.remove(f_t)

def get_planet_trajectories(p, vel):
    planet_trajectories = []
    angle = math.atan2(p.y - 50, p.x - 50)
    r = math.sqrt((p.x - 50)**2 + (p.y - 50)**2)
    for t in range(60):
        angle_t = angle + vel * t
        x_t = 50 + r * math.cos(angle_t)
        y_t = 50 + r * math.sin(angle_t)
        planet_trajectories.append((x_t, y_t))
    return planet_trajectories

def fill_moving_planets(obs):
    planets = [ow.Planet(*p) for p in obs.get("planets", [])]
    initial_by_id = {i[0]: ow.Planet(*i) for i in obs.get("initial_planets", [])}
    for p in planets:
        i = initial_by_id[p.id]
        if (p.x, p.y) != (i.x, i.y):
            if p.id not in moving_planets:
                moving_planets.append(p.id)

def crosses_sun(x1, y1, x2, y2):
    dx, dy = x2-x1, y2-y1
    fx, fy = x1-50, y1-50
    a = dx*dx + dy*dy
    if a == 0: return False
    b = 2*(fx*dx + fy*dy)
    c = fx*fx + fy*fy - 100
    disc = b*b - 4*a*c
    if disc < 0: return False
    sq = math.sqrt(disc)
    t1 = (-b-sq)/(2*a)
    t2 = (-b+sq)/(2*a)
    return (0 < t1 < 1) or (0 < t2 < 1)

def safe_angle(x1, y1, x2, y2):
    base = math.atan2(y2-y1, x2-x1)
    if not crosses_sun(x1, y1, x2, y2):
        return base
    for delta in [0.3,-0.3,0.6,-0.6,0.9,-0.9,1.2,-1.2]:
        a = base + delta
        ex = x1 + math.cos(a)*200
        ey = y1 + math.sin(a)*200
        if not crosses_sun(x1, y1, ex, ey):
            return a
    return base

def fleet_speed(n):
    if n <= 1: return 1.0
    return 1.0 + (6.0-1.0)*(math.log(max(n,2))/math.log(1000))**1.5

def fleet_target_planet(fleet, planets):
    """Geometry-based fleet destination — finds which planet fleet is heading to."""
    dir_x = math.cos(fleet.angle)
    dir_y = math.sin(fleet.angle)
    speed = fleet_speed(fleet.ships)
    best = None
    best_time = 1e9
    for p in planets:
        dx = p.x - fleet.x
        dy = p.y - fleet.y
        proj = dx*dir_x + dy*dir_y
        if proj < 0: continue
        perp_sq = dx*dx + dy*dy - proj*proj
        if perp_sq >= p.radius**2: continue
        hit_d = max(0, proj - math.sqrt(max(0, p.radius**2 - perp_sq)))
        turns = hit_d / speed if speed > 0 else 1e9
        if turns < best_time:
            best_time = turns
            best = p
    return best, int(math.ceil(best_time)) if best else None

def build_arrival_maps(fleets, planets, player):
    friendly = {}
    enemy = {}
    for f in fleets:
        target, eta = fleet_target_planet(f, planets)
        if target is None: continue
        pid = target.id
        if f.owner == player:
            friendly[pid] = friendly.get(pid, 0) + f.ships
        elif f.owner != -1:
            enemy[pid] = enemy.get(pid, 0) + f.ships
    return friendly, enemy

def target_score(mine, t, step):
    dist = math.sqrt((mine.x - t.x)**2 + (mine.y - t.y)**2)
    if dist == 0: return float('inf')
    remaining = 500 - step - dist / 3.0
    if remaining <= 0: return float('inf')
    return dist / (t.production * max(1, remaining) + 1)

def agent(obs):
    global steps
    moves = []
    if steps < 2:
        steps += 1
        return []
    if steps == 2:
        fill_moving_planets(obs)
        steps = 3

    update_fleet_trajectories(obs)

    step = obs.get("step", 0)
    player = obs.get("player", 0)
    planets = [ow.Planet(*p) for p in obs.get("planets", [])]
    fleets = [ow.Fleet(*f) for f in obs.get("fleets", [])]
    my_planets = [p for p in planets if p.owner == player]
    targets = [p for p in planets if p.owner != player]

    if not my_planets or not targets:
        return []

    friendly_inc, enemy_inc = build_arrival_maps(fleets, planets, player)

    for mine in my_planets:
        hostile = enemy_inc.get(mine.id, 0)
        available = mine.ships - max(0, hostile - mine.ships + 5)
        if available < 5: continue

        best = None
        best_score = float("inf")
        for t in targets:
            if friendly_inc.get(t.id, 0) >= t.ships + 1: continue
            if len(targets) > 6 and any(tid == t.id for _, _, tid in fleet_trajectories): continue
            s = target_score(mine, t, step)
            if s < best_score:
                best_score = s
                best = t

        if best is None: continue

        base_ships = best.ships + 1
        extra_ships = 0

        if available >= base_ships:
            angle = None
            if best.id in moving_planets:
                maxSpeed = 6.0
                planet_trajectories = get_planet_trajectories(best, obs["angular_velocity"])
                for t, (px, py) in enumerate(planet_trajectories[1:], start=1):
                    if best.owner != -1:
                        extra_ships = t * best.production
                    if base_ships + extra_ships > available: continue
                    fs = 1.0+(maxSpeed-1.0)*(math.log(max(base_ships+extra_ships,2))/math.log(1000))**1.5
                    dist = math.sqrt((px-mine.x)**2+(py-mine.y)**2)
                    turns_to_arrive = math.ceil(dist/fs)
                    if abs(turns_to_arrive-t) > 1: continue
                    angle = safe_angle(mine.x, mine.y, px, py)
                    break
            else:
                angle = safe_angle(mine.x, mine.y, best.x, best.y)
                if best.owner != -1:
                    maxSpeed = 6.0
                    dist = math.sqrt((best.x-mine.x)**2+(best.y-mine.y)**2)
                    fs = 1.0+(maxSpeed-1.0)*(math.log(max(base_ships,2))/math.log(1000))**1.5
                    turns_to_arrive = math.ceil(dist/fs)
                    extra_ships = turns_to_arrive * best.production
                    total = base_ships + extra_ships
                    fs = 1.0+(maxSpeed-1.0)*(math.log(max(total,2))/math.log(1000))**1.5
                    turns_to_arrive = math.ceil(dist/fs)
                    extra_ships = turns_to_arrive * best.production

            if angle is not None:
                total_ships = base_ships + extra_ships
                if total_ships <= available:
                    moves.append([mine.id, angle, int(total_ships)])
                    fleet_trajectories.append((mine.id, angle, best.id))

    return moves

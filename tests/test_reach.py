"""Checks whether AROS seeds can actually be finished. Doesn't need a ROM.

solver.py assumes that any area you have visited stays reachable. This tracks
where the player is instead, and explores every possible state:

    (current area, souls collected, warp rooms activated)

A seed is:
- impossible, if no path gets Giant bat and reaches the Top floor
- softlock-prone, if such a path may exist but some choice leads to a dead end

All access rules come from progression.py, so results are only as accurate as
the rules there.

usage: python scripts/check_seeds.py [count] [first seed]
"""
import os, random, sys, pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
argv, sys.argv = sys.argv, sys.argv[:1]  # args.py parses sys.argv when imported
import progression, rpg, solver
sys.argv = argv

COUNT = 30
ROM = 'rom.gba'
AREAS = list(progression.areas)
# same as REWARDS and FILLER in randomizer.py, which can't be imported without generating a ROM
REWARDS = [progression.BACKDASH[0], progression.GLIDE[0], progression.JUMP[0], progression.SLIDE[0],
     progression.WATERWALK[0], progression.SINK[0], progression.FLIGHT[0]]
FILLER = [progression.GLIDE[0], progression.WATERWALK[0], progression.SINK[0], progression.FLIGHT[0]]

def generate(seed):
  """Same steps as randomizer.py: returns the starting area and each area's reward."""
  random.seed(seed)
  souls = list(REWARDS)
  while len(souls) < len(AREAS):
    souls.append(rpg.choose(FILLER, rpg.low))
  while True:
    pool = list(souls)
    rewards = {}
    for area in reversed(AREAS):
      rewards[area] = rpg.choose(pool, rpg.high)
      pool.remove(rewards[area])
    entrance = rpg.choose(AREAS)
    if solver.Solver(entrance, rewards).solve():
      return entrance, rewards


def met(requirements, souls):
  """Every requirement needs at least one of its souls."""
  return all(any(s in souls for s in r) for r in requirements)


def connections(warps):
  """Returns {area: [(destination, requirements)]}.

  The Corridor's access list starts with one entry per warp room. They are
  skipped if warps=True, since warp rooms are then simulated separately.
  """
  inlined = len(progression.teleporters) - 1
  result = {a: [] for a in AREAS}
  for destination, area in progression.areas.items():
    for i, access in enumerate(area.access):
      if warps and destination == progression.CORRIDOR and i < inlined:
        continue
      result[access[0][0]].append((destination, access[1:]))
  return result


CONNECTIONS = {warps: connections(warps) for warps in (True, False)}


def arrive(area, souls, active, rewards):
  """Collects the area's reward, if possible."""
  if met(progression.areas[area].completion, souls):
    souls = souls | {rewards[area]}
  return area, souls, active


def moves(state, rewards, warps):
  """Every state the player can get to with a single action."""
  area, souls, active = state
  result = [arrive(destination, souls, active, rewards)
       for destination, requirements in CONNECTIONS[warps][area] if met(requirements, souls)]
  if warps and area in progression.teleporters and met(progression.teleporters[area].access[1:], souls):
    result += [arrive(w, souls, active, rewards) for w in active if w != area]
    if area not in active:
      result.append((area, souls, active | {area}))  # optional: the player may miss it
  return result


def check(entrance, rewards, warps=True):
  """Returns (completable, softlock_free).

  warps=True: travel between any warp rooms already activated, as in the game.
  warps=False: warp rooms only lead to the Corridor, as in progression.py.
  """
  start = arrive(entrance, frozenset(), frozenset(), rewards)
  reached_from, pending = {start: []}, [start]
  while pending:
    state = pending.pop()
    for n in moves(state, rewards, warps):
      if n not in reached_from:
        reached_from[n] = []
        pending.append(n)
      reached_from[n].append(state)
  winning = {s for s in reached_from if s[0] == progression.TOP and progression.FLIGHT[0] in s[1]}
  pending = list(winning)
  while pending:  # work backwards: any state that leads to a winning one is winning too
    for s in reached_from[pending.pop()]:
      if s not in winning:
        winning.add(s)
        pending.append(s)
  return start in winning, len(winning) == len(reached_from)

@pytest.mark.skipif(not os.path.exists(ROM),reason='No ROM.')
def test_reach(testing=True):
  count = int(argv[1]) if len(argv) > 1 else COUNT
  first = int(argv[2]) if len(argv) > 2 else 1
  seeds = [generate(seed) for seed in range(first, first + count)]
  for warps in (True, False):
    results = [check(*s, warps) for s in seeds]
    impossible = sum(not completable for completable, _ in results)
    prone = sum(not safe for _, safe in results)
    print(f"{'Real warp rooms' if warps else 'Warps as in progression.py'}: "
       f'{impossible}/{count} impossible ({impossible / count:.0%}), '
       f'{prone}/{count} impossible or softlock-prone ({prone / count:.0%})')
    if testing:
      assert impossible==0

if __name__=='__main__':
  test_reach(False)

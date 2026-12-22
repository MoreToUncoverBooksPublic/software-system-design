"""One surviving FIFO worker pool. Constructed deterministic arrivals, one service slot per tick."""
from collections import defaultdict, deque

CAPACITY = 120
PHASES = [(0, 90), (60, 135), (120, 105), (300, 90)]

def run(policy, seconds=400, timeout=120):
    queue = deque()
    due = defaultdict(list)
    trace = []
    credit = 0
    arrivals = 0
    offered = answered = 0
    for tick in range(seconds * CAPACITY):
        second = tick // CAPACITY
        rate = next(rate for start, rate in reversed(PHASES) if start <= second)
        arrivals += rate
        new, arrivals = divmod(arrivals, CAPACITY)
        attempts = [1] * new
        if policy == "budget":
            credit = min(120, credit + new)
        for attempt, alive in due.pop(tick, []):
            if alive[0] or attempt == 3:
                continue
            if policy == "budget":
                if credit < 10:
                    continue
                credit -= 10
            attempts.append(attempt + 1)
        for attempt in attempts:
            done = [False]
            due[tick + timeout].append((attempt, done))
            queue.append((tick + timeout, done))
            offered += 1
        if policy != "keep":
            while queue and queue[0][0] <= tick:
                queue.popleft()
        if queue:
            deadline, done = queue.popleft()
            if tick + 1 <= deadline:
                done[0] = True
                answered += 1
        if tick % CAPACITY == CAPACITY - 1:
            trace.append((offered, answered))
            offered = answered = 0
    return trace

if __name__ == "__main__":
    for policy in ("keep", "expire", "budget"):
        data = run(policy)
        print(policy, [tuple(sum(v[i] for v in data[s:s+10])/10 for i in (0,1)) for s in (40,100,240,380)])

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any

class LCG:
    def __init__(self, seed=123, a=1664525, c=1013904223, M=2**32):
        self.x = seed
        self.a = a
        self.c = c
        self.M = M
        self.used = 0
    def NextRandom(self) -> float:
        self.x = (self.a * self.x + self.c) % self.M
        self.used += 1
        return self.x / self.M

def U_ab(rng: LCG, a: float, b: float) -> float:
    return a + (b - a) * rng.NextRandom()

@dataclass
class QueueDef:
    name: str
    servers: int
    capacity: int
    service_a: float
    service_b: float
    arrival_a: Optional[float] = None
    arrival_b: Optional[float] = None
    first_arrival_at: Optional[float] = None

@dataclass
class Model:
    queues: Dict[str, QueueDef] = field(default_factory=dict)
    routing: Dict[str, List[Tuple[str, float]]] = field(default_factory=dict)

@dataclass
class QueueState:
    n: int
    dep: List[float]
    state_times: List[float]
    losses: int = 0
    served: int = 0
    utilization: float = 0.0
    blocking_prob: float = 0.0
    probs: List[float] = field(default_factory=list)
    next_arrival: float = math.inf

def sample_route(rng: LCG, options: List[Tuple[str, float]]) -> str:
    r = rng.NextRandom()
    s = 0.0
    for dest, p in options:
        s += p
        if r <= s + 1e-12:
            return dest
    return options[-1][0]

def try_load_yaml_or_json(path: str) -> Dict[str, Any]:
    try:
        import yaml
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception:
        pass
    try:
        import json
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        pass
    raise RuntimeError("Could not parse the model file. Install PyYAML or provide JSON.")

def load_model(path: str) -> Model:
    raw = try_load_yaml_or_json(path)
    qdefs: Dict[str, QueueDef] = {}
    for qname, q in raw["queues"].items():
        arr = q.get("arrival", {})
        qdefs[qname] = QueueDef(
            name=qname,
            servers=int(q["servers"]),
            capacity=int(q["capacity"]),
            service_a=float(q["service"]["a"]),
            service_b=float(q["service"]["b"]),
            arrival_a=float(arr["a"]) if "a" in arr else None,
            arrival_b=float(arr["b"]) if "b" in arr else None,
            first_arrival_at=float(arr["first"]) if "first" in arr else None,
        )
    routing: Dict[str, List[Tuple[str, float]]] = {}
    for src, lst in raw["routing"].items():
        routing[src] = [(str(item["to"]), float(item["p"])) for item in lst]
    return Model(queues=qdefs, routing=routing)

def simulate_network(model: Model, rng: LCG, max_randoms: int):
    qs: Dict[str, QueueState] = {}
    for name, qd in model.queues.items():
        max_states = min(qd.capacity + 1, 1000)
        qs[name] = QueueState(
            n=0,
            dep=[math.inf] * qd.servers,
            state_times=[0.0] * max_states,
            next_arrival=(qd.first_arrival_at if qd.arrival_a is not None and qd.first_arrival_at is not None else math.inf),
        )
    t = 0.0
    last_t = 0.0
    def advance_all(new_t: float):
        nonlocal last_t
        dt = new_t - last_t
        if dt < 0: raise RuntimeError("Negative dt")
        for name, st in qs.items():
            qd = model.queues[name]
            idx = min(st.n, qd.capacity)
            if idx < len(st.state_times):
                st.state_times[idx] += dt
        last_t = new_t
    def schedule_next_arrival(name: str, now: float):
        st = qs[name]; qd = model.queues[name]
        if qd.arrival_a is not None and qd.arrival_b is not None:
            st.next_arrival = now + U_ab(rng, qd.arrival_a, qd.arrival_b)
        else:
            st.next_arrival = math.inf
    def arrival_to_queue(name: str, now: float, is_external: bool=False):
        st = qs[name]; qd = model.queues[name]
        if st.n < qd.capacity:
            st.n += 1
            if math.inf in st.dep:
                st.dep[st.dep.index(math.inf)] = now + U_ab(rng, qd.service_a, qd.service_b)
        else:
            st.losses += 1
        if is_external:
            schedule_next_arrival(name, now)
    while rng.used < max_randoms:
        next_events = []
        for name, st in qs.items():
            if st.next_arrival < math.inf:
                next_events.append((st.next_arrival, f"arr:{name}", None))
        for name, st in qs.items():
            if st.dep:
                dmin = min(st.dep)
                if dmin < math.inf:
                    idx = st.dep.index(dmin)
                    next_events.append((dmin, f"dep:{name}", idx))
        if not next_events: break
        next_time, ev, idx = min(next_events, key=lambda x: x[0])
        advance_all(next_time); t = next_time
        if ev.startswith("arr:"):
            qname = ev.split(":")[1]
            arrival_to_queue(qname, t, is_external=True)
        else:
            qname = ev.split(":")[1]
            st = qs[qname]; qd = model.queues[qname]
            server_idx = idx if idx is not None else st.dep.index(min(st.dep))
            st.n -= 1; st.served += 1
            if st.n >= qd.servers:
                st.dep[server_idx] = t + U_ab(rng, qd.service_a, qd.service_b)
            else:
                st.dep[server_idx] = math.inf
            options = model.routing.get(qname, [])
            if options:
                dest = sample_route(rng, options)
                if dest != "EXIT":
                    arrival_to_queue(dest, t, is_external=False)
        if rng.used >= max_randoms: break
    total_time = t if t > 0 else 1.0
    results = {"total_time": t, "queues": {}}
    for name, st in qs.items():
        qd = model.queues[name]
        
        used_states = []
        used_probs = []
        for i, time in enumerate(st.state_times):
            if time > 1e-10:
                used_states.append(time)
                used_probs.append(time / total_time)
            elif i == 0:
                used_states.append(time)
                used_probs.append(time / total_time)
        
        avg_busy = sum(min(k, qd.servers) * p for k, p in enumerate(used_probs))
        util = (avg_busy / qd.servers) if qd.servers > 0 else 0.0
        attempts = st.losses + st.served
        block = (st.losses / attempts) if attempts > 0 else 0.0
        results["queues"][name] = {
            "servers": qd.servers, "capacity": qd.capacity,
            "losses": st.losses, "served_clients": st.served,
            "blocking_prob": block, "utilization": util,
            "state_times": used_states, "state_probs": used_probs,
        }
    return results

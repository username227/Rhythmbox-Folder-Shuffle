"""Pure group queue for Folder Shuffle 2.0 (experimental).

No GTK, database, playlist or playback side effects.  The caller commits
a candidate only after Rhythmbox confirms that it is actually playing.
"""
import random
import uuid


class GroupDeck:
    def __init__(self, source, groups, order=None, history=None, cursor=-1,
                 pending=None, generation=None):
        self.source = source
        self.groups = {key: tuple(tracks) for key, tracks in groups.items()}
        if not self.groups or any(not isinstance(k, str) or not v for k, v in self.groups.items()):
            raise ValueError("empty or invalid group")
        self.owner = {}
        for key, tracks in self.groups.items():
            for uri in tracks:
                if not isinstance(uri, str) or not uri or uri in self.owner:
                    raise ValueError("invalid or duplicate URI")
                self.owner[uri] = key
        self.order = list(self.groups if order is None else order)
        if len(self.order) != len(self.groups) or set(self.order) != set(self.groups):
            raise ValueError("group order is not a permutation")
        self.history = list(history or [])
        if len(set(self.history)) != len(self.history) or not set(self.history) <= self.owner.keys():
            raise ValueError("invalid history")
        self.heard = set(self.history)
        self.cursor = cursor
        if not isinstance(cursor, int) or not (-1 <= cursor < len(self.history)) or (self.history and cursor == -1):
            raise ValueError("invalid cursor")
        remaining = set(self.owner) - self.heard
        self.pending = list([k for k in self.order if any(u in remaining for u in self.groups[k])]
                            if pending is None else pending)
        expected = {self.owner[u] for u in remaining}
        if len(set(self.pending)) != len(self.pending) or set(self.pending) != expected:
            raise ValueError("pending groups do not match remaining membership")
        self.generation = generation or uuid.uuid4().hex
        self.cycle = None

    @classmethod
    def create(cls, source, groups, rng=None):
        order = list(groups)
        (rng or random.SystemRandom()).shuffle(order)
        return cls(source, groups, order=order)

    @property
    def current(self):
        return self.history[self.cursor] if self.cursor >= 0 else None

    def remaining(self, group):
        return tuple(u for u in self.groups[group] if u not in self.heard)

    def candidate(self, available, previous=False, resume=False, group=None):
        """Read-only preview. Never drops offline tracks or consumes history."""
        if resume and self.current and available(self.current):
            return ("history", self.cursor, self.current)
        if previous:
            for index in range(self.cursor - 1, -1, -1):
                if available(self.history[index]):
                    return ("history", index, self.history[index])
            return None
        if group is not None:
            if group not in self.pending:
                return None
            for uri in self.remaining(group):
                if available(uri):
                    return ("group", group, uri)
            return None
        for index in range(self.cursor + 1, len(self.history)):
            if available(self.history[index]):
                return ("history", index, self.history[index])
        for key in self.pending:
            for uri in self.remaining(key):
                if available(uri):
                    return ("new", key, uri)
        # Continue only after every member has actually played. Missing tracks
        # stay pending instead of being silently discarded.
        if not self.pending:
            if self.cycle is None:
                self.cycle = self.reshuffle()
                if len(self.cycle.order) > 1 and self.current:
                    if self.cycle.order[0] == self.owner[self.current]:
                        self.cycle.order[0], self.cycle.order[1] = self.cycle.order[1], self.cycle.order[0]
                        self.cycle.pending = self.cycle.order[:]
            preview = self.cycle.candidate(available)
            if preview:
                return ("cycle", preview[1], preview[2])
        return None

    def commit(self, candidate, actual):
        """Confirm exactly the requested URI; reject stale or unrelated plays."""
        if not candidate or candidate[2] != actual:
            return False
        kind, key, uri = candidate
        if kind == "cycle":
            if self.pending or self.cycle is None:
                return False
            next_deck = self.cycle
            if not next_deck.commit(("new", key, uri), actual):
                return False
            self.__dict__.update(next_deck.__dict__)
            return True
        if kind == "history":
            if not isinstance(key, int) or not 0 <= key < len(self.history) or self.history[key] != uri:
                return False
            self.cursor = key
            return True
        if kind not in ("new", "group") or self.owner.get(uri) != key or uri in self.heard or key not in self.pending:
            return False
        # Promote a selected group without discarding the interrupted group's
        # unplayed tail. Every other pending group keeps its relative order.
        if self.pending[0] != key:
            self.pending.remove(key)
            self.pending.insert(0, key)
        self.history.append(uri)
        self.heard.add(uri)
        self.cursor = len(self.history) - 1
        if not self.remaining(key):
            self.pending.remove(key)
        return True

    def reshuffle(self, rng=None):
        return self.create(self.source, self.groups, rng)

    def serialize(self):
        return {"version": 1, "source": self.source,
                "groups": {k: list(v) for k, v in self.groups.items()},
                "order": self.order[:], "history": self.history[:],
                "cursor": self.cursor, "pending": self.pending[:],
                "generation": self.generation}

    @classmethod
    def restore(cls, state):
        if state.get("version") != 1:
            raise ValueError("unsupported group queue state")
        return cls(state["source"], state["groups"], state["order"],
                   state["history"], state["cursor"], state["pending"],
                   state["generation"])

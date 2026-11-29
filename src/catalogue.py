"""Learning & rubric catalogue: modules, prerequisites, track policies."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .utils import norm_skill, stable_hash

DEFAULT_MODULE_HOURS = 8.0


class CatalogueError(ValueError):
    pass


class Catalogue:
    def __init__(self, data: dict):
        self.version: str = data["version"]
        self.policies: dict = data["track_policies"]
        self._modules = {norm_skill(m["skill"]): m for m in data["modules"]}
        self.hash = stable_hash(data)
        self._validate()

    @classmethod
    def load(cls, path: Path) -> "Catalogue":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    # ------------------------------------------------------------ lookups
    def get(self, skill: str) -> Optional[dict]:
        return self._modules.get(norm_skill(skill))

    def policy(self, track: str) -> dict:
        return self.policies[track]

    def hours_for(self, skill: str, track: str) -> float:
        entry = self.get(skill)
        base = entry["hours"] if entry else DEFAULT_MODULE_HOURS
        scaled = base * self.policy(track)["hours_multiplier"]
        return max(1.0, round(scaled * 2) / 2)

    def prerequisites(self, skill: str) -> list[str]:
        entry = self.get(skill)
        return list(entry["prerequisites"]) if entry else []

    def documents(self):
        for key, m in self._modules.items():
            yield key, f"{m['skill']} {m['title']} {' '.join(m.get('keywords', []))} {m['evaluation_task']}"

    # ------------------------------------------------------------ prerequisite closure
    def closure(self, missing: list[str], current_keys: set[str]) -> dict[str, Optional[str]]:
        """Skills to teach = missing skills + any missing prerequisites (transitively).

        Returns {skill_key: dependent_skill_or_None}; None means the skill is directly required.
        """
        result: dict[str, Optional[str]] = {norm_skill(s): None for s in missing}

        def visit(skill: str) -> None:
            for pre in self.prerequisites(skill):
                key = norm_skill(pre)
                if key in current_keys or key in result:
                    continue
                result[key] = skill
                visit(pre)

        for s in list(missing):
            visit(s)
        return result

    # ------------------------------------------------------------ validation
    def _validate(self) -> None:
        for key, m in self._modules.items():
            for pre in m["prerequisites"]:
                if norm_skill(pre) not in self._modules:
                    raise CatalogueError(f"UNKNOWN_PREREQUISITE:{m['skill']}->{pre}")
        state: dict[str, int] = {}

        def dfs(key: str) -> None:
            state[key] = 1
            for pre in self._modules[key]["prerequisites"]:
                pk = norm_skill(pre)
                if state.get(pk) == 1:
                    raise CatalogueError(f"PREREQUISITE_CYCLE:{key}->{pk}")
                if pk not in state:
                    dfs(pk)
            state[key] = 2

        for key in self._modules:
            if key not in state:
                dfs(key)

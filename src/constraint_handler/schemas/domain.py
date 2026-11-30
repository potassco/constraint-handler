from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Definition:
    pass


@dataclass(frozen=True, slots=True)
class FromFacts:
    pass


@dataclass(frozen=True, slots=True)
class Join:
    pass


@dataclass(frozen=True, slots=True)
class Meet:
    pass


@dataclass(frozen=True, slots=True)
class BoolDomain:
    pass


@dataclass(frozen=True, slots=True)
class Open:
    pass


@dataclass(frozen=True, slots=True)
class Set:
    pass


@dataclass(frozen=True, slots=True)
class Multimap:
    pass


type Domain = Definition | BoolDomain | FromFacts | Join | Meet | Open | Set | Multimap

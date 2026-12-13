"""Authenticate and locate the isolated BIndependent prepared fixture."""
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
import re

from inspect_b10_cycle_fault import need, obj, read


NAME = "BIndependent"
SIDECAR_SCHEMA = "ao.fixture-base.v5"
SIZE = 250
MAP_IDENTITY = "1,0,250,250"
RAW_SAVE_SHA256 = "64593F67E697313CA1C281925166FC300AF80C8E573441A536AE61647F4B2A18"
PORT_OFFSETS = {"inside": (7, 5), "outside": (25, 5), "insideA": (13, 15), "insideB": (7, 25)}
ROOMS = {"ductRoom": (3, 3, 8, 6), "A": (9, 14, 9, 4), "B": (7, 23, 4, 5),
         "bathroom": (2, 23, 4, 5), "disjoint": (26, 12, 6, 4)}


@dataclass(frozen=True)
class IndependentFixture:
    origin: tuple[int, int]

    def cell(self, x, z):
        return (self.origin[1] + z) * SIZE + self.origin[0] + x

    @property
    def ports(self):
        return {name: self.cell(*point) for name, point in PORT_OFFSETS.items()}

    @property
    def regions(self):
        return {name: {self.cell(x + dx, z + dz) for dx in range(w) for dz in range(h)}
                for name, (x, z, w, h) in ROOMS.items()}

    @property
    def vent_cell(self):
        return self.cell(6, 25)


def save_digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest().upper()


def validate_independent_fixture(root: Path, launch: dict, run: dict, save_sha256: str) -> IndependentFixture:
    need(isinstance(save_sha256, str) and re.fullmatch(r"[0-9a-fA-F]{64}", save_sha256),
         "BIndependent requires a pinned --save-sha256")
    digest = save_sha256.upper()
    base_source = launch.get("fixtureBaseSource")
    need(isinstance(base_source, str) and Path(base_source).is_absolute()
         and launch.get("loadMethod") == "ExplicitGameDataSaveLoader"
         and launch.get("baseSaveSha256", "").upper() == digest, "BIndependent replay save identity")
    base = Path(base_source)
    creator = obj(base / "launcher.json")
    expect = {"schema": "ao.regression-launch.v1", "operation": "prepare",
              "fixture": NAME, "geometryVersion": 5, "roomWidth": 12, "roomHeight": 12,
              "corridorLength": 9, "corridorWidth": 1, "loadMethod": "ExplicitGameDataSaveLoader",
              "gameVersion": launch.get("gameVersion")}
    need(all(creator.get(key) == value for key, value in expect.items())
         and creator.get("baseSaveSha256", "").upper() == RAW_SAVE_SHA256,
         "BIndependent prepared launcher")
    need(save_digest(base / "Saves" / "ao-regression-base.rws") == RAW_SAVE_SHA256,
         "BIndependent raw map bytes")
    need(save_digest(base / "Saves" / "ao-regression-fixture.rws") ==
         save_digest(root / "Saves" / "ao-regression-base.rws") == digest,
         "BIndependent prepared and replay save bytes")
    descriptor = read(root / "fixture-base.txt").strip()
    need(read(base / "fixture-base.txt").strip() ==
         read(root / "fixture-replay-confirmed.txt").strip() == descriptor,
         "BIndependent prepared descriptor and runtime confirmation")
    parts = descriptor.split(",")
    need(len(parts) == 13 and parts[:6] == [SIDECAR_SCHEMA, NAME, "12", "12", "9", "1"]
         and ",".join(parts[8:12]) == MAP_IDENTITY and parts[12].upper() == digest
         and all(re.fullmatch(r"[0-9]+", v) for v in parts[6:8])
         and read(root / "baseline.txt").strip() == MAP_IDENTITY and run.get("mapId") == 0,
         "BIndependent prepared geometry and map identity")
    x, z = map(int, parts[6:8])
    need(0 <= x <= SIZE - 34 and 0 <= z <= SIZE - 31, "BIndependent origin outside map")
    fixture = obj(root / "result" / "fixture.json")
    expected = {
        "schema": "ao.regression-fixture.v1", "fixture": NAME, "geometryVersion": 5, "scenario": "Default",
        "originX": x, "originZ": z, "ductRoomCells": 48, "aCells": 36, "bCells": 20, "corridorCells": 0,
        "roomGaugePa": 200, "lobePressureDifferencePa": 200, "aGaugePa": 100, "bGaugePa": -100,
        "outsideGaugePa": 0, "seedTempC": 21, "bathroomCells": 20, "disjointRoomCells": 24,
        "fanX": x + 24, "fanZ": z + 5, "fanDirX": 1, "fanDirZ": 0,
        "ventX": x + 6, "ventZ": z + 25, "ventDirX": 1, "ventDirZ": 0, "ventOpenSpeedMps": 10,
        "doorX": x + 2, "doorZ": z + 5, "splitX": x + 20, "splitZ": z + 10,
        "disjointRoomProbeX": x + 26, "disjointRoomProbeZ": z + 12,
    }
    for key, value in expected.items():
        need(fixture.get(key) == value, f"BIndependent fixture {key}")
    return IndependentFixture((x, z))


def group_sets(value, label):
    need(isinstance(value, list) and value, f"missing {label} membership")
    groups = []
    seen = set()
    for cells in value:
        need(isinstance(cells, list) and cells and all(type(cell) is int and 0 <= cell < SIZE**2 for cell in cells)
             and len(set(cells)) == len(cells),
             f"invalid {label} membership")
        need(seen.isdisjoint(cells), f"overlapping {label} membership")
        groups.append(set(cells))
        seen.update(cells)
    return groups


def disjoint_balance(direct, fixture, projected):
    from inspect_b10_immediate_r08 import sealed_balance
    support = fixture.regions["disjoint"]
    index = group_sets(direct["coarseGroups"], "coarse").index(support)
    return sealed_balance(direct, projected[index], support, index)


def validate_disjoint_support(direct, fixture):
    disjoint = fixture.regions["disjoint"]
    duct = group_sets(direct.get("ductGroups"), "duct")
    coarse = group_sets(direct.get("coarseGroups"), "coarse")
    need(disjoint in coarse and all(disjoint.isdisjoint(group) for group in duct)
         and disjoint.isdisjoint(direct["portCells"]), "BIndependent unrelated room support")
    for cell in disjoint:
        need(direct["mask"][cell] > 0 and direct["beta"][cell] == 0,
             "BIndependent unrelated room active sealed row")
        for neighbor, field, index in ((cell-1, "x", cell-1), (cell+1, "x", cell),
                                       (cell-SIZE, "z", cell-SIZE), (cell+SIZE, "z", cell)):
            need(neighbor in disjoint or direct[field][index] == 0,
                 "BIndependent unrelated room boundary crosses an active face")
    return len(disjoint)


def validate_independent_vent_groups(direct, is_open, fixture):
    rooms = fixture.regions
    vent = {fixture.vent_cell}
    duct = group_sets(direct.get("ductGroups"), "duct")
    coarse = group_sets(direct.get("coarseGroups"), "coarse")
    target = rooms["B"] | rooms["bathroom"] | vent if is_open else rooms["B"]
    need({frozenset(group) for group in duct} ==
         {frozenset(group) for group in (rooms["ductRoom"], rooms["A"], target)},
         "BIndependent exact vent-dependent duct support")
    required = list(rooms.values()) + ([vent] if is_open else [])
    need(all(group in coarse for group in required)
         and (is_open or all(group.isdisjoint(vent) for group in coarse)),
         "BIndependent exact vent-dependent joint support")
    return dict(ductGroupCells=list(map(len, duct)), coarseGroupCells=list(map(len, coarse)),
                unrelatedRoomCells=validate_disjoint_support(direct, fixture))

import copy
import unittest
from inspect_b07b_accounting import validate, compare, REGIONS, FIELDS, SOURCE_STAGES, STATE_STAGES, USE_STAGES, QUEUE_STAGES


class AccountingTests(unittest.TestCase):
    def fixture(self):
        clock = {"launchTicks": [6], "initialState": {"trajectory.csv": {r: {"cells": 5} for r in REGIONS}}}
        row = {"cycle": "1", "launchTick": "6"}
        return dict(
            sources=[dict(row, stage=s, field=f, sha256="a"*64, cells="62500", total="0", **{r: "0" for r in REGIONS}) for s in SOURCE_STAGES for f in FIELDS],
            state=[dict(row, stage=s, region=r, cells="5", gaugePaSum="0", tempCSum="100", moistureSum="1") for s in STATE_STAGES for r in REGIONS],
            use=[dict(row, stage=s, elapsedTicks="6", dt=".2", ambientPa="101325", ambientTempC="20", ambientHumidity=".5", ambientWindX="0", ambientWindZ="0", pressureAcceleration="1", sunPower="0", beamCount="0", shaftCount="0", airMoverCount="0") for s in USE_STAGES],
            queue=[dict(row, stage=s, port=str(g), dt=".2", substeps="1", standardFlow="1" if g==0 else "-1", portAbsPa="101325", nodeAmountSum="1", speciesCount="-1" if s=="enqueue" else "1") for s in QUEUE_STAGES for g in range(2)],
            thermal=[dict(row, port=str(g), field=f, eligible="1", sourceValue="20", outContent="1", proposedContent=".1", acceptedContent=".099") for g in range(2) for f in FIELDS[:2]],
            gas=[dict(row, stage="visit", species64="QQ==", port="-1", cell="-1", requested="0", before="0", after="0"), dict(row, stage="take", species64="QQ==", port="0", cell="10", requested=".3", before="1", after=".75")]), clock

    def test_valid_and_hold(self):
        t,c = self.fixture(); r=validate(t,c)
        self.assertEqual(r["gasWrites"]["A"]["take"], .25)
        self.assertEqual(r["gasWrites"]["A"]["requestedTake"], .3)
        self.assertFalse(compare([r,r,r])["acceptedTransportLedgerComplete"])

    def test_missing(self):
        for name in ("sources", "state", "use", "queue", "thermal"):
            t,c=self.fixture(); t[name].pop()
            with self.assertRaises(ValueError): validate(t,c)

    def test_duplicate(self):
        t,c=self.fixture(); t["sources"].append(t["sources"][0])
        with self.assertRaises(ValueError): validate(t,c)

    def test_clock(self):
        t,c=self.fixture(); t["state"][0]["launchTick"]="7"
        with self.assertRaises(ValueError): validate(t,c)

    def test_nonfinite(self):
        t,c=self.fixture(); t["thermal"][0]["acceptedContent"]="NaN"
        with self.assertRaises(ValueError): validate(t,c)

    def test_queue_mismatch(self):
        t,c=self.fixture(); t["queue"][-1]["standardFlow"]="3"
        with self.assertRaises(ValueError): validate(t,c)

    def test_gas_without_visit(self):
        t,c=self.fixture(); t["gas"].pop(0)
        with self.assertRaises(ValueError): validate(t,c)

    def test_missing_all_gas(self):
        t,c=self.fixture(); t["gas"].clear()
        with self.assertRaises(ValueError): validate(t,c)

    def test_duplicate_gas_write(self):
        t,c=self.fixture(); t["gas"].append(t["gas"][-1])
        with self.assertRaises(ValueError): validate(t,c)

    def test_digest_difference_not_failure(self):
        t,c=self.fixture(); r=validate(t,c); other=copy.deepcopy(r); other["sourceDigests"][next(iter(other["sourceDigests"]))]="b"*64
        self.assertEqual(compare([r,other,r])["sameSourceDigestCounts"][1]["matching"], 11)

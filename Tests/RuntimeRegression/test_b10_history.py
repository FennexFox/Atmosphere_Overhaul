import base64
import hashlib
import struct
import tempfile
import unittest
from pathlib import Path

from audit_b10_history import COMPONENT, decode_history, map_component, mapped_capture


def signed(body):
    return base64.b64encode(body + hashlib.sha256(body).digest()).decode("ascii")


def species(records):
    encoded = struct.pack("<i", len(records))
    for key, values in records:
        key = key.encode("utf-8")
        size = len(key)
        length = bytes([size]) if size < 128 else bytes([128 | (size & 127), size >> 7])
        encoded += length + key + struct.pack(f"<{len(values)}d", *values)
    return encoded


def body(reference=1, spin=.75, take=.25, concentrations=None):
    nodes = [(12, 0), (13, 2), (14, 2), (24, 2), (36, 2), (48, 2)]
    grilles = [(i, cell, cell, 0, 0) for i, cell in enumerate((14, 24, 36, 48), 1)]
    metadata = struct.pack("<6i", 1, 0, 388, 12, 10, len(nodes))
    metadata += b"".join(struct.pack("<iB", *node) for node in nodes)
    metadata += b"".join(struct.pack("<5i", *grille) for grille in grilles)
    metadata += struct.pack("<9iB", 5, 13, 1, 0, 1, 3, 0, 1, 2, reference)
    values = [x for x in (20, 5, 0, 21, 100000, .5) for _ in nodes]
    values += [-.1, .1, 0, 0, -.1, .1, 0, 0, 1, 1, 1, 1, .1, .1, 1, spin]
    if reference:
        values += [.5] * len(nodes)
    return (metadata + struct.pack(f"<{len(values)}d", *values)
            + species(concentrations if concentrations is not None else [("AO_BlindSmoke", [3] * len(nodes))])
            + species([("AO_BlindSmoke", [0, take, 0, 0])]))


class HistoryTests(unittest.TestCase):
    def test_mapped_capture_requires_both_owners_and_unheld_partial(self):
        run = dict(b10Save="Capture", b10MapOwner="FullFan", b10Delivery="R07Bridge")
        launch = dict(run, b10PartialDelivery=True)
        self.assertTrue(mapped_capture(launch, run))
        self.assertFalse(mapped_capture({}, {}))
        for a, b in (({}, run), (launch, {}), (run, run),
                     (launch, dict(run, b10MicIntervalGate=True)), (launch, dict(run, b10MapOwner="OpenFan"))):
            with self.assertRaises(ValueError):
                mapped_capture(a, b)

    def test_decode_ordered_payload_and_amounts(self):
        history = decode_history(signed(body()))
        self.assertEqual((history.map_id, history.tick, history.width, history.height), (0, 388, 12, 10))
        self.assertEqual(history.fan, (5, 13, 1, 0))
        self.assertEqual(history.chains, ((0, 1, 2),))
        self.assertEqual(history.fields["amountReference"], (.5,) * 6)
        self.assertEqual(history.fields["spin"], (.75,))
        self.assertEqual(history.take["AO_BlindSmoke"], (0, .25, 0, 0))
        self.assertEqual(history.concentration["AO_BlindSmoke"], (3,) * 6)
        self.assertNotIn("amountReference", decode_history(signed(body(reference=0))).fields)

    def test_checksum_bitflip_and_noncanonical_encoding(self):
        text = signed(body())
        binary = bytearray(base64.b64decode(text))
        binary[10] ^= 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            decode_history(base64.b64encode(binary).decode("ascii"))
        with self.assertRaisesRegex(ValueError, "base64"):
            decode_history(text + "\n")
        with self.assertRaisesRegex(ValueError, "base64"):
            decode_history(text + "=")

    def test_recomputed_checksum_cannot_bypass_state_checks(self):
        for wire, message in (
            (body(reference=2), "amount reference flag"),
            (body(spin=1.001), "fan spin"),
            (body(take=1.001), "take remainder"),
            (body(spin=float("nan")), "nonfinite"),
            (body()[:-1], "truncated"),
            (body() + b"\0", "trailing"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                decode_history(signed(wire))

    def test_species_string_lengths_and_ordinal_order(self):
        wide = "\N{LATIN SMALL LETTER E WITH ACUTE}" * 128
        history = decode_history(signed(body(concentrations=[(wide, [2] * 6)])))
        self.assertIn(wide, history.concentration)
        for keys in (("B", "A"), ("A", "A")):
            with self.subTest(keys=keys), self.assertRaisesRegex(ValueError, "duplicate or unordered"):
                decode_history(signed(body(concentrations=[(name, [2] * 6) for name in keys])))

    def test_history_xml_must_have_one_exact_tag_in_owner(self):
        content = signed(body())
        tag = f"<aoDuctHistory>{content}</aoDuctHistory>"
        prefix = f'<savegame><game><maps><li><components><li Class="{COMPONENT}">'
        suffix = "</li></components></li></maps></game></savegame>"
        with tempfile.TemporaryDirectory() as path:
            save = Path(path) / "checkpoint.rws"
            save.write_text(prefix + tag + suffix, encoding="ascii")
            _, _, owner = map_component(save, content)
            self.assertEqual(owner.findtext("aoDuctHistory"), content)
            for markup in (tag + tag, tag.replace(content, content + " "), ""):
                save.write_text(prefix + markup + suffix, encoding="ascii")
                with self.assertRaisesRegex(ValueError, "XML and history sidecar differ"):
                    map_component(save, content)


if __name__ == "__main__":
    unittest.main()

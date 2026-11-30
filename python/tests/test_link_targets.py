"""A link names one layer of one map, even when two maps draw a layer of the same name."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import pyautark as ak

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "python" / "osm_layers_workspaces.py"


def _example():
    """The two-workspace example: Battery Park City and the Financial District each draw a layer called `roads`."""
    module_spec = importlib.util.spec_from_file_location("example_osm_layers_workspaces", EXAMPLE)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    return module


class LinkTargetTests(unittest.TestCase):
    def setUp(self) -> None:
        example = _example()
        self.battery = example.area_map(example.battery_park)
        self.financial = example.area_map(example.financial_district)
        self.data = [example.battery_park, example.financial_district]
        self.brush = ak.interval("brush")
        self.histogram = ak.Histogram(
            example.battery_park.layer_source("roads"), x="length", selection=self.brush, workspace="battery_park_city",
        )
        self.battery_roads = next(layer for layer in self.battery.layers if layer.id == "roads")

    def links(self, target: object, maps: list[ak.Map]) -> list[dict[str, str]]:
        spec = ak.Spec(data=self.data, views=[*maps, self.histogram], links=[ak.Link(self.brush, target)])
        return spec.to_dict()["links"]

    def test_an_explicit_target_resolves_the_same_in_either_map_order(self) -> None:
        expected = [{"source": "brush", "target": "battery_park_city", "layer": "roads"}]
        for maps in ([self.battery, self.financial], [self.financial, self.battery]):
            for target in (self.battery_roads, (self.battery, "roads"), ("battery_park_city", "roads"),
                           (self.battery, self.battery_roads)):
                with self.subTest(order=[m.name for m in maps], target=target if isinstance(target, str) else type(target).__name__):
                    self.assertEqual(self.links(target, maps), expected)

    def test_an_ambiguous_layer_name_lists_the_maps(self) -> None:
        for maps in ([self.battery, self.financial], [self.financial, self.battery]):
            with self.assertRaisesRegex(ValueError, r"more than one map draws \('(battery_park_city|financial_district)', '(battery_park_city|financial_district)'\)"):
                self.links("roads", maps)

    def test_a_layer_name_one_map_draws_still_works(self) -> None:
        only = ak.Map([ak.Layer("hoods", id="hoods_layer")], name="city")
        self.assertEqual(self.links("hoods_layer", [only, self.battery]),
                         [{"source": "brush", "target": "city", "layer": "hoods_layer"}])
        # A layer without an id is known by its table, as UrbanSpec names it.
        untitled = ak.Map([ak.Layer("parcels")], name="parcels_map")
        self.assertEqual(self.links("parcels", [untitled]), [{"source": "brush", "target": "parcels_map", "layer": "parcels"}])

    def test_a_target_outside_the_spec_is_refused(self) -> None:
        with self.assertRaisesRegex(ValueError, "map 'elsewhere'"):
            self.links(("elsewhere", "roads"), [self.battery, self.financial])
        with self.assertRaisesRegex(ValueError, "layer 'trees' of map 'battery_park_city'"):
            self.links((self.battery, "trees"), [self.battery, self.financial])
        with self.assertRaisesRegex(ValueError, "which no map declares"):
            self.links(ak.Layer("nowhere", id="ghost"), [self.battery])
        with self.assertRaisesRegex(TypeError, r"\(map, layer\)"):
            self.links((self.battery,), [self.battery])

    def test_one_layer_object_in_two_maps_is_ambiguous(self) -> None:
        shared = ak.Layer("hoods", id="hoods")
        first, second = ak.Map([shared], name="left"), ak.Map([shared], name="right")
        with self.assertRaisesRegex(ValueError, "more than one map"):
            self.links(shared, [first, second])
        self.assertEqual(self.links((second, shared), [first, second]),
                         [{"source": "brush", "target": "right", "layer": "hoods"}])


if __name__ == "__main__":
    unittest.main()

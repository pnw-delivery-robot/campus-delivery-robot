"""tests/route_numbers_check.py catches wrong numbers however they are written: python -m pytest -q tests/route_numbers_test.py"""
import pytest
from route_numbers_check import graph_numbers, problems

MAP = (325.51, 285, 678)


@pytest.mark.parametrize("text", [
    "SULB → Calumet Hall is 276 m.", "SULB to Calumet Hall is 276m.", "The route is 364 meters long.", "The route: 364 metres.",
    "A 364-metre route.", "The way from Calumet Hall to the Student Union\nis 356.2 m.", "The route is 364&nbsp;m.", "Route | the route, 324 m |",
    "277 nodes, 678 edges", "285 nodes (doors),\n662 directed edges", "279 points, 666 links",
])
def test_a_wrong_number_is_found(text):
    assert len(problems(text, *MAP)) == 1


@pytest.mark.parametrize("text", [
    "SULB → Calumet Hall is 325.5 m.", "The route is 325 meters, or 326m rounded up.", "285 nodes, 678 directed edges",
    "The route turns after 84 m.", "The lawn is 364 m2 beside the route.", "The route costs $370 more.", "The dorms are 420 m away.",
    "Streets go on 420 m past the committed route graph.",
])
def test_right_and_unrelated_numbers_pass(text):
    assert problems(text, *MAP) == []


def test_the_line_of_the_number_is_given():
    assert problems("One.\n\nThe route is\n276 m.", *MAP)[0][0] == 4


def test_the_shortest_way_stays_outdoors():
    def node(i, name=None):
        return {"geometry": {"type": "Point"}, "properties": {"id": i, **({"metadata": {"name": name}} if name else {})}}

    def edge(a, b, metres, **more):
        return {"geometry": {"type": "MultiLineString"}, "properties": {"startid": a, "endid": b, "metadata": {"length_m": metres, **more}}}
    features = [node(0, "SULB"), node(1), node(2, "Calumet Hall"), edge(0, 2, 10, indoor=True), edge(0, 1, 20), edge(1, 2, 30), edge(0, 2, 60)]
    assert graph_numbers({"features": features}) == (50, 3, 4)

import pytest

import pyautark as ak


def frames():
    return ak.GeoParquet("frames", url="https://example.org/frames.parquet")


def test_aggregate_with_defaults():
    assert ak.Layer(frames()).aggregate().to_dict()["aggregate"] == {}


def test_aggregate_with_options():
    layer = ak.Layer(frames()).aggregate(15, pixels=32, colors="interpolateViridis", opacity=0.6).to_dict()
    assert layer["aggregate"] == {"belowZoom": 15, "pixels": 32, "colorMapInterpolator": "interpolateViridis", "opacity": 0.6}


def test_no_aggregate():
    assert "aggregate" not in ak.Layer(frames()).to_dict()


@pytest.mark.parametrize("kwargs", [{"below_zoom": 0}, {"below_zoom": 25}, {"pixels": 3}, {"opacity": 0}, {"opacity": 1.5}, {"colors": "schemeSet1"}])
def test_refuses_values_out_of_range(kwargs):
    with pytest.raises(ValueError):
        ak.Layer(frames()).aggregate(**kwargs)


def test_refuses_values_that_are_not_numbers():
    with pytest.raises(TypeError):
        ak.Layer(frames()).aggregate(pixels="24")
    with pytest.raises(TypeError):
        ak.Layer(frames()).aggregate(True)


def test_the_spec_validates_against_the_schema():
    source = frames()
    layer = ak.Layer(source).aggregate(15, pixels=32)
    pytest.importorskip("jsonschema")
    ak.Spec(data=[source], views=[ak.Map(layers=[layer])]).validate()

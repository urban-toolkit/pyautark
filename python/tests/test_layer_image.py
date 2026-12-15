import pytest

import pyautark as ak


def frames():
    return ak.GeoParquet("frames", url="https://example.org/frames.parquet")


def test_image_sets_url_caption_and_picking():
    layer = ak.Layer(frames()).image("images/{path}", caption="{frame_id} · {captured_at}").to_dict()
    assert layer["image"] == {"url": "images/{path}", "caption": "{frame_id} · {captured_at}"}
    assert layer["isPick"] is True


def test_image_without_caption():
    layer = ak.Layer(frames()).image("{image_url}").to_dict()
    assert layer["image"] == {"url": "{image_url}"}


def test_no_image_no_pick():
    layer = ak.Layer(frames()).to_dict()
    assert "image" not in layer and "isPick" not in layer


@pytest.mark.parametrize("url", ["images/a.jpg", "", None])
def test_url_must_name_a_column(url):
    with pytest.raises(ValueError):
        ak.Layer(frames()).image(url)


def test_caption_must_be_text():
    with pytest.raises(TypeError):
        ak.Layer(frames()).image("{u}", caption=3)


def test_the_spec_validates_against_the_schema():
    source = frames()
    layer = ak.Layer(source).image("images/{path}", caption="{frame_id}")
    pytest.importorskip("jsonschema")
    ak.Spec(data=[source], views=[ak.Map(layers=[layer])]).validate()

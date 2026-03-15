# tests/test_render.py
from render import markdown_to_html

def test_output_is_html():
    html = markdown_to_html("# Title\n\nsome text")
    assert "<h1>" in html
    assert "some text" in html

def test_output_has_newspaper_css():
    html = markdown_to_html("# Title")
    assert "Georgia" in html
    assert "font-family" in html

def test_output_is_complete_html_document():
    html = markdown_to_html("# Title")
    assert "<!DOCTYPE html>" in html
    assert "</html>" in html

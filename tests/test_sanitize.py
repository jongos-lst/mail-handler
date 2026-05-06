"""Tests for the email body sanitizer.

The sanitizer is the privacy boundary between sender HTML and our renderer.
A regression here can re-enable tracking-pixel bypass via CSS, so test the
exact properties that have caused issues in the past.
"""

from __future__ import annotations

from api.services.sanitize import sanitize_html


class TestCssAllowlist:
    def test_strips_background_image_url(self):
        # If `background-image: url(...)` survives, a sender can plant a
        # tracking pixel that bypasses the show-images gate (the gate only
        # rewrites `<img src=...>`).
        html = '<div style="background-image:url(https://tracker.example/p.gif)">x</div>'
        out = sanitize_html(html)
        assert out is not None
        assert "tracker.example" not in out
        assert "background-image" not in out

    def test_strips_background_shorthand_url(self):
        # The shorthand `background: ...` accepts a url() too.
        html = '<div style="background: url(https://tracker.example/p.gif) red">x</div>'
        out = sanitize_html(html)
        assert out is not None
        assert "tracker.example" not in out

    def test_strips_list_style_image_url(self):
        html = '<ul style="list-style-image:url(https://tracker.example/p.gif)"><li>a</li></ul>'
        out = sanitize_html(html)
        assert out is not None
        assert "tracker.example" not in out

    def test_keeps_background_color(self):
        html = '<div style="background-color:#ff0">x</div>'
        out = sanitize_html(html)
        assert out is not None
        assert "background-color" in out

    def test_keeps_padding_longhand(self):
        # Common in marketing emails — must survive after the allowlist
        # widening that landed in the email-rendering pass.
        html = '<table><tr><td style="padding-top:10px;padding-bottom:10px">x</td></tr></table>'
        out = sanitize_html(html)
        assert out is not None
        assert "padding-top" in out
        assert "padding-bottom" in out

    def test_keeps_text_align(self):
        html = '<p style="text-align:center">centered</p>'
        out = sanitize_html(html)
        assert out is not None
        assert "text-align" in out


class TestTagAllowlist:
    def test_strips_script_tag(self):
        # bleach drops the <script> *tag*; the inner text is harmless without
        # an executor so we don't assert on it.
        html = '<script>alert(1)</script><p>safe</p>'
        out = sanitize_html(html) or ""
        assert "<script" not in out
        assert "<p>safe</p>" in out

    def test_strips_event_handlers(self):
        html = '<a href="#" onclick="alert(1)">x</a>'
        out = sanitize_html(html) or ""
        assert "onclick" not in out

    def test_keeps_center_and_font(self):
        # Both legacy tags are common in marketing/transactional mail and
        # must pass through.
        html = '<center><font color="red">hi</font></center>'
        out = sanitize_html(html) or ""
        assert "<center>" in out
        assert "<font" in out

    def test_keeps_table_layout(self):
        html = '<table width="600"><tr><td>x</td></tr></table>'
        out = sanitize_html(html) or ""
        assert "<table" in out
        assert 'width="600"' in out


class TestEdgeCases:
    def test_none_input(self):
        assert sanitize_html(None) is None

    def test_empty_input(self):
        assert sanitize_html("") is None

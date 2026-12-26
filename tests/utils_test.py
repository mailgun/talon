# coding:utf-8

from __future__ import absolute_import

import pytest

from talon import utils as u
from . import *


def test_get_delimiter() -> None:
    assert '\r\n' == u.get_delimiter('abc\r\n123')
    assert '\n' == u.get_delimiter('abc\n123')
    assert '\n' == u.get_delimiter('abc')


def test_html_to_text() -> None:
    html = """<body>
<p>Hello world!</p>
<br>
<ul>
<li>One!</li>
<li>Two</li>
</ul>
<p>
Haha
</p>
</body>"""
    text = u.html_to_text(html)
    assert "Hello world! \n\n  * One! \n  * Two \nHaha" == text
    assert "привет!" == u.html_to_text("<b>привет!</b>")

    html = '<body><br/><br/>Hi</body>'
    assert 'Hi' == u.html_to_text(html)

    html = """Hi
<style type="text/css">

div, p, li {

font: 13px 'Lucida Grande', Arial, sans-serif;

}
</style>

<style type="text/css">

h1 {

font: 13px 'Lucida Grande', Arial, sans-serif;

}
</style>"""
    assert 'Hi' == u.html_to_text(html)

    html = """<div>
<!-- COMMENT 1 -->
<span>TEXT 1</span>
<p>TEXT 2 <!-- COMMENT 2 --></p>
</div>"""
    assert 'TEXT 1 \nTEXT 2' == u.html_to_text(html)


def test_comment_no_parent() -> None:
    s = '<!-- COMMENT 1 --> no comment'
    d = u.html_document_fromstring(s)
    assert "no comment" == u.html_tree_to_text(d)


@patch.object(u, 'html_fromstring', Mock(return_value=None))
def test_bad_html_to_text() -> None:
    bad_html = "one<br>two<br>three"
    assert u.html_to_text(bad_html) is None


# characters that XML forbids and lxml refuses, raw and as references
FORBIDDEN = ['\x01', '\x0b', '\x0c', '\x1b', '\x1f', '\ufffe', '\uffff', '\ud800',
             '&#1;', '&#11;', '&#11', '&#0011;', '&#12;', '&#31;', '&#65535;',
             '&#x1;', '&#xb;', '&#X0B;', '&#x1F;', '&#xFFFE;', '&#xD800;', '&#0;']


@pytest.mark.parametrize('char', FORBIDDEN)
def test_html_with_forbidden_characters(char: str) -> None:
    html = '<p title="a%sb">Hello%s world!</p>' % (char, char)
    for parse in (u.html_fromstring, u.html_document_fromstring):
        text = u.html_tree_to_text(parse(html)).replace('\ufffd', ' ')
        assert ['Hello', 'world!'] == text.split()


@pytest.mark.parametrize('html, text', [
    ('a&#9;b', 'a\tb'), ('&#110;&#111;', 'no'), ('hi&#x1F600;', 'hi\U0001f600'),
    ('&#233;&#xe9;', '\xe9\xe9'), ('&amp;#11;', '&#11;'), ('5&#x20AC;', '5\u20ac'),
    ('5&#128;', '5\u20ac')])
def test_html_keeps_other_characters(html: str, text: str) -> None:
    assert text == u.html_to_text('<p>%s</p>' % html)

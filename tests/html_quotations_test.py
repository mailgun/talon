# -*- coding: utf-8 -*-

from __future__ import absolute_import

from html import unescape
from typing import Any

# noinspection PyUnresolvedReferences
import re
from unittest.mock import Mock, patch

from tests.fixtures import (OLK_SRC_BODY_SECTION,
                            REPLY_QUOTATIONS_SHARE_BLOCK,
                            REPLY_SEPARATED_BY_HR)
from talon import html_quotations, quotations, utils as u

RE_WHITESPACE = re.compile(r"\s")
RE_DOUBLE_WHITESPACE = re.compile(r"\s")


def test_quotation_splitter_inside_blockquote() -> None:
    msg_body = """Reply
<blockquote>

  <div>
    On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
  </div>

  <div>
    Test
  </div>

</blockquote>"""

    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_reply_prose_is_not_an_html_quotation() -> None:
    body = ("<p>Hello.</p><p>On Monday, I sent you the receipt.</p>"
            "<p>Can you follow up?</p>")
    assert quotations.extract_from_html(body) == body
    assert quotations.extract_quotation_html(body) == ""


def test_html_sender_after_skrev() -> None:
    reply = "<p>På mandag, skrev jeg følgende:</p>"
    quote = ("<div>På mandag, 1. des. 2026 kl. 10:00, skrev "
             "Jane &lt;j@a.org&gt;:</div><p>Any updates?</p>")
    body = reply + quote
    assert unescape(quotations.extract_from_html(body)) == (
        "<html><head></head><body>" + reply + "</body></html>")
    assert unescape(quotations.extract_quotation_html(body)) == unescape(quote)


def test_quotation_splitter_outside_blockquote() -> None:
    msg_body = """Reply

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<blockquote>
  <div>
    Test
  </div>
</blockquote>
"""
    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_regular_blockquote() -> None:
    msg_body = """Reply
<blockquote>Regular</blockquote>

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<blockquote>
  <div>
    <blockquote>Nested</blockquote>
  </div>
</blockquote>
"""
    assert "<html><head></head><body>Reply<blockquote>Regular</blockquote></body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_no_blockquote() -> None:
    msg_body = """
<html>
<body>
Reply

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<div>
  Test
</div>
</body>
</html>
"""

    reply = """
<html>
<head></head>
<body>
Reply

</body></html>"""
    assert RE_WHITESPACE.sub('', reply) == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_empty_body() -> None:
    assert '' == quotations.extract_from_html('')


def test_validate_output_html() -> None:
    msg_body = """Reply
<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:

    <blockquote>
      <div>
        Test
      </div>
    </blockquote>
</div>

<div/>
"""
    out = quotations.extract_from_html(msg_body)
    assert '<html>' in out and '</html>' in out, \
        'Invalid HTML - <html>/</html> tag not present'
    assert '<div/>' not in out, \
        'Invalid HTML output - <div/> element is not valid'


def test_gmail_quote() -> None:
    msg_body = """Reply
<div class="gmail_quote">
  <div class="gmail_quote">
    On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
    <div>
      Test
    </div>
  </div>
</div>"""
    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_gmail_quote_compact() -> None:
    msg_body = 'Reply' \
               '<div class="gmail_quote">' \
               '<div class="gmail_quote">On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:' \
               '<div>Test</div>' \
               '</div>' \
               '</div>'
    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_gmail_quote_wrapping_body_keeps_content() -> None:
    """Gmail nested quote wrappers around the body must not strip the message.

    Gmail sometimes wraps the current compose (often a signature template)
    in div.gmail_quote / gmail_quote_container with only a greeting outside.
    Cutting that node would leave almost no readable text.
    """
    msg_body = (
        '<div dir="ltr">'
        '<div><span style="background-color:transparent">Heather,</span></div>'
        '<div class="gmail_quote gmail_quote_container">'
        '<div dir="ltr"><div class="gmail_quote">'
        '<div dir="ltr" class="gmail_signature" data-smartmail="gmail_signature">'
        '<div>Thank you for applying to our Production Associate opportunity '
        'here at Waites Sensor Technologies! I reviewed your resume and would '
        'love to schedule some time to learn more about your background.</div>'
        '<div>What is your availability for a phone call next week?</div>'
        '</div></div></div></div></div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert 'Thank you for applying' in extracted
    assert 'availability for a phone call' in extracted
    assert 'Heather,' in extracted


def test_gmail_quote_entire_body_is_kept() -> None:
    """A gmail_quote that wraps the whole message is not cut."""
    msg_body = (
        '<div class="gmail_quote">'
        '<div>Thank you for applying to our Production Associate opportunity.</div>'
        '</div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert 'Thank you for applying' in extracted


def test_gmail_quote_short_reply_to_long_quote() -> None:
    """A short reply to a real Gmail quote is still stripped."""
    quoted = 'Quoted paragraph from the previous message. ' * 20
    msg_body = (
        'OK'
        '<div class="gmail_quote">'
        '<div class="gmail_attr">On Mon, Apr 2, 2012 at 6:26 PM, Bob wrote:</div>'
        '<blockquote class="gmail_quote">'
        '<div>' + quoted + '</div>'
        '</blockquote>'
        '</div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert "<html><head></head><body>OK</body></html>" == \
        RE_WHITESPACE.sub('', extracted)
    assert 'Quoted paragraph' not in extracted


def test_gmail_quote_blockquote() -> None:
    msg_body = """Message
<blockquote class="gmail_quote">
  <div class="gmail_default">
    My name is William Shakespeare.
    <br/>
  </div>
</blockquote>"""
    assert RE_WHITESPACE.sub('', msg_body) == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_yahoo_quote() -> None:
    msg_body = """Reply
<div id="yahoo_quoted_0033794750" class="yahoo_quoted">
    <div style="font-family:'Helvetica Neue', Helvetica, Arial, sans-serif;font-size:13px;color:#26282a;">
        <div>
            On Tuesday, June 4, 2019, 5:41:43 PM PDT, John Smith &lt;jsmith@example.com&gt; wrote:
        </div>
        <div><br></div>
        <div><br></div>
        <div>
            <div id="yiv3423441790">
                <div dir="ltr">Test</div>
            </div>
        </div>
    </div>
</div>
"""
    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_yahoo_quote_wrapping_body_keeps_content() -> None:
    """Yahoo quote wrappers around the body must not strip the message."""
    msg_body = (
        '<div dir="ltr">'
        '<div><span style="background-color:transparent">Heather,</span></div>'
        '<div class="yahoo_quoted" id="yahoo_quoted_0033794750">'
        '<div>Thank you for applying to our Production Associate opportunity '
        'here at Example Sensor Technologies! I reviewed your resume and would '
        'love to schedule some time to learn more about your background.</div>'
        '<div>What is your availability for a phone call next week?</div>'
        '</div></div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert 'Thank you for applying' in extracted
    assert 'availability for a phone call' in extracted
    assert 'Heather,' in extracted


def test_yahoo_quote_entire_body_is_kept() -> None:
    """A yahoo_quoted that wraps the whole message is not cut."""
    msg_body = (
        '<div class="yahoo_quoted">'
        '<div>Thank you for applying to our Production Associate opportunity.</div>'
        '</div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert 'Thank you for applying' in extracted


def test_yahoo_quote_short_reply_to_long_quote() -> None:
    """A short reply to a real Yahoo quote is still stripped."""
    quoted = 'Quoted paragraph from the previous message. ' * 20
    msg_body = (
        'OK'
        '<div class="yahoo_quoted" id="yahoo_quoted_0033794750">'
        '<div>On Monday, April 2, 2012, Bob wrote:</div>'
        '<div>' + quoted + '</div>'
        '</div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert "<html><head></head><body>OK</body></html>" == \
        RE_WHITESPACE.sub('', extracted)
    assert 'Quoted paragraph' not in extracted


def test_yahoo_forwarded_msg() -> None:
    """Forwarded Yahoo mail keeps the forwarded body (header is in a child)."""
    msg_body = (
        '<div dir="ltr"><br>'
        '<div class="yahoo_quoted" id="yahoo_quoted_0033794750">'
        '<div>---------- Forwarded message ----------<br>'
        'From: Bob &lt;bob@example.com&gt;</div>'
        '<div>eom</div>'
        '</div><br></div>'
    )
    extracted = quotations.extract_from_html(msg_body)
    assert RE_WHITESPACE.sub('', msg_body) == RE_WHITESPACE.sub('', extracted)
    assert 'Forwarded message' in extracted
    assert 'eom' in extracted


def test_unicode_in_reply() -> None:
    msg_body = """Reply \xa0 \xa0 Text<br>

<div>
  <br>
</div>

<blockquote>
  Quote
</blockquote>"""

    assert "<html><head></head><body>Reply&#160;&#160;Text<br><div><br></div>" \
        "</body></html>" == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_blockquote_disclaimer() -> None:
    msg_body = """
<html>
  <body>
  <div>
    <div>
      message
    </div>
    <blockquote>
      Quote
    </blockquote>
  </div>
  <div>
    disclaimer
  </div>
  </body>
</html>
"""

    stripped_html = """
<html>
  <head></head>
  <body>
  <div>
    <div>
      message
    </div>
  </div>
  <div>
    disclaimer
  </div>
  </body>
</html>
"""
    assert RE_WHITESPACE.sub('', stripped_html) == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_date_block() -> None:
    msg_body = """
<div>
  message<br>
  <div>
    <hr>
    Date: Fri, 23 Mar 2012 12:35:31 -0600<br>
    To: <a href="mailto:bob@example.com">bob@example.com</a><br>
    From: <a href="mailto:rob@example.com">rob@example.com</a><br>
    Subject: You Have New Mail From Mary!<br><br>

    text
  </div>
</div>
"""
    assert '<html><head></head><body><div>message<br></div></body></html>' == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_from_block() -> None:
    msg_body = """<div>
message<br>
<div>
<hr>
From: <a href="mailto:bob@example.com">bob@example.com</a><br>
Date: Fri, 23 Mar 2012 12:35:31 -0600<br>
To: <a href="mailto:rob@example.com">rob@example.com</a><br>
Subject: You Have New Mail From Mary!<br><br>

text
</div></div>
"""
    assert '<html><head></head><body><div>message<br></div></body></html>' == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_reply_shares_div_with_from_block() -> None:
    msg_body = '''
<body>
  <div>

    Blah<br><br>

    <hr>Date: Tue, 22 May 2012 18:29:16 -0600<br>
    To: xx@hotmail.ca<br>
    From: quickemail@ashleymadison.com<br>
    Subject: You Have New Mail From x!<br><br>

  </div>
</body>'''
    assert '<html><head></head><body><div>Blah<br><br></div></body></html>' == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def test_reply_quotations_share_block() -> None:
    stripped_html = quotations.extract_from_plain(REPLY_QUOTATIONS_SHARE_BLOCK)
    assert stripped_html
    assert 'From' not in stripped_html


def test_OLK_SRC_BODY_SECTION_stripped() -> None:
    assert '<html><head></head><body><div>Reply</div></body></html>' == \
        RE_WHITESPACE.sub(
            '', quotations.extract_from_html(OLK_SRC_BODY_SECTION))


def test_reply_separated_by_hr() -> None:
    assert '<html><head></head><body><div>Hi<div>there</div></div></body></html>' == \
        RE_WHITESPACE.sub(
            '', quotations.extract_from_html(REPLY_SEPARATED_BY_HR))


def test_from_block_and_quotations_in_separate_divs() -> None:
    msg_body = '''
Reply
<div>
  <hr/>
  <div>
    <font>
      <b>From: bob@example.com</b>
      <b>Date: Thu, 24 Mar 2016 08:07:12 -0700</b>
    </font>
  </div>
  <div>
    Quoted message
  </div>
</div>
'''
    assert '<html><head></head><body>Reply<div><hr></div></body></html>' == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


def extract_reply_and_check(filename: str) -> None:
    import sys
    kwargs: dict[str, Any] = {}
    if sys.version_info > (3, 0):
        kwargs["encoding"] = "utf8"

    f = open(filename, **kwargs)

    msg_body = f.read()
    reply = quotations.extract_from_html(msg_body)
    plain_reply = u.html_to_text(reply)
    assert plain_reply is not None

    assert RE_WHITESPACE.sub('', "Hi. I am fine.\n\nThanks,\nAlex") == \
        RE_WHITESPACE.sub('', plain_reply)


def test_gmail_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/gmail.html")


def test_yahoo_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/yahoo.html")


def test_mail_ru_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/mail_ru.html")


def test_hotmail_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/hotmail.html")


def test_ms_outlook_2003_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/ms_outlook_2003.html")


def test_ms_outlook_2007_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/ms_outlook_2007.html")


def test_ms_outlook_2010_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/ms_outlook_2010.html")


def test_thunderbird_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/thunderbird.html")


def test_windows_mail_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/windows_mail.html")


def test_yandex_ru_reply() -> None:
    extract_reply_and_check("tests/fixtures/html_replies/yandex_ru.html")


def test_CRLF() -> None:
    """CR is not converted to '&#13;'
    """
    symbol = '&#13;'
    extracted = quotations.extract_from_html('<html>\r\n</html>')
    assert symbol not in extracted
    assert '<html></html>' == RE_WHITESPACE.sub('', extracted)

    msg_body = """My
reply
<blockquote>

  <div>
    On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
  </div>

  <div>
    Test
  </div>

</blockquote>"""
    msg_body = msg_body.replace('\n', '\r\n')
    extracted = quotations.extract_from_html(msg_body)
    assert symbol not in extracted
    # Keep new lines otherwise "My reply" becomes one word - "Myreply" 
    assert "<html><head></head><body>My\nreply\n</body></html>" == extracted


def test_gmail_forwarded_msg() -> None:
    msg_body = """<div dir="ltr"><br><div class="gmail_quote">---------- Forwarded message ----------<br>From: <b class="gmail_sendername">Bob</b> <span dir="ltr">&lt;<a href="mailto:bob@example.com">bob@example.com</a>&gt;</span><br>Date: Fri, Feb 11, 2010 at 5:59 PM<br>Subject: Bob WFH today<br>To: Mary &lt;<a href="mailto:mary@example.com">mary@example.com</a>&gt;<br><br><br><div dir="ltr">eom</div>
</div><br></div>"""
    extracted = quotations.extract_from_html(msg_body)
    assert RE_WHITESPACE.sub('', msg_body) == RE_WHITESPACE.sub('', extracted)


def test_readable_html_empty() -> None:
    msg_body = """
<blockquote>
  Reply
  <div>
    On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
  </div>

  <div>
    Test
  </div>

</blockquote>"""

    assert RE_WHITESPACE.sub('', msg_body) == \
        RE_WHITESPACE.sub('', quotations.extract_from_html(msg_body))


@patch.object(quotations, 'html_document_fromstring', Mock(return_value=None))
def test_bad_html() -> None:
    bad_html = "<html></html>"
    assert bad_html == quotations.extract_from_html(bad_html)


def test_remove_namespaces() -> None:
    msg_body = """
    <html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns="http://www.w3.org/TR/REC-html40">
        <body>
            <o:p>Dear Sir,</o:p>
            <o:p>Thank you for the email.</o:p>
            <blockquote>thing</blockquote>
        </body>
    </html>
    """

    rendered = quotations.extract_from_html(msg_body)

    assert "<p>" in rendered
    assert "xmlns" in rendered

    assert "<o:p>" not in rendered
    assert "<xmlns:o>" not in rendered


_HEADER_AND_BLOCKQUOTE = """Reply

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<blockquote>
  <div>
    Test
  </div>
</blockquote>
"""


@patch.object(html_quotations, 'collect_quotation_fragments',
              wraps=html_quotations.collect_quotation_fragments)
def test_extract_from_html_skips_quotation_collection(
        collect_quotation_fragments: Mock) -> None:
    reply = quotations.extract_from_html(_HEADER_AND_BLOCKQUOTE)
    assert "<html><head></head><body>Reply</body></html>" == \
        RE_WHITESPACE.sub('', reply)
    collect_quotation_fragments.assert_not_called()


@patch.object(html_quotations, 'collect_quotation_fragments',
              wraps=html_quotations.collect_quotation_fragments)
def test_extract_quotation_html_collects_fragments(
        collect_quotation_fragments: Mock) -> None:
    compact = RE_WHITESPACE.sub(
        '', quotations.extract_quotation_html(_HEADER_AND_BLOCKQUOTE))
    assert compact.index('wrote:') < compact.index('<blockquote>')
    assert 'Test' in compact
    assert 'Reply' not in compact
    collect_quotation_fragments.assert_called()


def test_extract_quotation_html_gmail_quote() -> None:
    msg_body = """Reply
<div class="gmail_quote">
  <div class="gmail_quote">
    On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
    <div>
      Test
    </div>
  </div>
</div>"""
    compact = RE_WHITESPACE.sub('', quotations.extract_quotation_html(msg_body))
    assert 'class="gmail_quote"' in compact
    assert 'Test' in compact
    assert 'Reply' not in compact


def test_extract_quotation_html_header_precedes_blockquote() -> None:
    msg_body = """Reply

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<blockquote>
  <div>
    Test
  </div>
</blockquote>
"""
    compact = RE_WHITESPACE.sub('', quotations.extract_quotation_html(msg_body))
    assert compact.index('wrote:') < compact.index('<blockquote>')
    assert 'Test' in compact
    assert 'Reply' not in compact


def test_extract_quotation_html_keeps_non_quote_blockquote() -> None:
    msg_body = """Reply
<blockquote>Regular</blockquote>

<div>
  On 11-Apr-2011, at 6:54 PM, Bob &lt;bob@example.com&gt; wrote:
</div>

<blockquote>
  <div>
    <blockquote>Nested</blockquote>
  </div>
</blockquote>
"""
    compact = RE_WHITESPACE.sub('', quotations.extract_quotation_html(msg_body))
    assert 'Regular' not in compact
    assert 'Nested' in compact


def test_extract_quotation_html_empty_when_quote_is_kept() -> None:
    whole_body = (
        '<div class="gmail_quote">'
        '<div>Thank you for applying to our Production Associate opportunity.</div>'
        '</div>'
    )
    assert '' == quotations.extract_quotation_html(whole_body)

    forwarded = (
        '<div dir="ltr"><br><div class="gmail_quote">'
        '---------- Forwarded message ----------<br>eom'
        '</div><br></div>'
    )
    assert '' == quotations.extract_quotation_html(forwarded)
    assert '' == quotations.extract_quotation_html('')


def test_extract_quotation_html_olk_src_body_section() -> None:
    quotation = quotations.extract_quotation_html(OLK_SRC_BODY_SECTION)
    assert 'OLK_SRC_BODY_SECTION' in quotation
    assert 'Reply' not in RE_WHITESPACE.sub('', quotation)


def test_extract_quotation_html_from_tail_in_shared_div() -> None:
    msg_body = '''
<body>
  <div>

    Blah<br><br>

    <hr>Date: Tue, 22 May 2012 18:29:16 -0600<br>
    To: xx@hotmail.ca<br>
    From: quickemail@ashleymadison.com<br>
    Subject: You Have New Mail From x!<br><br>

  </div>
</body>'''
    quotation = quotations.extract_quotation_html(msg_body)
    compact = RE_WHITESPACE.sub('', quotation)
    assert 'Blah' not in compact
    assert 'From:quickemail@ashleymadison.com' in compact
    assert 'Blah' in quotations.extract_from_html(msg_body)


def test_extract_quotation_html_from_block_siblings() -> None:
    msg_body = '''
Reply
<div>
  <hr/>
  <div>
    <font>
      <b>From: bob@example.com</b>
      <b>Date: Thu, 24 Mar 2016 08:07:12 -0700</b>
    </font>
  </div>
  <div>
    Quoted message
  </div>
</div>
'''
    compact = RE_WHITESPACE.sub('', quotations.extract_quotation_html(msg_body))
    assert 'From:bob@example.com' in compact
    assert 'Quotedmessage' in compact
    assert compact.index('From:') < compact.index('Quotedmessage')


def test_remove_namespaces_skips_comments() -> None:
    tree = u.html_document_fromstring(
        "<div><o:p>Hi</o:p><!-- comment --></div>")

    quotations.remove_namespaces(tree)

    assert [el.tag for el in tree.iter("p")] == ["p"]

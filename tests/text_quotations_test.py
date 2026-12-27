# -*- coding: utf-8 -*-

from __future__ import absolute_import
from . import *
from . fixtures import *

import os

import email.iterators
from email.message import Message
from typing import Iterator
from talon import quotations


@patch.object(quotations, 'MAX_LINES_COUNT', 1)
def test_too_many_lines() -> None:
    msg_body = """Test reply
Hi
-----Original Message-----

Test"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_pattern_on_date_somebody_wrote() -> None:
    msg_body = """Test reply

On 11-Apr-2011, at 6:54 PM, Roman Tkachenko <romant@example.com> wrote:

>
> Test
>
> Roman"""

    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_pattern_ukrainian_date_somebody_wrote() -> None:
    msg_body = """Reply
23 лист. 2015 р. 09:18 "John Smith" <john@example.com> пише:

> Original message"""

    assert "Reply" == quotations.extract_from_plain(msg_body)


def test_ukrainian_wrote_word_without_reply_header_is_preserved() -> None:
    msg_body = "Автор пише: це звичайне речення без заголовка відповіді."

    assert msg_body == quotations.extract_from_plain(msg_body)


def test_pattern_on_date_polymail() -> None:
    msg_body = """Test reply

On Tue, Apr 11, 2017 at 10:07 PM John Smith

<
mailto:John Smith <johnsmith@gmail.com>
> wrote:
Test quoted data
"""

    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_pattern_sent_from_samsung_smb_wrote() -> None:
    msg_body = """Test reply

Sent from Samsung MobileName <address@example.com> wrote:

>
> Test
>
> Roman"""

    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_pattern_on_date_wrote_somebody() -> None:
    assert 'Lorem' == quotations.extract_from_plain(
        """Lorem

Op 13-02-2014 3:18 schreef Julius Caesar <pantheon@rome.com>:

Veniam laborum mlkshk kale chips authentic. Normcore mumblecore laboris, fanny pack readymade eu blog chia pop-up freegan enim master cleanse.
""")


def test_pattern_on_date_somebody_wrote_date_with_slashes() -> None:
    msg_body = """Test reply

On 04/19/2011 07:10 AM, Roman Tkachenko wrote:

>
> Test.
>
> Roman"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_date_time_email_splitter() -> None:
    msg_body = """Test reply

2014-10-17 11:28 GMT+03:00 Postmaster <
postmaster@sandboxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.mailgun.org>:

> First from site
>
    """
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_pattern_on_date_somebody_wrote_allows_space_in_front() -> None:
    msg_body = """Thanks Thanmai
 On Mar 8, 2012 9:59 AM, "Example.com" <
r+7f1b094ceb90e18cca93d53d3703feae@example.com> wrote:


>**
>  Blah-blah-blah"""
    assert "Thanks Thanmai" == quotations.extract_from_plain(msg_body)


def test_pattern_on_date_somebody_sent() -> None:
    msg_body = """Test reply

On 11-Apr-2011, at 6:54 PM, Roman Tkachenko <romant@example.com> sent:

>
> Test
>
> Roman"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_appointment() -> None:
    msg_body = """Response

10/19/2017 @ 9:30 am for physical therapy
Bla
1517 4th Avenue Ste 300
London CA 19129, 555-421-6780

John Doe, FCLS
Mailgun Inc
555-941-0697

From: from@example.com [mailto:from@example.com]
Sent: Wednesday, October 18, 2017 2:05 PM
To: John Doer - SIU <jd@example.com>
Subject: RE: Claim # 5551188-1

Text"""

    expected = """Response

10/19/2017 @ 9:30 am for physical therapy
Bla
1517 4th Avenue Ste 300
London CA 19129, 555-421-6780

John Doe, FCLS
Mailgun Inc
555-941-0697"""
    assert expected == quotations.extract_from_plain(msg_body)


def test_line_starts_with_on() -> None:
    msg_body = """Blah-blah-blah
On blah-blah-blah"""
    assert msg_body == quotations.extract_from_plain(msg_body)


def test_reply_prose_is_not_a_wrote_or_sent_header() -> None:
    for line in (
        "On Monday, I sent you the receipt.",
        "On Monday, I wrote about my order.",
        "On Monday, I gave my consent",
        "On Monday, I placed the order.\nI sent you the receipt.",
        "Le lundi, le client a écrit au service après-vente.",
        "Den artikel, som du skrev, er god.",
        "På mandag, skrev jeg følgende:",
        "På mandag, skrev jeg følgende:\n<j@a.org>:",
    ):
        body = line + "\nCan you follow up?"
        assert quotations.extract_from_plain(body) == body
        assert quotations.extract_quotation_plain(body) == ""


def test_preserve_prose_before_a_real_reply_header() -> None:
    reply = "On Monday, I sent you the receipt."
    quote = "On Tuesday, Sam <sam@example.com> wrote:\r\n> Any updates?"
    for gap in ("\r\n", "\r\n\r\n"):
        body = reply + gap + quote
        assert quotations.extract_from_plain(body) == reply
        assert quotations.extract_quotation_plain(body) == quote


def test_swedish_and_norwegian_sender_after_skrev() -> None:
    reply = "Den artikel, som du skrev, er god."
    for header in (
        "Den mån 1 dec. 2026 kl 10:00, skrev Jane <j@a.org>:",
        "På mandag, 1. des. 2026 kl. 10:00, skrev Jane <j@a.org>:",
        "Den mån 1 dec. 2026 kl 10:00,\nskrev Jane <j@a.org>:",
        "Den mån 1 dec. 2026 kl 10:00, skrev Jane\n<j@a.org>:",
        "På mandag, 1. des. 2026 kl. 10:00, skrev Jane (j@a.org):",
    ):
        quote = header + "\n> Any updates?"
        body = reply + "\n" + quote
        assert quotations.extract_from_plain(body) == reply
        assert quotations.extract_quotation_plain(body) == quote


def test_wrapped_headers_keep_their_original_endings() -> None:
    for header in (
        "On Monday, Sam\n<sam@example.com>wrote:  ",
        "On Monday, Sam <sam@example.com> sent",
        "Le lundi, Sam <sam@example.com> a écrit :",
    ):
        quote = header + "\n> Any updates?"
        body = "I sent the receipt.\n" + quote
        assert quotations.extract_from_plain(body) == "I sent the receipt."
        assert quotations.extract_quotation_plain(body) == quote


def test_reply_and_quotation_splitter_share_line() -> None:
    # reply lines and 'On <date> <person> wrote:' splitter pattern
    # are on the same line
    msg_body = """reply On Wed, Apr 4, 2012 at 3:59 PM, bob@example.com wrote:
> Hi"""
    assert 'reply' == quotations.extract_from_plain(msg_body)

    # test pattern '--- On <date> <person> wrote:' with reply text on
    # the same line
    msg_body = """reply--- On Wed, Apr 4, 2012 at 3:59 PM, me@domain.com wrote:
> Hi"""
    assert 'reply' == quotations.extract_from_plain(msg_body)

    # test pattern '--- On <date> <person> wrote:' with reply text containing
    # '-' symbol
    msg_body = """reply
bla-bla - bla--- On Wed, Apr 4, 2012 at 3:59 PM, me@domain.com wrote:
> Hi"""
    reply = """reply
bla-bla - bla"""

    assert reply == quotations.extract_from_plain(msg_body)


def _check_pattern_original_message(original_message_indicator: str) -> None:
    msg_body = """Test reply

-----{}-----

Test"""
    assert 'Test reply' == quotations.extract_from_plain(
        msg_body.format(original_message_indicator))

def test_english_original_message() -> None:
    _check_pattern_original_message('Original Message')
    _check_pattern_original_message('Reply Message')

def test_french_original_message() -> None:
    _check_pattern_original_message('Message original')

def test_german_original_message() -> None:
    _check_pattern_original_message(u'Ursprüngliche Nachricht')
    _check_pattern_original_message('Antwort Nachricht')

def test_danish_original_message() -> None:
    _check_pattern_original_message('Oprindelig meddelelse')


def test_reply_after_quotations() -> None:
    msg_body = """On 04/19/2011 07:10 AM, Roman Tkachenko wrote:

>
> Test
Test reply"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_android_wrote() -> None:
    msg_body = """Test reply

---- John Smith wrote ----

> quoted
> text
"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_reply_wraps_quotations() -> None:
    msg_body = """Test reply

On 04/19/2011 07:10 AM, Roman Tkachenko wrote:

>
> Test

Regards, Roman"""

    reply = """Test reply

Regards, Roman"""

    assert reply == quotations.extract_from_plain(msg_body)


def test_reply_wraps_nested_quotations() -> None:
    msg_body = """Test reply
On 04/19/2011 07:10 AM, Roman Tkachenko wrote:

>Test test
>On 04/19/2011 07:10 AM, Roman Tkachenko wrote:
>
>>
>> Test.
>>
>> Roman

Regards, Roman"""

    reply = """Test reply
Regards, Roman"""
    assert reply == quotations.extract_from_plain(msg_body)


def test_quotation_separator_takes_2_lines() -> None:
    msg_body = """Test reply

On Fri, May 6, 2011 at 6:03 PM, Roman Tkachenko from Hacker News
<roman@definebox.com> wrote:

> Test.
>
> Roman

Regards, Roman"""

    reply = """Test reply

Regards, Roman"""
    assert reply == quotations.extract_from_plain(msg_body)


def test_quotation_separator_takes_3_lines() -> None:
    msg_body = """Test reply

On Nov 30, 2011, at 12:47 PM, Somebody <
416ffd3258d4d2fa4c85cfa4c44e1721d66e3e8f4@somebody.domain.com>
wrote:

Test message
"""
    assert "Test reply" == quotations.extract_from_plain(msg_body)


def test_short_quotation() -> None:
    msg_body = """Hi

On 04/19/2011 07:10 AM, Roman Tkachenko wrote:

> Hello"""
    assert "Hi" == quotations.extract_from_plain(msg_body)

def test_with_indent() -> None:
    msg_body = """YOLO salvia cillum kogi typewriter mumblecore cardigan skateboard Austin.

------On 12/29/1987 17:32 PM, Julius Caesar wrote-----

Brunch mumblecore pug Marfa tofu, irure taxidermy hoodie readymade pariatur.
    """
    assert "YOLO salvia cillum kogi typewriter mumblecore cardigan skateboard Austin." == quotations.extract_from_plain(msg_body)


def test_short_quotation_with_newline() -> None:
    msg_body = """Btw blah blah...

On Tue, Jan 27, 2015 at 12:42 PM -0800, "Company" <christine.XXX@XXX.com> wrote:

Hi Mark,
Blah blah? 
Thanks,Christine 

On Jan 27, 2015, at 11:55 AM, Mark XXX <mark@XXX.com> wrote:

Lorem ipsum?
Mark

Sent from Acompli"""
    assert "Btw blah blah..." == quotations.extract_from_plain(msg_body)


def test_pattern_date_email_with_unicode() -> None:
    msg_body = """Replying ok
2011/4/7 Nathan \xd0\xb8ova <support@example.com>

>  Cool beans, scro"""
    assert "Replying ok" == quotations.extract_from_plain(msg_body)


def test_english_from_block() -> None:
    assert 'Allo! Follow up MIME!' == quotations.extract_from_plain("""Allo! Follow up MIME!

From: somebody@example.com
Sent: March-19-11 5:42 PM
To: Somebody
Subject: The manager has commented on your Loop

Blah-blah-blah
""")

def test_german_from_block() -> None:
    assert 'Allo! Follow up MIME!' == quotations.extract_from_plain(
        """Allo! Follow up MIME!

Von: somebody@example.com
Gesendet: Dienstag, 25. November 2014 14:59
An: Somebody
Betreff: The manager has commented on your Loop

Blah-blah-blah
""")

def test_french_multiline_from_block() -> None:
    assert 'Lorem ipsum' == quotations.extract_from_plain(
        """Lorem ipsum

De : Brendan xxx [mailto:brendan.xxx@xxx.com]
Envoyé : vendredi 23 janvier 2015 16:39
À : Camille XXX
Objet : Follow Up

Blah-blah-blah
""")

def test_french_from_block() -> None:
    assert 'Lorem ipsum' == quotations.extract_from_plain(
        """Lorem ipsum

Le 23 janv. 2015 à 22:03, Brendan xxx <brendan.xxx@xxx.com<mailto:brendan.xxx@xxx.com>> a écrit:

Bonjour!""")

def test_polish_from_block() -> None:
    assert 'Lorem ipsum' == quotations.extract_from_plain(
        """Lorem ipsum

W dniu 28 stycznia 2015 01:53 użytkownik Zoe xxx <zoe.xxx@xxx.com>
napisał:

Blah!
""")

def test_danish_from_block() -> None:
    assert 'Allo! Follow up MIME!' == quotations.extract_from_plain(
        """Allo! Follow up MIME!

Fra: somebody@example.com
Sendt: 19. march 2011 12:10
Til: Somebody
Emne: The manager has commented on your Loop

Blah-blah-blah
""")

def test_swedish_from_block() -> None:
    assert 'Allo! Follow up MIME!' == quotations.extract_from_plain(
        """Allo! Follow up MIME!
Från: Anno Sportel [mailto:anno.spoel@hsbcssad.com]
Skickat: den 26 augusti 2015 14:45
Till: Isacson Leiff
Ämne: RE: Week 36

Blah-blah-blah
""")

def test_swedish_from_line() -> None:
    assert 'Lorem' == quotations.extract_from_plain(
        """Lorem
Den 14 september, 2015 02:23:18, Valentino Rudy (valentino@rudy.be) skrev:

Veniam laborum mlkshk kale chips authentic. Normcore mumblecore laboris, fanny pack readymade eu blog chia pop-up freegan enim master cleanse.
""")

def test_norwegian_from_line() -> None:
    assert 'Lorem' == quotations.extract_from_plain(
        """Lorem
På 14 september 2015 på 02:23:18, Valentino Rudy (valentino@rudy.be) skrev:

Veniam laborum mlkshk kale chips authentic. Normcore mumblecore laboris, fanny pack readymade eu blog chia pop-up freegan enim master cleanse.
""")

def test_dutch_from_block() -> None:
    assert 'Gluten-free culpa lo-fi et nesciunt nostrud.' == quotations.extract_from_plain(
        """Gluten-free culpa lo-fi et nesciunt nostrud.

Op 17-feb.-2015, om 13:18 heeft Julius Caesar <pantheon@rome.com> het volgende geschreven:

Small batch beard laboris tempor, non listicle hella Tumblr heirloom.
""")

def test_vietnamese_from_block() -> None:
    assert 'Hello' == quotations.extract_from_plain(
        """Hello

Vào 14:24 8 tháng 6, 2017, Hùng Nguyễn <hungnguyen@xxx.com> đã viết:

> Xin chào
""")

def test_quotation_marker_false_positive() -> None:
    msg_body = """Visit us now for assistance...
>>> >>>  http://www.domain.com <<<
Visit our site by clicking the link above"""
    assert msg_body == quotations.extract_from_plain(msg_body)


def test_link_closed_with_quotation_marker_on_new_line() -> None:
    msg_body = '''8.45am-1pm

From: somebody@example.com
Date: Wed, 16 May 2012 00:15:02 -0600
 
<http://email.example.com/c/dHJhY2tpbmdfY29kZT1mMDdjYzBmNzM1ZjYzMGIxNT
>  <bob@example.com <mailto:bob@example.com> >

Requester: '''
    assert '8.45am-1pm' == quotations.extract_from_plain(msg_body)


def test_link_breaks_quotation_markers_sequence() -> None:
    # link starts and ends on the same line
    msg_body = """Blah

On Thursday, October 25, 2012 at 3:03 PM, life is short. on Bob wrote:

>
> Post a response by replying to this email
>
 (http://example.com/c/YzOTYzMmE) >
> life is short. (http://example.com/c/YzMmE)
>
"""
    assert "Blah" == quotations.extract_from_plain(msg_body)

    # link starts after some text on one line and ends on another
    msg_body = """Blah

On Monday, 24 September, 2012 at 3:46 PM, bob wrote:

> [Ticket #50] test from bob
>
> View ticket (http://example.com/action
_nonce=3dd518)
>
"""
    assert "Blah" == quotations.extract_from_plain(msg_body)


def test_from_block_starts_with_date() -> None:
    msg_body = """Blah

Date: Wed, 16 May 2012 00:15:02 -0600
To: klizhentas@example.com

"""
    assert 'Blah' == quotations.extract_from_plain(msg_body)


def test_bold_from_block() -> None:
    msg_body = """Hi

  *From:* bob@example.com [mailto:
  bob@example.com]
  *Sent:* Wednesday, June 27, 2012 3:05 PM
  *To:* travis@example.com
  *Subject:* Hello

"""
    assert "Hi" == quotations.extract_from_plain(msg_body)


def test_weird_date_format_in_date_block() -> None:
    msg_body = """Blah
Date: Fri=2C 28 Sep 2012 10:55:48 +0000
From: tickets@example.com
To: bob@example.com
Subject: [Ticket #8] Test

"""
    assert 'Blah' == quotations.extract_from_plain(msg_body)


def test_dont_parse_quotations_for_forwarded_messages() -> None:
    msg_body = """FYI

---------- Forwarded message ----------
From: bob@example.com
Date: Tue, Sep 4, 2012 at 1:35 PM
Subject: Two
line subject
To: rob@example.com

Text"""
    assert msg_body == quotations.extract_from_plain(msg_body)


def test_forwarded_message_in_quotations() -> None:
    msg_body = """Blah

-----Original Message-----

FYI

---------- Forwarded message ----------
From: bob@example.com
Date: Tue, Sep 4, 2012 at 1:35 PM
Subject: Two
line subject
To: rob@example.com

"""
    assert "Blah" == quotations.extract_from_plain(msg_body)


def test_mark_message_lines() -> None:
    # e - empty line
    # s - splitter line
    # m - line starting with quotation marker '>'
    # t - the rest

    lines = ['Hello', '',
             # next line should be marked as splitter
             '_____________',
             'From: foo@bar.com',
             'Date: Wed, 16 May 2012 00:15:02 -0600',
             '',
             '> Hi',
             '',
             'Signature']
    assert 'tesssemet' == quotations.mark_message_lines(lines)

    lines = ['Just testing the email reply',
             '',
             'Robert J Samson',
             'Sent from my iPhone',
             '',
             # all 3 next lines should be marked as splitters
             'On Nov 30, 2011, at 12:47 PM, Skapture <',
             ('416ffd3258d4d2fa4c85cfa4c44e1721d66e3e8f4'
              '@skapture-staging.mailgun.org>'),
             'wrote:',
             '',
             'Tarmo Lehtpuu has posted the following message on']
    assert 'tettessset' == quotations.mark_message_lines(lines)


def test_process_marked_lines() -> None:
    # quotations and last message lines are mixed
    # consider all to be a last message
    markers = 'tsemmtetm'
    lines = [str(i) for i in range(len(markers))]
    lines = [str(i) for i in range(len(markers))]

    assert lines == quotations.process_marked_lines(lines, markers)

    # no splitter => no markers
    markers = 'tmm'
    lines = ['1', '2', '3']
    assert ['1', '2', '3'] == quotations.process_marked_lines(lines, markers)

    # text after splitter without markers is quotation
    markers = 'tst'
    lines = ['1', '2', '3']
    assert ['1'] == quotations.process_marked_lines(lines, markers)

    # message + quotation + signature
    markers = 'tsmt'
    lines = ['1', '2', '3', '4']
    assert ['1', '4'] == quotations.process_marked_lines(lines, markers)

    # message + <quotation without markers> + nested quotation
    markers = 'tstsmt'
    lines = ['1', '2', '3', '4', '5', '6']
    assert ['1'] == quotations.process_marked_lines(lines, markers)

    # test links wrapped with parenthesis
    # link starts on the marker line
    markers = 'tsmttem'
    lines = ['text',
             'splitter',
             '>View (http://example.com',
             '/abc',
             ')',
             '',
             '> quote']
    assert lines[:1] == quotations.process_marked_lines(lines, markers)

    # link starts on the new line
    markers = 'tmmmtm'
    lines = ['text',
             '>'
             '>',
             '>',
             '(http://example.com) >  ',
             '> life is short. (http://example.com)  '
             ]
    assert lines[:1] == quotations.process_marked_lines(lines, markers)

    # check all "inline" replies
    markers = 'tsmtmtm'
    lines = ['text',
             'splitter',
             '>',
             '(http://example.com)',
             '>',
             'inline  reply',
             '>']
    assert lines == quotations.process_marked_lines(lines, markers)

    # inline reply with link not wrapped in parenthesis
    markers = 'tsmtm'
    lines = ['text',
             'splitter',
             '>',
             'inline reply with link http://example.com',
             '>']
    assert lines == quotations.process_marked_lines(lines, markers)

    # inline reply with link wrapped in parenthesis
    markers = 'tsmtm'
    lines = ['text',
             'splitter',
             '>',
             'inline  reply (http://example.com)',
             '>']
    assert lines == quotations.process_marked_lines(lines, markers)


def test_preprocess() -> None:
    msg = ('Hello\n'
           'See <http://google.com\n'
           '> for more\n'
           'information On Nov 30, 2011, at 12:47 PM, Somebody <\n'
           '416ffd3258d4d2fa4c85cfa4c44e1721d66e3e8f4\n'
           '@example.com>'
           'wrote:\n'
           '\n'
           '> Hi')

    # test the link is rewritten
    # 'On <date> <person> wrote:' pattern starts from a new line
    prepared_msg = ('Hello\n'
                    'See @@http://google.com\n'
                    '@@ for more\n'
                    'information\n'
                    ' On Nov 30, 2011, at 12:47 PM, Somebody <\n'
                    '416ffd3258d4d2fa4c85cfa4c44e1721d66e3e8f4\n'
                    '@example.com>'
                    'wrote:\n'
                    '\n'
                    '> Hi')
    assert prepared_msg == quotations.preprocess(msg, '\n')

    msg = """
> <http://teemcl.mailgun.org/u/**aD1mZmZiNGU5ODQwMDNkZWZlMTExNm**

> MxNjQ4Y2RmOTNlMCZyPXNlcmdleS5v**YnlraG92JTQwbWFpbGd1bmhxLmNvbS**

> Z0PSUyQSZkPWUwY2U<http://example.org/u/aD1mZmZiNGU5ODQwMDNkZWZlMTExNmMxNjQ4Y>
    """
    assert msg == quotations.preprocess(msg, '\n')

    # 'On <date> <person> wrote' shouldn't be spread across too many lines
    msg = ('Hello\n'
           'How are you? On Nov 30, 2011, at 12:47 PM,\n '
           'Example <\n'
           '416ffd3258d4d2fa4c85cfa4c44e1721d66e3e8f4\n'
           '@example.org>'
           'wrote:\n'
           '\n'
           '> Hi')
    assert msg == quotations.preprocess(msg, '\n')

    msg = ('Hello On Nov 30, smb wrote:\n'
           'Hi\n'
           'On Nov 29, smb wrote:\n'
           'hi')

    prepared_msg = ('Hello\n'
                    ' On Nov 30, smb wrote:\n'
                    'Hi\n'
                    'On Nov 29, smb wrote:\n'
                    'hi')

    assert prepared_msg == quotations.preprocess(msg, '\n')


def test_preprocess_postprocess_2_links() -> None:
    msg_body = "<http://link1> <http://link2>"
    assert msg_body == quotations.extract_from_plain(msg_body)


def body_iterator(msg: Message) -> Iterator[str]:
    for subpart in msg.walk():
        payload = subpart.get_payload(decode=True)
        assert isinstance(payload, bytes)
        yield payload.decode('utf8')


def test_standard_replies() -> None:
    for filename in os.listdir(STANDARD_REPLIES):
        filename = os.path.join(STANDARD_REPLIES, filename)
        if not filename.endswith('.eml') or os.path.isdir(filename):
            continue
        with open(filename) as f:
            message = email.message_from_file(f)
            body = next(email.iterators.typed_subpart_iterator(message, subtype='plain'))
            text = ''.join(body_iterator(body))

            stripped_text = quotations.extract_from_plain(text)
            reply_text_fn = filename[:-4] + '_reply_text'
            if os.path.isfile(reply_text_fn):
                with open(reply_text_fn) as f:
                    reply_text = f.read().strip()
            else:
                reply_text = 'Hello'
            assert reply_text == stripped_text, \
                "'%(reply)s' != %(stripped)s for %(fn)s" % \
                {'reply': reply_text, 'stripped': stripped_text,
                 'fn': filename}


def test_split_email() -> None:
    msg = """From: Mr. X
    Date: 24 February 2016
    To: Mr. Y
    Subject: Hi
    Attachments: none
    Goodbye.
    From: Mr. Y
    To: Mr. X
    Date: 24 February 2016
    Subject: Hi
    Attachments: none

    Hello.

        On 24th February 2016 at 09.32am, Conal wrote:

        Hey!

        On Mon, 2016-10-03 at 09:45 -0600, Stangel, Dan wrote:
        > Mohan,
        >
        > We have not yet migrated the systems.
        >
        > Dan
        >
        > > -----Original Message-----
        > > Date: Mon, 2 Apr 2012 17:44:22 +0400
        > > Subject: Test
        > > From: bob@xxx.mailgun.org
        > > To: xxx@gmail.com; xxx@hotmail.com; xxx@yahoo.com; xxx@aol.com; xxx@comcast.net; xxx@nyc.rr.com
        > >
        > > Hi
        > >
        > > > From: bob@xxx.mailgun.org
        > > > To: xxx@gmail.com; xxx@hotmail.com; xxx@yahoo.com; xxx@aol.com; xxx@comcast.net; xxx@nyc.rr.com
        > > > Date: Mon, 2 Apr 2012 17:44:22 +0400
        > > > Subject: Test
        > > > Hi
        > > >
        > >
        >
        >
"""
    expected_markers = "stttttsttttetesetesmmmmmmsmmmmmmmmmmmmmmmm"
    markers = quotations.split_emails(msg)
    assert markers == expected_markers



def test_feedback_below_left_unparsed() -> None:
    msg_body = """Please enter your feedback below. Thank you.

------------------------------------- Enter Feedback Below -------------------------------------

The user experience was unparallelled. Please continue production. I'm sending payment to ensure
that this line is intact."""

    parsed = quotations.extract_from_plain(msg_body)
    assert msg_body == parsed


def test_appointment_2() -> None:
    msg_body = """Invitation for an interview:

Date: Wednesday 3, October 2011 
Time: 7 : 00am 
Address: 130 Fox St

Please bring in your ID."""
    parsed = quotations.extract_from_plain(msg_body)
    assert msg_body == parsed


def test_quotation_between_reply_and_signature() -> None:
    # Reply, then quote, then signature. extract_from keeps the signature.
    msg_body = """Reply

On 11-Apr-2011, at 6:54 PM, Roman Tkachenko <romant@example.com> wrote:

> Test

--
Bob Smith"""
    assert "Reply\n\n--\nBob Smith" == quotations.extract_from_plain(msg_body)
    assert (
        "On 11-Apr-2011, at 6:54 PM, Roman Tkachenko <romant@example.com> wrote:"
        "\n\n> Test"
    ) == quotations.extract_quotation_plain(msg_body)


def test_original_message_quotation_is_the_suffix() -> None:
    msg_body = """Reply

-----Original Message-----

Quote"""
    assert "Reply" == quotations.extract_from_plain(msg_body)
    assert "-----Original Message-----\n\nQuote" == (
        quotations.extract_quotation_plain(msg_body))


def test_extract_quotation_plain_empty_when_nothing_stripped() -> None:
    assert '' == quotations.extract_quotation_plain('Just a reply\n\nThanks')
    assert '' == quotations.extract_quotation_plain('')

    inline = """On Wed, Apr 4, 2012 at 3:59 PM, bob@example.com wrote:
> quoted line
> another quoted line
inline reply
> trailing quote"""
    assert inline == quotations.extract_from_plain(inline)
    assert '' == quotations.extract_quotation_plain(inline)

    forwarded = """FYI

---------- Forwarded message ----------
From: bob@example.com
Date: Tue, Sep 4, 2012 at 1:35 PM
Subject: Two
line subject
To: rob@example.com

Text"""
    assert forwarded == quotations.extract_from_plain(forwarded)
    assert '' == quotations.extract_quotation_plain(forwarded)

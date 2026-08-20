import pytest

from score_to_wav.compose import ComposeError, check_caps

OK = """X:1
T:ok
M:4/4
L:1/4
Q:1/4=90
K:C
V:1
C D E C | C D E C |
w:la la la la
"""

NO_LYRICS = """X:1
T:ok
M:4/4
L:1/4
Q:1/4=90
K:C
V:1
C D E C | C D E C |
"""


def test_ok_caps():
    check_caps(OK, want_lyrics=True)


def test_rejects_too_many_bars():
    body = "C4 | " * 33
    abc = f"X:1\nT:x\nM:4/4\nL:1/4\nQ:1/4=90\nK:C\nV:1\n{body}\n"
    with pytest.raises(ComposeError, match="32"):
        check_caps(abc, want_lyrics=False)


def test_rejects_tempo_out_of_range():
    abc = OK.replace("Q:1/4=90", "Q:1/4=200")
    with pytest.raises(ComposeError, match="180"):
        check_caps(abc, want_lyrics=True)


def test_rejects_missing_lyrics_when_wanted():
    with pytest.raises(ComposeError, match="w:"):
        check_caps(NO_LYRICS, want_lyrics=True)


def test_rejects_bad_meter():
    abc = OK.replace("M:4/4", "M:5/4")
    with pytest.raises(ComposeError, match="M:"):
        check_caps(abc, want_lyrics=True)

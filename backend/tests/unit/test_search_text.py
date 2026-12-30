from app.services.search_text import index_words, is_html, to_tsquery


def test_same_words_for_saving_and_searching():
    assert "jonas" in index_words("jonas@example.com", "Hi", "x")
    assert to_tsquery("Jonas@") == "'jonas':*"


def test_query_syntax_cannot_be_injected():
    assert to_tsquery("a' | !b:* \\") == "'a':* & 'b':*"
    assert to_tsquery("  ?! ") is None


def test_html_words_do_not_run_together_and_scripts_are_not_indexed():
    found = index_words("a", "b", "<p>one</p><p>two&amp;three</p><script>evil()</script>")
    assert {"one", "two", "three"} <= set(found) and "evil" not in found


def test_plain_text_with_angle_brackets_is_not_html():
    assert not is_html("1 < 2, mail <jonas@example.com>")
    assert is_html("<DIV class=x>hi</DIV>")

from cache import clear_last_pair, get_last_pair, set_last_pair


def setup_function():
    clear_last_pair()


def test_get_last_pair_empty_by_default():
    assert get_last_pair() is None


def test_set_and_get_last_pair():
    set_last_pair("Ukraine", "Germany")

    assert get_last_pair() == ("Ukraine", "Germany")


def test_set_last_pair_overwrites_previous():
    set_last_pair("Ukraine", "Germany")
    set_last_pair("Poland", "France")

    assert get_last_pair() == ("Poland", "France")


def test_clear_last_pair():
    set_last_pair("Ukraine", "Germany")

    clear_last_pair()

    assert get_last_pair() is None

from blocks import issued_sats, subsidy_sats

def test_issued_sats_known_heights():
    assert issued_sats(0) == 50 * 100_000_000
    assert issued_sats(209_999) == 10_500_000 * 100_000_000
    assert issued_sats(210_000) == 10_500_025 * 100_000_000
    assert issued_sats(839_999) == 19_687_500 * 100_000_000
    assert issued_sats(840_000) == int(19_687_503.125 * 100_000_000)
    assert issued_sats(978_943) == 20_121_700 * 100_000_000
    # just under 21M because of integer halvings
    assert issued_sats(100_000_000) == 20_999_999_97690000  # 20,999,999.9769 BTC in sats

def test_subsidy_halving_boundaries():
    assert subsidy_sats(839_999) == 6_2500_0000
    assert subsidy_sats(840_000) == 3_1250_0000

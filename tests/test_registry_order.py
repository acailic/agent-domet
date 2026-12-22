"""Serbian channels come first in every list built from the registry."""

from agent_reach.channels import ALL_CHANNELS

SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "poslodavac", "joberty", "helloworld",
                   "startupfunds", "nekretnine", "struja", "kurs", "vreme", "praznici",
                   "sport", "opendata"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "cene", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "hackernews", "infoq", "packagehealth", "reddit", "linkedin",
          "twitter", "facebook", "instagram"]


def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:19] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[19:30] == GLOBAL


REMOVED = ("bilibili", "boss", "v2ex", "xiaohongshu", "xiaoyuzhou", "xueqiu")


def test_the_chinese_channels_are_no_longer_registered():
    from agent_reach.channels import get_channel

    names = {channel.name for channel in ALL_CHANNELS}
    assert not names & set(REMOVED)
    assert all(get_channel(name) is None for name in REMOVED)
    assert len(names) == 30

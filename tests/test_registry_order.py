"""Serbian channels come first in every list built from the registry."""

from agent_reach.channels import ALL_CHANNELS

SERBIAN_DEFAULT = ["news", "factcheck", "infostud", "startit", "joberty", "helloworld",
                   "startutfunds", "nekretnine"]
SERBIAN_EXPERIMENTAL = ["kupujemprodajem", "polovniautomobili", "tiktokcharts"]
GLOBAL = ["github", "youtube", "web", "reddit", "linkedin", "twitter", "facebook", "instagram"]


def test_serbian_channels_come_first_then_the_global_ones():
    names = [channel.name for channel in ALL_CHANNELS]
    assert names[:11] == SERBIAN_DEFAULT + SERBIAN_EXPERIMENTAL
    assert names[11:19] == GLOBAL

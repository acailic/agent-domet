# -*- coding: utf-8 -*-
"""
Channel registry — every platform exposed by `aividi <channel> <action>`.
"""

from typing import List, Optional

from .base import Channel
from .cene import CeneChannel
from .facebook import FacebookChannel
from .factcheck import FactcheckChannel
from .github import GitHubChannel
from .hackernews import HackernewsChannel
from .helloworld import HelloWorldChannel
from .infoq import InfoqChannel
from .infostud import InfostudChannel
from .instagram import InstagramChannel
from .joberty import JobertyChannel
from .kupujemprodajem import KupujemProdajemChannel
from .kurs import KursChannel
from .linkedin import LinkedInChannel
from .nekretnine import NekretnineChannel
from .news import NewsChannel
from .opendata import OpendataChannel
from .packagehealth import PackagehealthChannel
from .polovniautomobili import PolovniAutomobiliChannel
from .poslodavac import PoslodavacChannel
from .praznici import PrazniciChannel
from .reddit import RedditChannel
from .sport import SportChannel
from .startit import StartitChannel
from .startupfunds import StartupfundsChannel
from .struja import StrujaChannel
from .tiktokcharts import TikTokChartsChannel
from .twitter import TwitterChannel
from .vreme import VremeChannel
from .web import WebChannel
from .youtube import YouTubeChannel

#: Display order everywhere: Serbian default, Serbian experimental, global default,
#: global optional, global experimental. `read <url>` is not affected: web is the
#: fallback for every URL and the hosts of the groups do not overlap. poslodavac
#: comes before joberty and helloworld because it owns only their company pages.
ALL_CHANNELS: List[Channel] = [
    NewsChannel(),
    FactcheckChannel(),
    InfostudChannel(),
    StartitChannel(),
    PoslodavacChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartupfundsChannel(),
    NekretnineChannel(),
    StrujaChannel(),
    KursChannel(),
    VremeChannel(),
    PrazniciChannel(),
    SportChannel(),
    OpendataChannel(),
    KupujemProdajemChannel(),
    PolovniAutomobiliChannel(),
    CeneChannel(),
    TikTokChartsChannel(),
    GitHubChannel(),
    YouTubeChannel(),
    WebChannel(),
    HackernewsChannel(),
    InfoqChannel(),
    PackagehealthChannel(),
    RedditChannel(),
    LinkedInChannel(),
    TwitterChannel(),
    FacebookChannel(),
    InstagramChannel(),
]


def canonical_name(name: str) -> str:
    return "startupfunds" if name == "startutfunds" else name


def get_channel(name: str) -> Optional[Channel]:
    """Get a channel by name."""
    name = canonical_name(name)
    for ch in ALL_CHANNELS:
        if ch.name == name:
            return ch
    return None


def get_all_channels() -> List[Channel]:
    """Get all registered channels."""
    return ALL_CHANNELS


__all__ = [
    "Channel",
    "ALL_CHANNELS",
    "get_channel",
    "get_all_channels",
]

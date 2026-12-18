# -*- coding: utf-8 -*-
"""
Channel registry — every platform exposed by `agent-reach <channel> <action>`.
"""

from typing import List, Optional

from .base import Channel
from .bilibili import BilibiliChannel
from .boss import BossChannel
from .facebook import FacebookChannel
from .factcheck import FactcheckChannel
from .github import GitHubChannel
from .helloworld import HelloWorldChannel
from .infostud import InfostudChannel
from .instagram import InstagramChannel
from .joberty import JobertyChannel
from .kupujemprodajem import KupujemProdajemChannel
from .linkedin import LinkedInChannel
from .nekretnine import NekretnineChannel
from .news import NewsChannel
from .polovniautomobili import PolovniAutomobiliChannel
from .reddit import RedditChannel
from .startit import StartitChannel
from .startutfunds import StartutfundsChannel
from .tiktokcharts import TikTokChartsChannel
from .twitter import TwitterChannel
from .v2ex import V2EXChannel
from .web import WebChannel
from .xiaohongshu import XiaoHongShuChannel
from .xiaoyuzhou import XiaoyuzhouChannel
from .xueqiu import XueqiuChannel
from .youtube import YouTubeChannel

#: Display order everywhere: Serbian default, Serbian experimental, global default,
#: global optional, global experimental. `read <url>` is not affected: web is the
#: fallback for every URL and the hosts of the groups do not overlap.
ALL_CHANNELS: List[Channel] = [
    NewsChannel(),
    FactcheckChannel(),
    InfostudChannel(),
    StartitChannel(),
    JobertyChannel(),
    HelloWorldChannel(),
    StartutfundsChannel(),
    NekretnineChannel(),
    KupujemProdajemChannel(),
    PolovniAutomobiliChannel(),
    TikTokChartsChannel(),
    GitHubChannel(),
    YouTubeChannel(),
    WebChannel(),
    RedditChannel(),
    LinkedInChannel(),
    TwitterChannel(),
    FacebookChannel(),
    InstagramChannel(),
    BilibiliChannel(),
    XiaoHongShuChannel(),
    BossChannel(),
    V2EXChannel(),
    XueqiuChannel(),
    XiaoyuzhouChannel(),
]


def get_channel(name: str) -> Optional[Channel]:
    """Get a channel by name."""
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

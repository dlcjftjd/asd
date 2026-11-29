from . import aa_hur, kakao_knsdk, tmap_uisdk

PARSERS = {
    tmap_uisdk.SOURCE: tmap_uisdk.parse,
    kakao_knsdk.SOURCE: kakao_knsdk.parse,
    aa_hur.SOURCE: aa_hur.parse,
}

__all__ = ["PARSERS", "aa_hur", "kakao_knsdk", "tmap_uisdk"]

# -*- coding: utf-8 -*-
import ssl
import time
import json
import re
import base64
import urllib.request
import urllib.parse
from http.cookiejar import CookieJar
import html as html_mod

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

_BRAND = "蝴蝶影视"
_GROUP = "🦋 TG群: @tvshare23"
_LINE_MAIN = "蝴蝶专线"
_BK_PARSE = "https://chisha.ouuoou.cn/play1a5w1/index.php?url="
_BK_API = "https://chisha.ouuoou.cn/play1a5w1/api.php?mpd="

class Spider(BaseSpider):

    def __init__(self):
        self.site_url = "https://jx2huajy55.a6.yachts"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }
        self.cookie_jar = CookieJar()
        self.opener = self._build_opener()
        self.cats = [
            ("3", "黑料吃瓜"), ("4", "厂牌原创"), ("5", "国产精选"),
            ("6", "明星换脸"), ("7", "av解说"), ("8", "禁漫精选"),
            ("9", "乱伦"), ("10", "父女"), ("11", "母子"),
            ("12", "兄妹"), ("13", "学生"), ("14", "嫂子"),
            ("15", "小姨"), ("16", "岳母"), ("17", "全家"),
            ("18", "猎奇"), ("28", "国产大片"), ("31", "欧美精选"),
            ("32", "网红直播"), ("33", "综艺"), ("34", "三级伦理"),
            ("35", "探花约炮"), ("66", "有声小说"), ("68", "ts人妖"),
            ("69", "AI短剧"), ("70", "GAY系列"), ("72", "萝莉开苞"),
            ("74", "打飞机"), ("76", "短视频"), ("77", "户外野战"),
            ("78", "迷奸强奸"), ("79", "缅北禁区"), ("80", "战争灵异"),
            ("81", "恶心恐怖"), ("82", "小朋友"), ("83", "稀缺猎奇"),
            ("84", "人兽乱交"), ("85", "暗网"), ("86", "深网"),
            ("87", "日韩精品"), ("88", "同性恋")
        ]
        self._img_key = b"OzoTeoS7D>6Y^@z39JmD"
        self._enc_domains = (
            "cdn.bcebos.com", "vfile.meituan.net", "huaweicloudobs.ahjxjy.cn",
            "file.zhuyitai.com", "oss.zhuyitai.com", "ucloudqn.unipus.cn"
        )

    def _build_opener(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        https_handler = urllib.request.HTTPSHandler(context=ctx)
        cookie_handler = urllib.request.HTTPCookieProcessor(self.cookie_jar)
        return urllib.request.build_opener(https_handler, cookie_handler)

    def _fetch(self, url, retry=1, referer=None):
        headers = dict(self.headers)
        if referer:
            headers["Referer"] = referer
        for i in range(retry + 1):
            try:
                req = urllib.request.Request(url, headers=headers)
                with self.opener.open(req, timeout=8) as resp:
                    raw = resp.read()
                    try:
                        html = raw.decode("utf-8", errors="ignore")
                    except Exception:
                        html = ""
                    return {"success": True, "html": html}
            except Exception:
                if i < retry:
                    time.sleep(0.3)
        return {"success": False, "html": ""}

    def _fetch_bytes(self, url, referer=None, retry=2):
        headers = {
            "User-Agent": self.headers["User-Agent"],
            "Referer": referer or (self.site_url + "/"),
            "Accept": "*/*"
        }
        last = None
        for i in range(retry + 1):
            try:
                req = urllib.request.Request(url, headers=headers)
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, context=ctx, timeout=8) as resp:
                    raw = resp.read(20 * 1024 * 1024 + 1)
                if len(raw) > 20 * 1024 * 1024:
                    raise ValueError("body over 20MiB")
                return raw
            except Exception as e:
                last = e
                if i < retry:
                    time.sleep(0.3)
        raise last

    def _decode_page(self, html_data):
        if not html_data:
            return ""
        m = re.search(r"var str = '([^']+)'", html_data)
        if not m:
            return html_data
        try:
            d1 = base64.b64decode(m.group(1)).decode("utf-8", errors="ignore")
            d2 = base64.b64decode(d1.strip()).decode("utf-8", errors="ignore")
            return d2 if len(d2) > 1000 else html_data
        except Exception:
            return html_data

    def _fetch_html(self, url, must_contain=None, referer=None):
        html_data = ""
        for _ in range(2):
            res = self._fetch(url, referer=referer)
            raw = res.get("html", "")
            html_data = self._decode_page(raw)
            if res.get("success") and (not must_contain or must_contain in html_data):
                return html_data
        return html_data

    @staticmethod
    def _clean(text):
        if not text:
            return ""
        text = html_mod.unescape(text)
        return re.sub(r"<[^>]+>", "", text).strip()

    def _abs_url(self, url):
        if not url:
            return ""
        url = url.strip()
        if url.startswith("http"):
            return url
        if url.startswith("//"):
            return "https:" + url
        return urllib.parse.urljoin(self.site_url, url)

    def _is_enc_pic(self, url):
        u = (url or "").lower()
        if u.endswith(".gif"):
            return False
        return any(d in u for d in self._enc_domains) or u.endswith(".txt")

    def _proxy_pic(self, url):
        url = self._abs_url(url)
        if not url:
            return ""
        if not self._is_enc_pic(url):
            return url
        try:
            base = self.getProxyUrl()
        except Exception:
            base = ""
        if not base:
            return "%s@Referer=%s@User-Agent=%s" % (url, self.site_url + "/", urllib.parse.quote(self.headers["User-Agent"], safe=""))
        sep = "&" if "?" in base else "?"
        return "%s%stype=img&url=%s" % (base, sep, urllib.parse.quote(url, safe=""))

    def _extract_cover(self, inner):
        if not inner:
            return ""
        cands = []
        for im in re.finditer(r"<img[^>]+>", inner, re.I):
            tag = im.group(0)
            for attr in ("data-original", "data-src", "data-lazy-src", "data-echo", "srcset", "src"):
                am = re.search(r'%s\s*=\s*["\']([^"\']+)["\']' % attr, tag, re.I)
                if not am:
                    continue
                cand = am.group(1).strip().split()[0]
                if not cand or cand.startswith("data:"):
                    continue
                low = cand.lower()
                if any(k in low for k in ("loading.gif", "placeholder", "blank.", "pixel.", "spinner", "faiusr.com")):
                    continue
                cands.append(cand)
        for cand in cands:
            if self._is_enc_pic(cand):
                return self._proxy_pic(cand)
        for cand in cands:
            low = cand.lower()
            if low.endswith(".gif"):
                continue
            if any(low.endswith(ext) or ext in low for ext in (".jpg", ".jpeg", ".png", ".webp", ".txt")):
                return self._proxy_pic(cand) if self._is_enc_pic(cand) else self._abs_url(cand)
        return self._proxy_pic(cands[0]) if cands else ""

    def _parse_vod_list(self, html_data):
        cards, seen = [], set()
        if not html_data:
            return cards
        for m in re.finditer(r'<li[^>]*class="[^"]*content-item[^"]*"[^>]*>(.*?)</li>', html_data, re.S | re.I):
            inner = m.group(1)
            am = re.search(r'href="(/index\.php/vod/detail/id/(\d+)\.html)"', inner)
            if not am:
                continue
            vid = am.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            title = ""
            tm = re.search(r'title="([^"]{2,120})"', inner)
            if tm:
                title = tm.group(1).strip()
            if not title:
                pm = re.search(r'<div[^>]*class="[^"]*content-text[^"]*"[^>]*>\s*<p>([^<]{2,120})</p>', inner, re.S | re.I)
                if pm:
                    title = pm.group(1).strip()
            title = self._clean(title)
            if not title:
                continue
            pic = self._extract_cover(inner)

            rm_match = re.search(r'<span[^>]+class=[\'"][^\'"]*remarks[^\'"]*[\'"][^>]*>([^<]+)</span>', inner, re.I)
            raw_rm = rm_match.group(1).strip() if rm_match else ""
            remarks = "蝴蝶影视 | %s" % raw_rm if raw_rm else "蝴蝶影视"

            cards.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": remarks,
                "style": {"type": "rect", "ratio": 1.78}
            })

        if not cards:
            for m in re.finditer(r'href="(/index\.php/vod/detail/id/(\d+)\.html)"[^>]*title="([^"]{2,120})"', html_data):
                vid = m.group(2)
                if vid in seen:
                    continue
                seen.add(vid)
                seg = html_data[max(0, m.start() - 500):m.end() + 1500]
                cards.append({
                    "vod_id": vid,
                    "vod_name": self._clean(m.group(3)),
                    "vod_pic": self._extract_cover(seg),
                    "vod_remarks": "蝴蝶影视",
                    "style": {"type": "rect", "ratio": 1.78}
                })
        return cards

    def _page(self, cards, pg, limit=20):
        if not cards:
            return {"list": [], "page": pg, "pagecount": 1, "limit": limit, "total": 0}
        return {"list": cards, "page": pg, "pagecount": pg + 1, "limit": limit, "total": pg * len(cards) + 100}

    def _brand_head(self):
        return ["🦋 蝴蝶影视官方交流群：@tvshare23", "当前主站：" + self.site_url.replace("https://", ""), "━" * 28, "━" * 7]

    def _brand_content(self, title, type_name, vid, rec_names):
        lines = self._brand_head()
        lines.append("片名：" + title)
        if type_name:
            lines.append("分类：" + type_name)
        lines.append("片源：" + _BRAND)
        lines.append("编号：" + str(vid))
        if rec_names:
            lines.append("相关推荐：" + "、".join(rec_names[:6]))
        lines.append("━" * 7)
        lines.append("🦋 蝴蝶影视 | TG群: @tvshare23")
        return "\n".join(lines)

    def _extract_play_url(self, html_data):
        if not html_data:
            return ""
        m = re.search(r'var player_aaaa\s*=\s*(\{.*?\})\s*</script>', html_data, re.S)
        if not m:
            m = re.search(r'var player_aaaa\s*=\s*(\{.*?\});', html_data, re.S)
        if m:
            try:
                um = re.search(r'"url"\s*:\s*"((?:[^"\\]|\\.)*)"', m.group(1))
                if um:
                    url = um.group(1).replace("\\/", "/").strip()
                    if url and self.isVideoFormat(url) and not self._is_sample(url):
                        return url
            except Exception:
                pass
        for pat in [r'"(https?://[^"]+\.m3u8[^"]*)"', r"'(https?://[^']+\.m3u8[^']*)'"]:
            for mm in re.findall(pat, html_data, re.I):
                u = mm.replace("\\/", "/")
                if self.isVideoFormat(u) and not self._is_sample(u):
                    return u
        for mm in re.findall(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', html_data, re.I):
            u = mm.replace("\\/", "/")
            if self.isVideoFormat(u) and not self._is_sample(u):
                return u
        return ""

    @staticmethod
    def _is_sample(url):
        low = (url or "").lower()
        return any(k in low for k in ("sample", "test", "preview", "trailer", "advert"))

    def _player_cfg(self, html_data):
        if not html_data:
            return {}
        start = html_data.find("var player_aaaa")
        if start < 0:
            return {}
        js = html_data.find("{", start)
        if js < 0:
            return {}
        depth, i = 0, js
        while i < len(html_data):
            if html_data[i] == "{":
                depth += 1
            elif html_data[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        try:
            return json.loads(html_data[js:i + 1])
        except Exception:
            return {}

    def _resolve_bkplayer(self, code):
        code = (code or "").strip()
        if not re.match(r"^[0-9a-f]{32}$", code):
            return ""
        parse_url = _BK_PARSE + code
        try:
            res = self._fetch(parse_url, referer=self.site_url + "/")
            html_data = res.get("html", "")
            mm = re.search(r"api\.php\?mpd=([0-9a-f]{32})", html_data)
            if not mm:
                return ""
            return _BK_API + mm.group(1)
        except Exception:
            return ""

    def init(self, extend=""):
        pass

    def getName(self):
        return "花街影院"

    def homeContent(self, filter):
        result = {
            "class": [{"type_id": tid, "type_name": name} for tid, name in self.cats]
        }
        if filter:
            result["filters"] = {}
        return result

    def homeVideoContent(self):
        html_data = self._fetch_html(self.site_url + "/", must_contain="vod/detail")
        cards = self._parse_vod_list(html_data)
        return {"list": cards}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        if pg < 1:
            pg = 1
        if pg <= 1:
            url = "%s/index.php/vod/type/id/%s.html" % (self.site_url, tid)
        else:
            url = "%s/index.php/vod/type/id/%s/page/%d.html" % (self.site_url, tid, pg)
        html_data = self._fetch_html(url, must_contain="vod/detail")
        cards = self._parse_vod_list(html_data)
        return self._page(cards, pg)

    def detailContent(self, ids):
        vid = str(ids[0]).strip() if ids else ""
        if not vid:
            return {"list": []}
        vod = {
            "vod_id": vid,
            "vod_name": vid,
            "vod_pic": "",
            "vod_bg": "",
            "vod_background": "",
            "vod_banner": "",
            "vod_remarks": "蝴蝶影视",
            "vod_actor": _GROUP,
            "vod_director": _BRAND,
            "vod_content": "",
            "vod_play_from": _LINE_MAIN,
            "vod_play_url": "正片$%s/index.php/vod/play/id/%s/sid/1/nid/1.html" % (self.site_url, vid)
        }
        type_name = ""
        play_url = ""
        try:
            durl = "%s/index.php/vod/detail/id/%s.html" % (self.site_url, vid)
            dh = self._fetch_html(durl, must_contain="vod/play", referer=self.site_url + "/")
            if dh:
                vod["vod_pic"] = self._extract_cover(dh)
                vod["vod_bg"] = vod["vod_pic"]
                vod["vod_background"] = vod["vod_pic"]
                vod["vod_banner"] = vod["vod_pic"]
                tm = re.search(r"<title>([^<]+)</title>", dh, re.I)
                if tm:
                    t = self._clean(tm.group(1))
                    t = re.split(r"详情介绍", t)[0].strip()
                    if t:
                        vod["vod_name"] = t
            play_url = "%s/index.php/vod/play/id/%s/sid/1/nid/1.html" % (self.site_url, vid)
            ph = self._fetch_html(play_url, must_contain="player_aaaa", referer=self.site_url + "/")
            cfg = self._player_cfg(ph)
            vd = cfg.get("vod_data", {}) if isinstance(cfg, dict) else {}
            if vd.get("vod_name"):
                vod["vod_name"] = self._clean(str(vd["vod_name"]))
            if vd.get("vod_class"):
                type_name = self._clean(str(vd["vod_class"]))
            raw_play = ""
            if isinstance(cfg, dict):
                raw_play = str(cfg.get("url", "") or "").replace("\\/", "/").strip()
            if raw_play and self.isVideoFormat(raw_play) and not self._is_sample(raw_play):
                vod["vod_play_url"] = "正片$%s" % raw_play
            elif re.match(r"^[0-9a-f]{32}$", raw_play or ""):
                vod["vod_play_url"] = "正片$%s%s" % (_BK_PARSE, raw_play)
            else:
                m3u8 = self._extract_play_url(ph)
                if m3u8:
                    vod["vod_play_url"] = "正片$%s" % m3u8
        except Exception:
            pass
        vod["vod_content"] = self._brand_content(vod["vod_name"], type_name, vid, [])
        return {"list": [vod]}

    def playerContent(self, flag, id, vipFlags):
        raw_id = str(id).strip()
        header = {
            "User-Agent": self.headers["User-Agent"],
            "Referer": self.site_url + "/",
            "Origin": self.site_url
        }
        if raw_id.startswith(_BK_PARSE):
            code = raw_id[len(_BK_PARSE):].strip().split("&")[0]
            api_url = self._resolve_bkplayer(code)
            if api_url:
                return {"parse": 0, "url": api_url, "header": header, "format": "hls"}
            return {"parse": 1, "url": raw_id, "header": header}
        if re.match(r"^[0-9a-f]{32}$", raw_id):
            api_url = self._resolve_bkplayer(raw_id)
            if api_url:
                return {"parse": 0, "url": api_url, "header": header, "format": "hls"}
            return {"parse": 1, "url": _BK_PARSE + raw_id, "header": header}
        if raw_id.startswith("http") and self.isVideoFormat(raw_id):
            return {"parse": 0, "url": raw_id, "header": header}
        if not re.match(r"^\d+$", raw_id):
            return {"parse": 1, "url": raw_id, "header": header}
        try:
            vid = raw_id
            d = self.detailContent([vid])
            ep = d["list"][0]["vod_play_url"]
            if "$" in ep:
                u = ep.split("$", 1)[1]
                if u.startswith(_BK_PARSE):
                    code = u[len(_BK_PARSE):].strip().split("&")[0]
                    api_url = self._resolve_bkplayer(code)
                    if api_url:
                        return {"parse": 0, "url": api_url, "header": header, "format": "hls"}
                    return {"parse": 1, "url": u, "header": header}
                if u.startswith("http") and self.isVideoFormat(u):
                    return {"parse": 0, "url": u, "header": header}
        except Exception:
            pass
        return {"parse": 1, "url": raw_id, "header": header}

    def searchContent(self, key, quick, pg="1"):
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        if pg < 1:
            pg = 1
        kw = urllib.parse.quote(str(key).strip())
        if pg <= 1:
            url = "%s/index.php/vod/search.html?wd=%s" % (self.site_url, kw)
        else:
            url = "%s/index.php/vod/search/page/%d/wd/%s.html" % (self.site_url, pg, kw)
        html_data = self._fetch_html(url, must_contain="vod/detail")
        cards = self._parse_vod_list(html_data)
        return self._page(cards, pg)

    def action(self, action):
        return {"msg": "不支持此操作"}

    def liveContent(self):
        return {"list": []}

    def localProxy(self, params):
        try:
            if not isinstance(params, dict):
                params = {}
            url = (params.get("url") or params.get("pic") or "").strip()
            if not url.startswith("http"):
                return [400, "text/plain; charset=utf-8", b"bad url"]
            raw = self._fetch_bytes(url, referer=self.site_url + "/")
            try:
                text = raw.decode("utf-8", errors="ignore").strip()
            except Exception:
                text = ""
            if not text:
                return [502, "text/plain; charset=utf-8", b"empty"]
            text = re.sub(r"\s+", "", text)
            try:
                binary = base64.b64decode(text)
            except Exception:
                binary = raw
            key = self._img_key
            kl = len(key)
            out = bytearray(len(binary))
            for i, b in enumerate(binary):
                out[i] = b ^ key[i % kl]
            if out[:3] == b"\xff\xd8\xff":
                mime = "image/jpeg"
            elif out[:4] == b"\x89PNG":
                mime = "image/png"
            elif out[:3] == b"GIF":
                mime = "image/gif"
            elif out[:4] == b"RIFF":
                mime = "image/webp"
            else:
                return [404, "text/plain; charset=utf-8", b"bad image magic"]
            return [200, mime, bytes(out)]
        except Exception as e:
            return [502, "text/plain; charset=utf-8", ("proxy error: %s" % type(e).__name__).encode("utf-8")]

    def isVideoFormat(self, url):
        u = (url or "").lower()
        return u.endswith(".m3u8") or ".m3u8?" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

# --- System Signature ---
#‍​​‌‌‌​​‌​​‌‌​​​​​​‌‌​‌​‌​​‌‌​​​‌​​‌‌​​​​​​‌‌​​‌‌​​‌‌​‌​‌​​‌‌​‌‌‌​​‌‌​‌‌‌​​‌‌​​‌‌‍
# Source: https://sub.lytvs.top/trap?token=tk_b9e42bdb&t=1795873873619&sig=56afb973e69a0831

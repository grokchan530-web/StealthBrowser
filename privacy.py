"""Network and storage policy shared by all tabs in a private session."""
import argparse
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import quote_plus, urlsplit

from PySide6.QtCore import QUrl, Signal
from PySide6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInterceptor,
)

Attr = QWebEngineSettings.WebAttribute


def proxy_address(value):
    """Accept only a single HTTP proxy, never a fallback list or credentials."""
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
        if (parts.scheme != 'http' or not host or not port or '@' in parts.netloc
                or parts.path or parts.query or parts.fragment):
            raise ValueError
        if ':' in host:
            host = f'[{ipaddress.IPv6Address(host)}]'
            if '%' in host:
                raise ValueError
        elif not re.fullmatch(r'[a-z0-9.-]+', host):
            raise ValueError
        return f'http://{host}:{port}'
    except ValueError:
        raise argparse.ArgumentTypeError('Expected http://host:port without credentials') from None


def destination(text):
    text = text.strip()
    if not text:
        raise ValueError('Enter an address or search.')
    if re.match(r'^https?://', text, re.I):
        url = QUrl(text)
    elif re.match(r'^[a-z][\w+.-]*:', text, re.I) and not re.match(r'^[\w.-]+:\d+(/|$)', text):
        raise ValueError('Only HTTP and HTTPS addresses are supported.')
    elif not re.search(r'\s', text) and (
            '.' in re.split(r'[/?#]', text)[0] or text.startswith('[')
            or re.match(r'^localhost([:/]|$)', text, re.I)):
        url = QUrl('https://' + text)
    else:
        return QUrl('https://www.google.com/search?q=' + quote_plus(text))
    if not url.isValid() or not url.host() or '@' in url.authority():
        raise ValueError('Invalid address. Do not include login details.')
    return url


@dataclass
class Policy:
    https: bool = True
    third_party: bool = True
    canvas: bool = True
    webgl: bool = True
    scripts: bool = False
    images: bool = False


class Filter(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent, policy):
        super().__init__(parent)
        self.policy = policy

    def interceptRequest(self, info):
        scheme = info.requestUrl().scheme()
        if scheme in ('file', 'ftp') or (self.policy.https and scheme in ('http', 'ws')):
            info.block(True)


def private_profile(parent, policy):
    profile = QWebEngineProfile(parent)  # No storage name = off the record.
    if not profile.isOffTheRecord():
        raise RuntimeError('Refusing to use a persistent profile')
    profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
    profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.NoPersistentCookies)
    profile.setPushServiceEnabled(False)
    profile.setSpellCheckEnabled(False)
    profile.clientHints().setAllClientHintsEnabled(False)
    profile.cookieStore().setCookieFilter(lambda req: not (policy.third_party and req.thirdParty))
    profile.filter = Filter(profile, policy)
    profile.setUrlRequestInterceptor(profile.filter)
    profile.downloadRequested.connect(lambda download: download.cancel())
    settings = profile.settings()
    for attr in (Attr.JavascriptCanOpenWindows, Attr.JavascriptCanAccessClipboard,
                 Attr.JavascriptCanPaste, Attr.LocalContentCanAccessFileUrls,
                 Attr.LocalContentCanAccessRemoteUrls, Attr.HyperlinkAuditingEnabled,
                 Attr.PluginsEnabled, Attr.ScreenCaptureEnabled, Attr.DnsPrefetchEnabled,
                 Attr.AllowRunningInsecureContent, Attr.NavigateOnDropEnabled,
                 Attr.AutoLoadIconsForPage, Attr.PdfViewerEnabled):
        settings.setAttribute(attr, False)
    settings.setAttribute(Attr.PlaybackRequiresUserGesture, True)
    settings.setAttribute(Attr.WebRTCPublicInterfacesOnly, True)
    settings.setUnknownUrlSchemePolicy(QWebEngineSettings.UnknownUrlSchemePolicy.DisallowUnknownUrlSchemes)
    apply_policy(profile, policy)
    return profile


def apply_policy(profile, policy):
    settings = profile.settings()
    settings.setAttribute(Attr.ReadingFromCanvasEnabled, not policy.canvas)
    settings.setAttribute(Attr.WebGLEnabled, not policy.webgl)
    settings.setAttribute(Attr.JavascriptEnabled, not policy.scripts)
    settings.setAttribute(Attr.AutoLoadImages, not policy.images)


class Page(QWebEnginePage):
    blocked = Signal(str)

    def __init__(self, profile, parent):
        super().__init__(profile, parent)
        self.permissionRequested.connect(lambda permission: permission.deny())
        self.certificateError.connect(lambda error: error.rejectCertificate())

    def acceptNavigationRequest(self, url, kind, main):
        if not main:
            return True
        if url.scheme() not in ('https', 'http') or '@' in url.authority():
            self.blocked.emit('Only web addresses without login details are supported.')
            return False
        if url.scheme() == 'http' and self.profile().filter.policy.https:
            self.blocked.emit('HTTP blocked by HTTPS-only mode. Try an https:// address.')
            return False
        return True

    def chooseFiles(self, mode, old_files, mime_types):
        return []

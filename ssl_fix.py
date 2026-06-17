"""Configure SSL certificates before any HTTPS / urllib calls (needed on macOS PyInstaller builds)."""
import os
import ssl
import sys


def _certifi_bundle() -> str:
    import certifi

    bundle = certifi.where()
    if getattr(sys, 'frozen', False) and not os.path.isfile(bundle):
        meipass = getattr(sys, '_MEIPASS', '')
        for candidate in (
            os.path.join(meipass, 'certifi', 'cacert.pem'),
            os.path.join(meipass, 'cacert.pem'),
        ):
            if os.path.isfile(candidate):
                return candidate
    return bundle


def configure_ssl() -> None:
    try:
        ca_bundle = _certifi_bundle()
    except ImportError:
        return

    os.environ['SSL_CERT_FILE'] = ca_bundle
    os.environ['REQUESTS_CA_BUNDLE'] = ca_bundle
    os.environ['CURL_CA_BUNDLE'] = ca_bundle

    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=ca_bundle)


configure_ssl()

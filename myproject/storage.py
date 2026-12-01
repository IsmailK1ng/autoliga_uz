"""Static file URLs that change when the file's content changes.

The host serves /static/ with Cache-Control max-age=2592000 (30 days), so an unchanged URL keeps a
returning visitor on the old CSS/JS for up to a month. VersionedStaticFilesStorage.url() appends
?v=<first 8 hex chars of the md5 of the collected file in STATIC_ROOT>, e.g.
/static/css/hero_xl.css?v=1a2b3c4d. The file name on disk does not change; the web server ignores
the query string, so the same file is served.

- The hash is read from STATIC_ROOT, i.e. from what collectstatic copied there, and cached per
  process: deploy order is collectstatic, then restart.
- Never raises: a missing or unreadable file gives the plain URL (exactly as before this class).
- DEBUG on: plain URLs (runserver serves the app dirs, not STATIC_ROOT).
- Fonts stay plain: plugins.css loads them with url(../fonts/...) (no query) and the templates
  preload Phosphor.woff2; a versioned preload URL would no longer match the CSS request and the
  font would be downloaded twice.
- Names that already carry a query or fragment are left alone.
"""
import hashlib
import logging

from django.conf import settings
from django.contrib.staticfiles.storage import StaticFilesStorage

logger = logging.getLogger(__name__)

UNVERSIONED_SUFFIXES = ('.woff2', '.woff', '.ttf', '.otf', '.eot')


class VersionedStaticFilesStorage(StaticFilesStorage):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._versions = {}  # name -> 8-char hash, or None when the file is missing (per process)

    def url(self, name):
        url = super().url(name)
        if settings.DEBUG or not name or '?' in name or '#' in name:
            return url
        if name.lower().endswith(UNVERSIONED_SUFFIXES):
            return url
        version = self._version(name)
        return f'{url}?v={version}' if version else url

    def _version(self, name):
        if name in self._versions:
            return self._versions[name]
        version = None
        try:
            digest = hashlib.md5(usedforsecurity=False)
            with self.open(name) as fh:
                for chunk in fh.chunks():
                    digest.update(chunk)
            version = digest.hexdigest()[:8]
        except Exception:  # missing file, directory, bad path: the plain URL, never a 500
            logger.warning('static version: %s not found in STATIC_ROOT, plain URL used', name)
        self._versions[name] = version
        return version

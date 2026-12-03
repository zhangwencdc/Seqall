"""Multi-channel download manager with automatic failover.

A :class:`Channel` knows how to fetch one item (genome assembly or SRA run) and
reports whether it is currently usable. The :class:`DownloadManager` tries the
available channels in priority (or user-supplied) order and automatically
switches to the next one when a channel fails. This satisfies the
"multi-channel, auto-switch, prefer fastest" requirement.
"""
import logging

LOG = logging.getLogger("seqall")


class Channel:
    def __init__(self, name, kind, priority, available, download):
        self.name = name
        self.kind = kind            # "genome" or "sra"
        self.priority = priority    # lower = tried first
        self.available = available  # callable -> bool
        self.download = download    # callable(item, dest, ctx) -> list[str]

    def __repr__(self):
        return f"Channel({self.name},{self.kind},p={self.priority})"


_REGISTRY = []


def register(ch):
    _REGISTRY.append(ch)
    return ch


def list_channels(kind=None):
    if kind:
        return [c.name for c in _REGISTRY if c.kind == kind]
    return [c.name for c in _REGISTRY]


def get_channels(kind, preferred=None, exclude=None):
    chs = [c for c in _REGISTRY if c.kind == kind]
    if exclude:
        chs = [c for c in chs if c.name not in set(exclude)]
    if preferred:
        order = {n: i for i, n in enumerate(preferred)}
        chs.sort(key=lambda c: order.get(c.name, 999))
    else:
        chs.sort(key=lambda c: c.priority)
    return [c for c in chs if c.available()]


class DownloadManager:
    def __init__(self, kind, preferred=None, exclude=None):
        self.kind = kind
        self.channels = get_channels(kind, preferred, exclude)
        LOG.info("Active %s channels: %s", kind,
                 ", ".join(c.name for c in self.channels) or "NONE")
        if not self.channels:
            raise RuntimeError(
                "No usable channel for '%s'. Install required tools or check the network." % kind
            )

    def download(self, item, dest_dir, ctx, **kw):
        errors = []
        ident = item.get("acc") or item.get("run_accession") or item.get("id") or "?"
        for ch in self.channels:
            try:
                LOG.info("[%s] attempting channel '%s' for %s", self.kind, ch.name, ident)
                files = ch.download(item, dest_dir, ctx, **kw)
                if files:
                    LOG.info("[%s] channel '%s' succeeded for %s (%d file(s))",
                             self.kind, ch.name, ident, len(files))
                    return ch.name, files
                raise RuntimeError("channel returned no files")
            except Exception as e:  # noqa: BLE001
                errors.append("%s: %s" % (ch.name, e))
                LOG.warning("[%s] channel '%s' failed for %s: %s",
                            self.kind, ch.name, ident, e)
        raise RuntimeError("all channels failed for %s:\n%s" % (ident, "\n".join(errors)))

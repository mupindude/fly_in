import re
from src.errors import ParseError
from src.graph import Network
from src.models import Connection, Zone, ZoneType


class MapParser:
    """Reader for the Fly-in map file format."""

    def __init__(self) -> None:
        """Start with an empty parsing state."""
        self._reset()

    def parse_file(self, path: str) -> Network:
        """Read the map at ``path`` and return its Network."""
        self._reset()
        with open(path, "rb") as file:
            for line_nb, raw in enumerate(file, start=1):
                try:
                    line = raw.decode("utf-8")
                except UnicodeDecodeError:
                    raise ParseError(line_nb, "not valid UTF-8 text")
                self._parse_line(line_nb, line.rstrip("\r\n"))
        return self._build()

    def _reset(self) -> None:
        """Clear everything collected from a previous file."""
        self._nb_drones: int | None = None
        self._start: str | None = None
        self._end: str | None = None
        self._zones: dict[str, Zone] = {}
        self._connections: dict[frozenset[str], Connection] = {}

    def _positive_int(self, line_nb: int, what: str, raw: str) -> int:
        """Convert a positive integer string or raise a ParseError."""
        value = raw.strip()
        if not re.fullmatch(r"[0-9]+", value):
            raise ParseError(
                line_nb, f"{what} must be a positive integer, got {value!r}")
        int_raw = int(value)
        if int_raw <= 0:
            raise ParseError(
                line_nb, f"{what} must be positive, got {int_raw!r}")
        return int_raw

    def _parse_line(self, line_nb: int, line: str) -> None:
        """Dispatch one line of the file by its prefix."""
        line = line.partition("#")[0].strip()
        if not line:
            return
        prefix, _, rest = line.partition(":")

        if self._nb_drones is None and prefix != "nb_drones":
            raise ParseError(
                line_nb, "first line must be 'nb_drones: <number>'")

        if prefix in ("start_hub", "end_hub", "hub"):
            self._parse_zone(line_nb, prefix, rest)

        elif prefix == "nb_drones":
            if self._nb_drones is not None:
                raise ParseError(line_nb, "nb_drones defined twice")
            self._nb_drones = self._positive_int(line_nb, "nb_drones", rest)

        elif prefix == "connection":
            self._parse_connection(line_nb, rest)

        else:
            raise ParseError(line_nb, f"unknown line type {prefix!r}")

    def _parse_zone(self, line_nb: int, prefix: str, rest: str) -> None:
        """Parse a ``start_hub``, ``end_hub`` or ``hub`` line."""
        body, _, meta_text = rest.partition("[")
        parts = body.split()
        if len(parts) != 3:
            raise ParseError(
                line_nb,
                f"expected '<name> <x> <y> [metadata]', got {body.strip()!r}")

        name, x, y = parts
        if "-" in name:
            raise ParseError(
                line_nb, f"zone name {name!r} must not contain '-'")

        if (
            not re.fullmatch(r"-?[0-9]+", x)
            or not re.fullmatch(r"-?[0-9]+", y)
        ):
            raise ParseError(
                line_nb, f"coordinates must be integers, got {x!r} {y!r}")
        int_x = int(x)
        int_y = int(y)
        zone = Zone(name, int_x, int_y)

        meta = self._parse_meta(
            line_nb, meta_text, {"zone", "color", "max_drones"}
        )
        if "zone" in meta:
            try:
                zone.zone_type = ZoneType(meta["zone"])
            except ValueError:
                raise ParseError(
                    line_nb, f"invalid zone type {meta['zone']!r}")

        if "color" in meta:
            zone.color = meta["color"]

        if "max_drones" in meta and prefix == "hub":
            zone.max_drones = self._positive_int(
                line_nb, "max_drones", meta["max_drones"]
            )

        if name in self._zones:
            raise ParseError(line_nb, f"duplicate zone name {name!r}")
        self._zones[name] = zone

        if prefix == "start_hub":
            if self._start is not None:
                raise ParseError(line_nb, "start_hub defined twice")
            self._start = name

        elif prefix == "end_hub":
            if self._end is not None:
                raise ParseError(line_nb, "end_hub defined twice")
            self._end = name

    def _parse_connection(self, line_nb: int, rest: str) -> None:
        """Parse a ``connection: a-b`` line."""
        body, _, meta_text = rest.partition("[")
        ends = body.strip().split("-")
        if len(ends) != 2 or not all(ends):
            raise ParseError(
                line_nb,
                f"expected '<a>-<b> [metadata]', got {body.strip()!r}")

        a, b = ends
        if a not in self._zones:
            raise ParseError(line_nb, f"unknown zone {a!r}")
        if b not in self._zones:
            raise ParseError(line_nb, f"unknown zone {b!r}")
        if a == b:
            raise ParseError(
                line_nb, f"zone {a!r} cannot connect to itself")
        connection = Connection(a, b)

        meta = self._parse_meta(
            line_nb, meta_text, {"max_link_capacity"}
        )
        if "max_link_capacity" in meta:
            connection.capacity = self._positive_int(
                line_nb, "max_link_capacity", meta["max_link_capacity"]
            )

        if connection.endpoints in self._connections:
            raise ParseError(line_nb, f"duplicate connection {body.strip()!r}")
        self._connections[connection.endpoints] = connection

    def _parse_meta(
        self, line_nb: int, meta_text: str, allowed: set[str]
    ) -> dict[str, str]:
        """Turn a metadata block into a dict of key to value."""
        meta: dict[str, str] = {}
        if meta_text and not meta_text.rstrip().endswith("]"):
            raise ParseError(line_nb, "metadata block must end with ']'")

        content = meta_text.rstrip()[:-1]
        if "[" in content or "]" in content:
            raise ParseError(
                line_nb, f"unexpected bracket in metadata block {content!r}"
            )
        for item in content.split():
            key, sep, value = item.partition("=")
            if sep == "" or value == "":
                raise ParseError(
                    line_nb, f"metadata entry {item!r} must be key=value")
            if key not in allowed:
                raise ParseError(line_nb, f"unknown metadata key {key!r}")
            if key in meta:
                raise ParseError(line_nb, f"metadata key {key!r} repeated")
            meta[key] = value
        return meta

    def _build(self) -> Network:
        """Create the Network from everything collected."""
        if self._nb_drones is None:
            raise ParseError(1, "file has no nb_drones line")
        if self._start is None:
            raise ParseError(1, "start_hub is missing")
        if self._end is None:
            raise ParseError(1, "end_hub is missing")

        network = Network(self._nb_drones, self._start, self._end)
        for zone in self._zones.values():
            network.add_zone(zone)
        for connection in self._connections.values():
            network.add_connection(connection)
        return network

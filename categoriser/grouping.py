from dataclasses import dataclass
import re

# Standard JVM/Android/common library prefixes that are rarely the bug's owning code.
FRAMEWORK_PREFIXES = (
    "java.",
    "javax.",
    "jdk.",
    "kotlin.",
    "kotlinx.",
    "android.",
    "androidx.",
    "libcore.",
    "dalvik.",
    "com.android.",
    "com.google.android.",
    "com.google.firebase.",
    "com.google.common.",
    "com.google.protobuf.",
    "com.google.dagger.",
    "com.google.gson.",
    "okhttp3.",
    "okio.",
    "retrofit2.",
    "com.squareup.",
    "org.json.",
    "org.apache.",
    "org.w3c.",
    "org.xml.",
    "org.slf4j.",
    "ch.qos.",
    "io.reactivex.",
    "io.ktor.",
    "dagger.",
    "hilt.",
    "org.koin.",
    "com.bumptech.glide.",
    "io.coil.",
    "coil.",
    "com.fasterxml.jackson.",
    "com.google.gson.",
    "kotlinx.serialization.",
    "com.jakewharton.",
    "timber.log.",
    "io.realm.",
    "org.greenrobot.",
    "com.airbnb.lottie.",
    "com.facebook.react.",
    "com.facebook.drawee.",
    "com.facebook.imagepipeline.",
    "com.facebook.soloader.",
    "com.facebook.stetho.",
    "org.jetbrains.",
    "sun.",
    "com.sun.",
)

FRAME_RE = re.compile(r"^\s*at\s+([^\s(]+)\(([^)]*)\)")
CAUSED_BY_RE = re.compile(r"^\s*Caused by:\s*(.+)$")
EXC_LINE_RE = re.compile(r"^([A-Za-z_][\w.$]*(?:Exception|Error|Throwable|Failure)?)\s*(?::\s*(.*))?$")

# Normalize volatile bits in messages so identical bugs still line up.
UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
HEX_RE = re.compile(r"\b0x[0-9a-fA-F]+\b")
# JVM/Android identity hashes: "@9f82c9b", "{b1ecd7c ", "#7f0a01b3".
AT_HASH_RE = re.compile(r"@[0-9a-fA-F]{4,}\b")
BRACE_HASH_RE = re.compile(r"\{[0-9a-fA-F]{5,}(?=\s|\})")
RES_ID_RE = re.compile(r"#[0-9a-fA-F]{6,}\b")
ISO_DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?Z?)?\b")
SLASH_DATE_RE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")
URL_QUERY_RE = re.compile(r"(https?://[^\s?]+)\?[^\s),;]+")
JSON_INDEX_RE = re.compile(r"\[\d+\]")
NUM_RE = re.compile(r"\b\d+\b")
NUM_UNIT_RE = re.compile(r"\b\d+(?:\.\d+)?(ms|s|kb|mb|gb|bytes?)\b", re.IGNORECASE)
LAMBDA_COUNTER_RE = re.compile(r"(?:\$\d+)+(?=\.)")
LAMBDA_TAIL_RE = re.compile(r"(?:\$\d+)+$")
R8_LAMBDA_RE = re.compile(r"\$\$ExternalSyntheticLambda\d+")
D8_LAMBDA_RE = re.compile(r"-\$\$Lambda\$[^\s.(]+")
SUPPRESSED_RE = re.compile(r"^\s*Suppressed:\s+")
PY_CHAIN_RE = re.compile(r"^(?:During handling of the above exception|The above exception was the direct cause)")
PY_FILE_FRAME_RE = re.compile(r'^\s*File\s+"([^"]+)",\s+line\s+\d+,\s+in\s+(\S+)')
KEY_QUOTED_RE = re.compile(r'Key "[^"]+"')


@dataclass(frozen=True)
class CauseSection:
    exc_type: str
    raw_message: str
    app_frames: tuple[str, ...]
    all_frames: tuple[str, ...]


@dataclass(frozen=True)
class Fingerprint:
    root_exc: str
    norm_message: str
    app_frames: tuple[str, ...]
    fallback_frames: tuple[str, ...]
    exact_key: str
    title: str


def _normalize_frame_symbol(symbol: str) -> str:
    # Kotlin coroutines/Compose and R8/D8 renumber synthetic lambdas across builds.
    symbol = R8_LAMBDA_RE.sub("$$ExternalSyntheticLambda", symbol)
    symbol = D8_LAMBDA_RE.sub("-$$Lambda", symbol)
    symbol = LAMBDA_COUNTER_RE.sub("", symbol)
    symbol = LAMBDA_TAIL_RE.sub("", symbol)
    return symbol


def _is_app_frame(symbol: str) -> bool:
    return not symbol.startswith(FRAMEWORK_PREFIXES)


def _split_exc_header(line: str) -> tuple[str, str]:
    text = line.strip()
    m = EXC_LINE_RE.match(text)
    if not m:
        return (text.split(":", 1)[0].strip() or "UnknownError", "")
    return (m.group(1), (m.group(2) or "").strip())


def normalize_message(message: str) -> str:
    if not message:
        return ""
    msg = UUID_RE.sub("<uuid>", message)
    msg = HEX_RE.sub("<hex>", msg)
    msg = AT_HASH_RE.sub("@<id>", msg)
    msg = BRACE_HASH_RE.sub("{<id>", msg)
    msg = RES_ID_RE.sub("#<res>", msg)
    msg = ISO_DATE_RE.sub("<date>", msg)
    msg = SLASH_DATE_RE.sub("<date>", msg)
    msg = URL_QUERY_RE.sub(r"\1", msg)
    msg = JSON_INDEX_RE.sub("[*]", msg)
    msg = KEY_QUOTED_RE.sub('Key "<key>"', msg)
    msg = NUM_UNIT_RE.sub(r"<n>\1", msg)
    msg = NUM_RE.sub("<n>", msg)
    return " ".join(msg.split()).lower()


def _parse_sections(trace: list[str]) -> list[CauseSection]:
    raw_sections: list[list[str]] = [[]]
    for line in trace:
        m = CAUSED_BY_RE.match(line)
        if m:
            raw_sections.append([m.group(1)])
        elif PY_CHAIN_RE.match(line.strip()):
            raw_sections.append([])
        else:
            raw_sections[-1].append(line)

    sections: list[CauseSection] = []
    for lines in raw_sections:
        if not lines:
            continue

        # Python puts the exception type/message at the bottom of a "Traceback (most recent call last):" block.
        if lines[0].strip().startswith("Traceback (most recent call last):"):
            exc_idx = -1
            for idx in range(len(lines) - 1, 0, -1):
                s = lines[idx].strip()
                if not s or lines[idx].startswith((" ", "\t")) or s.startswith("Note:"):
                    continue
                exc_idx = idx
                break
            if exc_idx == -1:
                exc_idx = len(lines) - 1
            exc_type, raw_msg = _split_exc_header(lines[exc_idx])
            py_frames = []
            for line in lines[1:exc_idx]:
                pm = PY_FILE_FRAME_RE.match(line)
                if pm:
                    py_frames.append(f"{pm.group(1)}:{pm.group(2)}")
            sections.append(
                CauseSection(
                    exc_type=exc_type,
                    raw_message=raw_msg,
                    app_frames=(),
                    all_frames=tuple(reversed(py_frames)),
                )
            )
            continue

        exc_type, raw_msg = _split_exc_header(lines[0])
        app_frames: list[str] = []
        all_frames: list[str] = []
        fallback_non_lib: list[str] = []

        for line in lines[1:]:
            if SUPPRESSED_RE.match(line):
                # Ignore suppressed cleanup exceptions so they don't pollute the real crash path.
                break
            fm = FRAME_RE.match(line)
            if fm:
                sym = _normalize_frame_symbol(fm.group(1))
                all_frames.append(sym)
                if "node_modules/" in line:
                    continue
                if _is_app_frame(sym):
                    app_frames.append(sym)
            elif line.lstrip().startswith("..."):
                continue
            elif line.strip():
                # Non-JVM fallback frame (Swift/Dart/JS/NDK/ANR/Python): strip addresses, offsets, and line numbers.
                cleaned = HEX_RE.sub("<addr>", line.strip())
                cleaned = re.sub(r"\bpc\s+[0-9a-fA-F]{6,}\b", "pc <addr>", cleaned)
                cleaned = re.sub(r"\s+\+\s+\d+\s*$", "", cleaned)
                cleaned = re.sub(r"\+\d+(?=\))", "+<off>", cleaned)
                cleaned = re.sub(r"(?::\d+)+(?=\)|$)", "", cleaned)
                cleaned = re.sub(r", line \d+,", ", line <n>,", cleaned)
                cleaned = re.sub(r"^#\d+\s+", "", cleaned)
                norm = " ".join(cleaned.split())
                all_frames.append(norm)
                if "node_modules/" not in norm and "(dart:" not in norm:
                    fallback_non_lib.append(norm)

        chosen_frames = app_frames or fallback_non_lib
        sections.append(
            CauseSection(
                exc_type=exc_type,
                raw_message=raw_msg,
                app_frames=tuple(chosen_frames) if app_frames else (),
                all_frames=tuple(fallback_non_lib or all_frames),
            )
        )
    return sections


def _short_frame(symbol: str) -> str:
    parts = symbol.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return symbol


def _make_title(exc_type: str, norm_msg: str, app_frames: tuple[str, ...]) -> str:
    short_exc = exc_type.rsplit(".", 1)[-1]
    if len(app_frames) >= 2:
        # Use the outermost app frame as context so shared helpers (e.g. BaseFragment, Dates, ApiException) stay distinct.
        return f"{short_exc} in {_short_frame(app_frames[0])} <- {_short_frame(app_frames[-1])}"
    if app_frames:
        return f"{short_exc} in {_short_frame(app_frames[0])}"
    if norm_msg:
        snippet = norm_msg[:60].rstrip()
        return f"{short_exc}: {snippet}"
    return short_exc


def extract_fingerprint(trace: list[str]) -> Fingerprint:
    sections = _parse_sections(trace)
    if not sections:
        return Fingerprint(
            root_exc="UnknownError",
            norm_message="",
            app_frames=(),
            fallback_frames=(),
            exact_key="fw|UnknownError||",
            title="UnknownError",
        )

    # Walk from innermost "Caused by:" outward so wrappers like RuntimeException don't hide the real bug.
    chosen = sections[-1]
    if not chosen.app_frames:
        for sec in reversed(sections[:-1]):
            if sec.app_frames:
                chosen = sec
                break

    # Exception type should still come from the deepest cause even if the app frame sits slightly outside.
    root_exc = sections[-1].exc_type
    norm_msg = normalize_message(sections[-1].raw_message or chosen.raw_message)
    app_frames = chosen.app_frames
    fallback_frames = sections[-1].all_frames[:4]

    if app_frames:
        exact_key = f"app|{root_exc}|{' > '.join(app_frames[:8])}"
    else:
        exact_key = f"fw|{root_exc}|{norm_msg}|{' > '.join(fallback_frames)}"

    title = _make_title(root_exc, norm_msg, app_frames)
    return Fingerprint(
        root_exc=root_exc,
        norm_message=norm_msg,
        app_frames=app_frames[:8],
        fallback_frames=fallback_frames,
        exact_key=exact_key,
        title=title,
    )


def _shared_suffix_len(a: tuple[str, ...], b: tuple[str, ...]) -> int:
    count = 0
    for fa, fb in zip(reversed(a), reversed(b)):
        if fa == fb:
            count += 1
        else:
            break
    return count


def _jaccard(a: tuple[str, ...], b: tuple[str, ...]) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _same_class(frame_a: str, frame_b: str) -> bool:
    return frame_a.rsplit(".", 1)[0] == frame_b.rsplit(".", 1)[0]


def is_fuzzy_match(
    fp: Fingerprint,
    existing_exc: str,
    existing_msg: str,
    existing_frames: tuple[str, ...],
    existing_fallback: tuple[str, ...] = (),
) -> bool:
    """Decide whether a new signature belongs to an existing issue with the same root exception."""
    if fp.root_exc != existing_exc:
        return False

    if not fp.app_frames or not existing_frames:
        # Require matching top fallback frame too so generic messages on unrelated screens stay apart.
        if not (fp.norm_message and fp.norm_message == existing_msg):
            return False
        if fp.fallback_frames and existing_fallback:
            return fp.fallback_frames[0] == existing_fallback[0]
        return False

    # Identical top frame with different callers is a common false-merge trap (e.g., BaseFragment.getBinding).
    same_callers = _shared_suffix_len(fp.app_frames, existing_frames)
    jac = _jaccard(fp.app_frames, existing_frames)
    same_msg = bool(fp.norm_message and existing_msg and fp.norm_message == existing_msg)
    same_top_class = _same_class(fp.app_frames[0], existing_frames[0])

    # Case 1: Same caller chain after a different leaf method (e.g., DAO.update vs insert, ImageLoader.readAll vs decode).
    if same_callers >= 2 and same_top_class and jac >= 0.5:
        return True

    # Case 2: Frame renamed/moved between releases while the caller chain and an anchored message stayed intact.
    # Avoid merging unrelated bugs that only share a broad entrypoint (like MainActivity.onCreate) and plain prose.
    if same_callers >= 1 and same_msg and len(fp.app_frames) >= 2 and len(existing_frames) >= 2:
        has_anchor = "<uuid>" in fp.norm_message or "<n>" in fp.norm_message or "<hex>" in fp.norm_message
        if has_anchor or same_callers >= 2 or same_top_class:
            return True

    # Case 3: Mostly overlapping app frames with the same normalized message.
    if jac >= 0.66 and same_msg:
        return True

    # Case 4: Same short Class.method genuinely moved to a different subpackage (not identical top frame!).
    if (
        len(fp.app_frames) >= 2
        and len(existing_frames) >= 2
        and fp.app_frames[0] != existing_frames[0]
        and _short_frame(fp.app_frames[0]) == _short_frame(existing_frames[0])
        and (same_callers >= 2 or fp.app_frames[1] == existing_frames[1] or (same_callers >= 1 and same_msg))
    ):
        return True

    return False

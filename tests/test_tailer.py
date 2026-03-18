import asyncio

import pytest

from logfuse.tailer import LogTailer


@pytest.fixture
def json_log(tmp_path):
    f = tmp_path / "test.log"
    lines = [
        '{"timestamp": "2024-01-15T10:00:00+00:00", "level": "INFO", "message": "line1"}',
        '{"timestamp": "2024-01-15T10:00:01+00:00", "level": "ERROR", "message": "line2"}',
        '{"timestamp": "2024-01-15T10:00:02+00:00", "level": "DEBUG", "message": "line3"}',
    ]
    f.write_text("\n".join(lines) + "\n")
    return f


@pytest.mark.asyncio
async def test_read_initial_entries(json_log):
    tailer = LogTailer([json_log], follow=False)
    entries = []
    async for entry in tailer.tail():
        entries.append(entry)
    assert len(entries) == 3
    assert entries[0].message == "line1"
    assert entries[1].message == "line2"
    assert entries[2].message == "line3"


@pytest.mark.asyncio
async def test_tail_new_lines(tmp_path):
    f = tmp_path / "test.log"
    f.write_text('{"level": "INFO", "message": "initial"}\n')

    tailer = LogTailer([f], follow=True)
    entries = []

    async def collect():
        async for entry in tailer.tail():
            entries.append(entry)
            if len(entries) >= 2:
                tailer.stop()
                return

    async def append():
        await asyncio.sleep(0.3)
        with open(f, "a") as fh:
            fh.write('{"level": "ERROR", "message": "appended"}\n')

    try:
        await asyncio.wait_for(
            asyncio.gather(collect(), append()),
            timeout=5.0,
        )
    except asyncio.TimeoutError:
        tailer.stop()
        pytest.fail("Tailer timed out")

    assert len(entries) >= 2
    assert entries[0].message == "initial"
    assert entries[1].message == "appended"


@pytest.mark.asyncio
async def test_file_truncation(tmp_path):
    f = tmp_path / "test.log"
    f.write_text('{"level": "INFO", "message": "old"}\n')

    tailer = LogTailer([f], follow=True)
    entries = []

    async def collect():
        async for entry in tailer.tail():
            entries.append(entry)
            if len(entries) >= 2:
                tailer.stop()
                return

    async def truncate_and_write():
        await asyncio.sleep(0.3)
        f.write_text('{"level": "WARN", "message": "new"}\n')

    try:
        await asyncio.wait_for(
            asyncio.gather(collect(), truncate_and_write()),
            timeout=5.0,
        )
    except asyncio.TimeoutError:
        tailer.stop()
        pytest.fail("Tailer timed out")

    assert len(entries) >= 2
    messages = [e.message for e in entries]
    assert "old" in messages
    assert "new" in messages


@pytest.mark.asyncio
async def test_nonexistent_file(tmp_path):
    f = tmp_path / "nonexistent.log"
    tailer = LogTailer([f], follow=False)
    entries = []
    async for entry in tailer.tail():
        entries.append(entry)
    assert len(entries) == 0


@pytest.mark.asyncio
async def test_multiple_files(tmp_path):
    f1 = tmp_path / "a.log"
    f2 = tmp_path / "b.log"
    f1.write_text('{"timestamp": "2024-01-15T10:00:00+00:00", "level": "INFO", "message": "from_a"}\n')
    f2.write_text('{"timestamp": "2024-01-15T10:00:01+00:00", "level": "ERROR", "message": "from_b"}\n')

    tailer = LogTailer([f1, f2], follow=False)
    entries = []
    async for entry in tailer.tail():
        entries.append(entry)
    assert len(entries) == 2
    sources = {e.source_file for e in entries}
    assert str(f1) in sources
    assert str(f2) in sources

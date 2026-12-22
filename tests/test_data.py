import pytest

from trading_engine.data import load_csv


def test_load_and_sort(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text(
        "time,open,high,low,close,volume\n2024-01-02,2,3,1,2,10\n2024-01-01,1,2,0.5,1.5,10\n"
    )
    bars = load_csv(p)
    assert [b.close for b in bars] == [1.5, 2]


def test_unix_ms_timestamps(tmp_path):
    p = tmp_path / "d.csv"
    p.write_text("time,open,high,low,close,volume\n1704067200000,1,1,1,1,1\n")
    assert load_csv(p)[0].time.year == 2024


@pytest.mark.parametrize(
    "body,msg",
    [
        ("time,open,close\n", "missing"),
        ("time,open,high,low,close,volume\n2024-01-01,1,0,2,1,1\n", "High below low"),
        ("time,open,high,low,close,volume\n2024-01-01,x,2,1,1,1\n", "Bad row"),
        (
            "time,open,high,low,close,volume\n2024-01-01,1,2,1,1,1\n2024-01-01,1,2,1,1,1\n",
            "Duplicate",
        ),
    ],
)
def test_errors(tmp_path, body, msg):
    p = tmp_path / "d.csv"
    p.write_text(body)
    with pytest.raises(ValueError, match=msg):
        load_csv(p)

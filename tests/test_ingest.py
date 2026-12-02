import pandas as pd
import pytest

from gt3pace.ingest import read_timecard, read_weather, run

# Tiny fake Al Kamel Time Cards file with the real quirks:
# semicolons, padded column names, trailing empty column, leading-zero car
# number, string lap times, and a blank PIT_TIME on a non-pit lap.
FAKE_TIMECARDS = (
    "NUMBER; DRIVER_NUMBER; LAP_NUMBER; LAP_TIME;PIT_TIME;\n"
    "023;2;1;2:55.481;;\n"
    "23;1;1;1:47.123;0:45.000;\n"
)


@pytest.fixture
def raw_csv(tmp_path):
    """Write the fake file the way Al Kamel does: UTF-8 with BOM."""
    path = tmp_path / "timecards.csv"
    path.write_text(FAKE_TIMECARDS, encoding="utf-8-sig")
    return path


# Tiny fake Al Kamel Weather file: real header, made-up values (no IMSA rows).
# Quirks: no padded names, trailing empty column, imperial units, RAIN=-1
# sentinel, and "ºF" written with U+00BA (ordinal), not U+00B0 (degree).
FAKE_WEATHER = (
    "TIME_UTC_SECONDS;TIME_UTC_STR;AIR_TEMP;TRACK_TEMP;HUMIDITY;PRESSURE;"
    "WIND_SPEED;WIND_DIRECTION;RAIN;AIR_TEMP_UNIT;TRACK_TEMP_UNIT;"
    "PRESSURE_UNIT;WIND_SPEED_UNIT;\n"
    "1700000000;11/14/2023 10:13:20 PM;70.50000;90.10;60;30.000000000;"
    "2.0;100;-1;ºF;ºF;inHg;MPH;\n"
    "1700000060;11/14/2023 10:14:20 PM;71.25000;90.20;61;30.000100000;"
    "2.5;110;0;ºF;ºF;inHg;MPH;\n"
    "1700000120;11/14/2023 10:15:20 PM;72.00000;90.30;62;30.000200000;"
    "3.0;120;-1;ºF;ºF;inHg;MPH;\n"
)


@pytest.fixture
def raw_weather_csv(tmp_path):
    """Write the fake weather file the way Al Kamel does: UTF-8 with BOM."""
    path = tmp_path / "weather.csv"
    path.write_text(FAKE_WEATHER, encoding="utf-8-sig")
    return path


def test_bom_is_stripped_from_first_column(raw_csv):
    df = read_timecard(raw_csv)
    assert df.columns[0] == "NUMBER"


def test_car_numbers_stay_text(raw_csv):
    df = read_timecard(raw_csv)
    assert df["NUMBER"].tolist() == ["023", "23"]


def test_lap_times_stay_strings(raw_csv):
    df = read_timecard(raw_csv)
    assert df[" LAP_TIME"].tolist() == ["2:55.481", "1:47.123"]


def test_raw_quirks_are_kept_for_clean(raw_csv):
    # Ingest is a raw copy: padded names and the empty trailing column
    # survive here and are fixed in clean. If this fails, that split changed.
    df = read_timecard(raw_csv)
    assert " LAP_NUMBER" in df.columns
    assert df.columns[-1].startswith("Unnamed")


def test_blank_space_become_nan(raw_csv):
    df = read_timecard(raw_csv)
    assert df["PIT_TIME"].isna().tolist() == [True, False] # Check for the exact pattern of missing value
    assert df["PIT_TIME"].iloc[1] == "0:45.000"


def test_weather_bom_is_stripped_from_first_column(raw_weather_csv):
    df = read_weather(raw_weather_csv)
    assert df.columns[0] == "TIME_UTC_SECONDS"


def test_weather_values_stay_text(raw_weather_csv):
    # Trailing zeros and the -1 sentinel would change if parsed as numbers.
    df = read_weather(raw_weather_csv)
    assert df["AIR_TEMP"].tolist() == ["70.50000", "71.25000", "72.00000"]
    assert df["RAIN"].tolist() == ["-1", "0", "-1"]


def test_weather_raw_quirks_are_kept_for_clean(raw_weather_csv):
    # Raw copy: empty trailing column and unit text survive; clean fixes them.
    df = read_weather(raw_weather_csv)
    assert df.columns[-1].startswith("Unnamed")
    assert df["AIR_TEMP_UNIT"].iloc[0] == "ºF"


def test_run_writes_interim_parquet(raw_csv, raw_weather_csv, tmp_path, capsys):
    interim = tmp_path / "interim"
    cfg = {
        "paths": {"raw": raw_csv.parent, "interim": interim},
        "files": {
            "timecards": raw_csv.name,
            "laps": "laps.parquet",
            "weather": raw_weather_csv.name,
            "weather_out": "weather.parquet",
        },
    }
    run(cfg)

    out = pd.read_parquet(interim / "laps.parquet")
    assert len(out) == 2
    assert out["NUMBER"].tolist() == ["023", "23"]  # text survives parquet

    weather = pd.read_parquet(interim / "weather.parquet")
    assert len(weather) == 3
    assert weather["RAIN"].tolist() == ["-1", "0", "-1"]  # text survives parquet

    printed = capsys.readouterr().out
    assert "Saved 2 rows" in printed
    assert "Saved 3 rows" in printed

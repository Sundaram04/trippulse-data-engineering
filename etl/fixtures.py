"""Generate small, synthetic TLC-shaped records for tests."""

from datetime import datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ZONES = '''LocationID,Borough,Zone,service_zone
132,Queens,JFK Airport,Airports
138,Queens,LaGuardia Airport,Airports
161,Manhattan,Midtown Center,Yellow Zone
236,Manhattan,Upper East Side North,Yellow Zone
264,Unknown,Unknown,Unknown
265,Unknown,Outside of NYC,Unknown
'''


def _rows(month):
    pickup = datetime(2024, month, 3, 8)
    template = {'VendorID': 2, 'tpep_pickup_datetime': pickup, 'tpep_dropoff_datetime': pickup + timedelta(minutes=18),
                'passenger_count': 1, 'trip_distance': 2.3, 'PULocationID': 161, 'DOLocationID': 236,
                'payment_type': 1, 'fare_amount': 12.0, 'total_amount': 15.0}
    evening = {'tpep_pickup_datetime': pickup.replace(day=12, hour=18),
               'tpep_dropoff_datetime': pickup.replace(day=12, hour=18, minute=48)}
    return [template, template.copy(),
            template | evening | {'trip_distance': 14.5, 'DOLocationID': 132, 'fare_amount': -12.0, 'total_amount': -15.0, 'payment_type': 4},
            template | evening | {'trip_distance': 9.8, 'PULocationID': 138, 'passenger_count': 2, 'payment_type': 2},
            template | {'DOLocationID': 264, 'passenger_count': None},
            template | {'PULocationID': None},
            template | {'tpep_dropoff_datetime': pickup - timedelta(minutes=2)},
            template | {'passenger_count': 22},
            template | {'trip_distance': -5.0},
            template | {'fare_amount': -12.0},
            template | {'PULocationID': 700},
            template | {'DOLocationID': 900}]


def generate(output):
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / 'taxi_zone_lookup.csv').write_text(ZONES, encoding='utf-8')
    for month in range(1, 7):
        pq.write_table(pa.Table.from_pylist(_rows(month)), output / f'yellow_tripdata_2024-{month:02}.parquet', row_group_size=4)
    return output

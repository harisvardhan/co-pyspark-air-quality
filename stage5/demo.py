"""Read-only saved-model inference demonstration; never fits a model."""
import argparse
import csv
import json
import math
from pathlib import Path

from pyspark.ml import PipelineModel
from pyspark.sql import functions as F
from stage3 import train as base


def main(name):
    directory=base.ROOT/'stage4/runs/controlled_v1'/f'final_{name}'
    with (directory/'predictions.csv').open() as f:
        expected=list(csv.DictReader(f))[:5]
    ids=[int(r['source_row']) for r in expected]
    spark=base.start_spark()
    try:
        frame=base.load_data(spark,base.read_protocol()).filter(F.col('source_row').isin(ids)).drop('co_gt')
        model=PipelineModel.load(str(directory/'pipeline_model'))
        observed=model.transform(frame).select('source_row','timestamp','prediction').orderBy('source_row').collect()
        reference={int(r['source_row']):float(r['prediction']) for r in expected}
        assert len(observed)==len(reference)==5
        assert {row.source_row for row in observed}==set(reference)
        for row in observed:
            assert math.isclose(row.prediction,reference[row.source_row],rel_tol=1e-10,abs_tol=1e-10)
            print(f"source_row={row.source_row}, timestamp={row.timestamp}, estimated_CO={row.prediction:.6f} mg/m^3")
        result={'model':name,'saved_predictions_matched':len(observed),'target_column_supplied_to_inference':False,'training_performed':False,'units':'mg/m^3','spark_version':spark.version}
        (base.ROOT/'stage5/evidence/demo_verification.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2))
    finally:
        spark.stop()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model',choices=['random_G2','random_L2','chronological_G7','chronological_L2'],default='random_G2')
    main(p.parse_args().model)

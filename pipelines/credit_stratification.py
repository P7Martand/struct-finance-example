from prophecy_pipeline_sdk.graph import *
from prophecy_pipeline_sdk.properties import *
args = PipelineArgs(label = "credit_stratification", version = 1, auto_layout = False)

with Pipeline(args) as pipeline:
    credit_stratification__cs_fico_summary = Process(
        name = "credit_stratification__cs_fico_summary",
        properties = ModelTransform(modelName = "credit_stratification__cs_fico_summary")
    )
    fico_band_metrics = Process(name = "fico_band_metrics", properties = Visualize(), output_ports = None)
    loan_tape_seed = Process(
        name = "loan_tape_seed",
        properties = Dataset(table = Dataset.DBTSource(name = "loan_tape", sourceType = "Seed")),
        input_ports = None
    )
    loan_tape_seed >> credit_stratification__cs_fico_summary
    credit_stratification__cs_fico_summary >> fico_band_metrics
